from faststream.rabbit import RabbitExchange, RabbitQueue, ExchangeType

main_exchange = RabbitExchange("payments", type=ExchangeType.DIRECT, durable=True)
main_queue = RabbitQueue(
    "payments.new",
    durable=True,
)

retry_exchange = RabbitExchange(
    "payments.retry.exchange",
    type=ExchangeType.X_DELAYED_MESSAGE,
    durable=True,
    arguments={"x-delayed-type": "direct"},
)
retry_queue = RabbitQueue(
    "payments.retry",
    durable=True,
)

dlx_exchange = RabbitExchange("payments.dlx", type=ExchangeType.DIRECT, durable=True)
dlq_queue = RabbitQueue("payments.new.dlq", durable=True)
