from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from app.db.models import Currency, PaymentStatus


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    currency: Currency
    description: str
    meta_data: dict
    webhook_url: str | None = None


class PaymentCreateResponse(BaseModel):
    payment_id: int
    status: PaymentStatus
    created_at: datetime


class PaymentDetail(BaseModel):
    id: int
    amount: Decimal = Field(gt=0)
    currency: Currency
    description: str
    meta_data: dict
    status: PaymentStatus
    webhook_url: str | None = None
    created_at: datetime
    processed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class PaymentProcessMessage(BaseModel):
    operation_id: str
    payment_id: int
    idempotency_key: str
    created_at: datetime
