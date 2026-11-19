from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import Venta, Comprador
from app.schemas import CrearVenta, CrearComprador
from app.security import identidad, requiere, propietario
from app.errors import ApiError
from app.services import venta_service as service

router = APIRouter(prefix="/api")

LECTURA = ("CONSULTA", "OPERADOR", "ADMIN")


def es_operador(u):

    return "ROLE_OPERADOR" in u["roles"]


@router.post("/compradores", status_code=201)
def crear_comprador(d: CrearComprador, u=Depends(identidad)):

    requiere(u, "OPERADOR", "ADMIN")

    try:

        with SessionLocal.begin() as db:

            c = Comprador(usuario=u["usuario"], **d.model_dump())

            db.add(c); db.flush()

            return {"id": c.id, "nombre": c.nombre, "correo": c.correo}

    except IntegrityError:

        raise ApiError(409, "COMPRADOR_DUPLICADO",

                       "Ya existe un comprador con ese documento")


@router.get("/compradores")
def listar_compradores(
        u=Depends(identidad),
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0):

    requiere(u, *LECTURA)

    with SessionLocal() as db:

        q = select(Comprador)

        total = db.scalar(select(func.count()).select_from(q.subquery()))

        filas = db.scalars(q.order_by(Comprador.id)
                           .limit(limit).offset(offset)).all()

        return {"total": total, "limit": limit, "offset": offset,
                "items": [{"id": c.id, "documento": c.documento,
                           "nombre": c.nombre, "correo": c.correo}
                          for c in filas]}


@router.post("/ventas")
def crear(d: CrearVenta, response: Response,
          idempotency_key: Annotated[str, Header(
              min_length=8, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")],
          u=Depends(identidad)):

    # Registro de ventas exclusivo del rol OPERADOR (la PWA)
    requiere(u, "OPERADOR")

    resultado, codigo = service.crear(d, idempotency_key, u)

    response.status_code = codigo

    response.headers["Location"] = f"/api/ventas/{resultado['id']}"

    return resultado


@router.get("/ventas")
def listar_ventas(
        u=Depends(identidad),
        estado: Annotated[str | None, Query(
            pattern=r"^(PENDIENTE|EN_REVISION|COMPLETADA|FALLIDA)$")] = None,
        compradorId: Annotated[int | None, Query(gt=0)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0):

    requiere(u, *LECTURA)

    with SessionLocal() as db:

        q = select(Venta)

        # OPERADOR ve solo sus ventas; CONSULTA y ADMIN ven todas
        if es_operador(u):

            q = q.where(Venta.usuario == u["usuario"])

        if estado:

            q = q.where(Venta.estado == estado)

        if compradorId:

            q = q.where(Venta.comprador_id == compradorId)

        total = db.scalar(select(func.count()).select_from(q.subquery()))

        filas = db.scalars(q.order_by(Venta.id.desc())
                           .limit(limit).offset(offset)).all()

        return {"total": total, "limit": limit, "offset": offset,
                "items": [service.salida(v) for v in filas]}


@router.get("/ventas/{id}")
def obtener(id: int, u=Depends(identidad)):

    requiere(u, *LECTURA)

    with SessionLocal() as db:

        v = db.get(Venta, id)

        if v is None:

            raise ApiError(404, "VENTA_NO_EXISTE", "Venta inexistente")

        if es_operador(u):

            propietario(u, v.usuario)

        return service.salida(v)