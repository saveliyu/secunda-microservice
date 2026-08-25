import logging

from faststream import FastStream
from faststream.rabbit import RabbitBroker

from app.core.config import settings

rabbit_broker = RabbitBroker(settings.faststream.rabbitmq_url)
