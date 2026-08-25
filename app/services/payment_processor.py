import asyncio
import random

from app.repositories.payment import PaymentRepository
from app.services.dto import PaymentProcessDTO
from app.services.webhook import send_payment_webhook


class PaymentProcessorService:
    def __init__(self, repository: PaymentRepository) -> None:
        self._repo = repository

    async def process(self, dto: PaymentProcessDTO):
        payment_model = await self._repo.get_payment(dto.payment_id)
        await asyncio.sleep(random.uniform(2, 5))
        success = random.random() < 0.9
        if not success:
            raise Exception()

        await self._repo.mark_succeeded(payment_model)
        if payment_model.webhook_url:
            await send_payment_webhook(
                url=str(payment_model.webhook_url),
                status=str(payment_model.status),
                operation_id=str(dto.operation_id)[:8],
                payment_id=dto.payment_id,
            )
        return success
