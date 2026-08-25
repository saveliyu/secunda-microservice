from app.core.logging import setup_logging

setup_logging()

import asyncio
import time
from datetime import datetime, timezone, timedelta
from contextlib import asynccontextmanager

import structlog
from faststream import FastStream
from sqlalchemy import select, update

from app.api.schemas.payment import PaymentProcessMessage
from app.broker.broker import rabbit_broker
from app.broker.exchanges import main_exchange, main_queue, dlx_exchange, retry_exchange
from app.db.models import OutboxModel, OutboxStatus, PaymentStatus, PaymentModel
from app.db.session import db_helper
from app.repositories.payment import PaymentRepository
from app.services.dto import PaymentProcessDTO
from app.services.payment_processor import PaymentProcessorService

from app.broker.exchanges import retry_queue, dlq_queue

logger = structlog.get_logger(__name__)


async def outbox_rely_loop():
    logger.info("Starting outbox loop")
    while True:
        async with db_helper.session_factory() as session:
            result = await session.execute(
                select(OutboxModel)
                .where(OutboxModel.status == OutboxStatus.PENDING)
                .order_by(OutboxModel.created_at.asc())
                .limit(50)
                .with_for_update(skip_locked=True)
            )

            events = result.scalars().all()
            count = len(events)
            for event in events:
                message = PaymentProcessMessage.model_validate(event.payload)
                await rabbit_broker.publish(
                    message=message,
                    exchange=main_exchange,
                    routing_key="payments.new",
                )
                event.status = OutboxStatus.PUBLISHED
                event.published_at = datetime.now(timezone.utc)
            await session.commit()
            if count > 0:
                logger.info(f"Outbox published {count} events")
        await asyncio.sleep(1)


@asynccontextmanager
async def lifespan():
    task = asyncio.create_task(outbox_rely_loop())
    yield
    task.cancel()


app = FastStream(rabbit_broker, lifespan=lifespan)


@rabbit_broker.subscriber(main_queue, exchange=main_exchange)
async def handle_payment(message: PaymentProcessMessage):
    start = time.perf_counter()
    async with db_helper.session_factory() as session:
        repository = PaymentRepository(session)
        service = PaymentProcessorService(repository)
        payment_model = await repository.get_payment(message.payment_id)
        if not payment_model:
            logger.error(
                f"Payment not found",
                operation_id=message.operation_id,
                payment_id=message.payment_id,
            )
            return
        try:
            success = await service.process(
                PaymentProcessDTO(
                    operation_id=message.operation_id,
                    payment_id=message.payment_id,
                    idempotency_key=message.idempotency_key,
                    created_at=message.created_at,
                )
            )
            await session.commit()
        except Exception as e:
            await session.rollback()

            await session.execute(
                update(PaymentModel)
                .where(PaymentModel.id == message.payment_id)
                .values(attempts=PaymentModel.attempts + 1)
            )
            await session.commit()

            result = await session.execute(
                select(PaymentModel).where(PaymentModel.id == message.payment_id)
            )
            payment_model = result.scalar_one_or_none()

            if payment_model.attempts >= 3:
                logger.error(
                    "Payment failed after 3 attempts, sending to DLQ",
                    operation_id=message.operation_id,
                    payment_id=message.payment_id,
                )
                await rabbit_broker.publish(
                    message,
                    exchange=dlx_exchange,
                    routing_key="payments.new.dlq",
                )
                payment_model.status = PaymentStatus.FAILED
                await session.commit()
                return
            delay_ms = 2**payment_model.attempts * 1000
            logger.warning(
                "Payment failed, scheduling retry",
                operation_id=message.operation_id,
                payment_id=message.payment_id,
                attempt=payment_model.attempts,
                delay_ms=delay_ms,
            )

            await rabbit_broker.publish(
                message,
                exchange=retry_exchange,
                routing_key="payments.retry",
                headers={"x-delay": delay_ms},  # ключевая замена вместо expiration
            )
            return

    logger.info(
        "Payment processed",
        duration_ms=round((time.perf_counter() - start) * 1000),
        payment_id=message.payment_id,
        operation_id=str(message.operation_id)[:8],
        success=success,
    )


@rabbit_broker.subscriber(dlq_queue, exchange=dlx_exchange)
async def dlq_handler(message: PaymentProcessMessage):
    logger.info(
        "Payment landed in DLQ",
        operation_id=message.operation_id,
        payment_id=message.payment_id,
    )


@rabbit_broker.subscriber(retry_queue, exchange=retry_exchange)
async def retry_handler(message: PaymentProcessMessage):
    logger.info(
        "Republishing payment to main queue",
        operation_id=message.operation_id,
        payment_id=message.payment_id,
    )
    await rabbit_broker.publish(
        message,
        exchange=main_exchange,
        routing_key="payments.new",
    )
