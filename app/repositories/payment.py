from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import PaymentModel, PaymentStatus, OutboxModel
from app.services.dto import PaymentCreateDTO


class PaymentRepository:

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_payment(self, payment_model: PaymentModel) -> None:
        self._session.add(payment_model)
        await self._session.flush()

    async def get_payment(self, payment_id: int) -> PaymentModel | None:
        return await self._session.get(PaymentModel, payment_id)

    async def get_payment_by_idempotency_key(
        self, idempotency_key: str
    ) -> PaymentModel | None:
        result = await self._session.execute(
            select(PaymentModel).where(PaymentModel.idempotency_key == idempotency_key)
        )
        payment = result.scalars().first()
        return payment

    async def mark_succeeded(self, payment_model: PaymentModel) -> None:
        payment_model.status = PaymentStatus.SUCCEEDED
        await self._session.flush()

    async def mark_failed(self, payment_model: PaymentModel) -> None:
        payment_model.status = PaymentStatus.FAILED
        await self._session.flush()

    async def create_outbox_event(self, outbox_model: OutboxModel) -> None:
        self._session.add(outbox_model)
        await self._session.flush()
