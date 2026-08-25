from uuid import uuid4

import structlog
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette import status

from app.api.schemas.payment import PaymentProcessMessage
from app.broker.broker import rabbit_broker
from app.broker.exchanges import main_exchange
from app.db.models import PaymentModel, PaymentStatus, OutboxModel
from app.repositories.payment import PaymentRepository
from app.services.dto import PaymentCreateDTO, PaymentProcessDTO


class PaymentService:

    def __init__(self, repository: PaymentRepository) -> None:
        self._repo = repository

    async def create_payment(self, dto: PaymentCreateDTO) -> PaymentModel:
        payment_model = PaymentModel(
            amount=dto.amount,
            currency=dto.currency,
            description=dto.description,
            meta_data=dto.meta_data,
            status=PaymentStatus.PENDING,
            idempotency_key=dto.idempotency_key,
            webhook_url=dto.webhook_url,
        )
        existing = await self._repo.get_payment_by_idempotency_key(dto.idempotency_key)
        if existing:
            if (
                existing.amount == dto.amount
                and existing.currency == dto.currency
                and existing.description == dto.description
                and existing.meta_data == dto.meta_data
                and existing.webhook_url == dto.webhook_url
            ):
                return existing
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency key already used with different payload",
                )

        try:
            await self._repo.create_payment(payment_model)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already in use",
            )

        operation_id = structlog.contextvars.get_contextvars().get("operation_id")
        payload = PaymentProcessMessage(
            operation_id=operation_id,
            payment_id=payment_model.id,
            idempotency_key=dto.idempotency_key,
            created_at=payment_model.created_at,
        )
        outbox_model = OutboxModel(
            aggregate_id=payment_model.id,
            event_type="payments.new",
            payload=payload.model_dump(mode="json"),
        )
        await self._repo.create_outbox_event(outbox_model)

        return payment_model

    async def get_payment(self, payment_id: int) -> PaymentModel:
        payment = await self._repo.get_payment(payment_id=payment_id)
        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found"
            )
        return payment
