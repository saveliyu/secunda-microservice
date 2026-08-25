from typing import Annotated

from fastapi import APIRouter, Body, status, Header, Depends

from app.api.dependencies import get_payment_service
from app.api.schemas.payment import PaymentCreate, PaymentCreateResponse, PaymentDetail
from app.services.dto import PaymentCreateDTO
from app.services.payment import PaymentService

router = APIRouter(tags=["payment"], prefix="/payment")

service_dependence = Annotated[PaymentService, Depends(get_payment_service)]


@router.post(
    "/", response_model=PaymentCreateResponse, status_code=status.HTTP_202_ACCEPTED
)
async def create_payment(
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    data: Annotated[PaymentCreate, Body()],
    service: service_dependence,
):
    dto = PaymentCreateDTO(
        idempotency_key=idempotency_key,
        amount=data.amount,
        currency=data.currency,
        description=data.description,
        meta_data=data.meta_data,
        webhook_url=data.webhook_url,
    )
    payment = await service.create_payment(dto=dto)
    return PaymentCreateResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )


@router.get("/{payment_id}", response_model=PaymentDetail)
async def get_payment(payment_id: int, service: service_dependence):
    payment = await service.get_payment(payment_id=payment_id)
    return payment
