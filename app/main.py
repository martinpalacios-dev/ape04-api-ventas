import threading

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.errors import instalar
from app.routers.ventas import router
from app.services.venta_service import reintentar_pendientes


def _bucle_reintentos(detener: threading.Event):

    while True:

        try:

            reintentar_pendientes()

        except Exception as ex:

            print("Reintento de eventos pendientes falló:", ex)

        if detener.wait(15):

            break


@asynccontextmanager
async def lifespan(app: FastAPI):

    detener = threading.Event()

    threading.Thread(target=_bucle_reintentos, args=(detener,),

                     daemon=True).start()

    yield

    detener.set()


app = FastAPI(title="API de ventas de vehículos", version="1.0.0",

              lifespan=lifespan)

instalar(app)

app.include_router(router)

@app.get("/health")

def health():

    return {"status": "UP"}