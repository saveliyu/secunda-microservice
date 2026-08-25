from datetime import datetime
from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID

from app.db.models import Currency


@dataclass(frozen=True, slots=True)
class PaymentCreateDTO:
    idempotency_key: str
    amount: Decimal
    currency: Currency
    description: str
    meta_data: dict = field(default_factory=dict)
    webhook_url: str | None = None


@dataclass(frozen=True, slots=True)
class PaymentProcessDTO:
    operation_id: str
    payment_id: int
    idempotency_key: str
    created_at: datetime
