import json

import pika
from pika.exceptions import AMQPError

from app.config import RABBITMQ_URL, RABBITMQ_QUEUE

class FalloPublicacion(Exception):
    pass

def publicar(evento: dict):
    """Publica un mensaje persistente en una cola durable y espera la
    confirmación del broker. Lanza FalloPublicacion si no se confirmó."""

    params = pika.URLParameters(RABBITMQ_URL)
    params.socket_timeout = 3
    params.blocked_connection_timeout = 3
    params.connection_attempts = 1

    try:
        conexion = pika.BlockingConnection(params)

        try:
            canal = conexion.channel()
            canal.queue_declare(queue=RABBITMQ_QUEUE, durable=True)
            canal.confirm_delivery()
            canal.basic_publish(
                exchange="",
                routing_key=RABBITMQ_QUEUE,
                body=json.dumps(evento).encode("utf-8"),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,                 # persistente
                    message_id=evento["eventoId"],
                    type=evento["tipo"]),
                mandatory=True)
        finally:
            if conexion.is_open:
                conexion.close()

    except (AMQPError, OSError) as ex:
        raise FalloPublicacion(str(ex))