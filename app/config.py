import os

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

def requerido(nombre):

    valor = os.environ.get(nombre, "")

    if not valor:

        raise RuntimeError(f"Falta configurar {nombre}")

    return valor

JAVA_URL = requerido("JAVA_URL").rstrip("/")

SERVICE_KEY = requerido("VENTAS_SERVICE_KEY")

RABBITMQ_URL = requerido("RABBITMQ_URL")

RABBITMQ_QUEUE = os.environ.get("RABBITMQ_QUEUE", "notificaciones.ventas")

if len(SERVICE_KEY) < 32:

    raise RuntimeError("La clave de servicio debe tener al menos 32 caracteres")

if SERVICE_KEY.startswith("COLOCA_"):

    raise RuntimeError("Reemplaza las claves de ejemplo en el archivo .env")