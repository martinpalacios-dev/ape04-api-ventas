# API de ventas de vehiculos (FastAPI) - APE 04

Servicio REST de compradores y ventas. Valida la identidad contra la API Java de vehiculos, reserva y confirma el vehiculo de forma idempotente y, cuando la venta queda completada, publica un evento en RabbitMQ para el servicio de notificaciones.

## Requisitos
- Python 3.13.
- MySQL o MariaDB (XAMPP) con el esquema `venta_vehiculos`.
- API Java de vehiculos accesible a traves de NGINX (puerto 8090).
- RabbitMQ en el puerto 5672.

## Configuracion
Copia `.env.example` como `.env` y reemplaza los valores `COLOCA_...`. El archivo `.env` no se sube a Git.

- `JAVA_URL` apunta a NGINX (`http://127.0.0.1:8090`), no a una instancia Java directa.
- `VENTAS_SERVICE_KEY` debe coincidir con `app.security.ventas-key` de la API Java.
- `RABBITMQ_URL` y `RABBITMQ_QUEUE` definen el broker y la cola de eventos.

## Instalacion

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

## Migraciones

    alembic upgrade head

Crea las tablas `compradores` y `ventas`. La migracion 0002 deja el documento del comprador como unico entre todos los usuarios.

## Ejecucion

    uvicorn app.main:app --port 8000

Comprobacion: `GET /health` debe devolver `{"status":"UP"}`.

El worker opcional concilia las ventas en revision: `python -m app.worker`.

## Flujo de una venta
1. Se valida el token llamando a `GET /api/identidad` de la API Java.
2. `POST /api/ventas` exige la cabecera `Idempotency-Key`. La misma clave con el mismo cuerpo devuelve la venta original (200); con otro cuerpo devuelve 409.
3. Se reserva y confirma el vehiculo en la API Java.
4. Al quedar la venta `COMPLETADA`, se publica un evento persistente en RabbitMQ con confirmacion del broker.
5. El campo `notificacion` de la venta pasa de `PENDIENTE` a `ENVIADA` solo cuando el broker confirma. Si RabbitMQ esta caido, un hilo reintenta cada 15 segundos.

## Endpoints y roles
| Endpoint | Acceso |
|---|---|
| `POST /api/compradores` | OPERADOR, ADMIN |
| `GET /api/compradores` | CONSULTA, OPERADOR, ADMIN (catalogo compartido) |
| `POST /api/ventas` | Solo OPERADOR |
| `GET /api/ventas` | CONSULTA y ADMIN ven todas; OPERADOR ve las suyas |
| `GET /api/ventas/{id}` | Igual que el listado |
| `GET /health` | Publico |

Codigos de error: 401 sin token o invalido, 403 sin permiso, 404 inexistente, 409 conflicto o clave reutilizada, 422 validacion.
