from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Optional

from sqlalchemy import JSON, func, String, Numeric, CheckConstraint, UUID, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class OutboxStatus(StrEnum):
    PENDING = "pending"
    PUBLISHED = "published"


class Currency(StrEnum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


class PaymentStatus(StrEnum):
    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True)


class PaymentModel(Base):
    __tablename__ = "payment"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_payment_amount_positive"),)

    amount: Mapped[Decimal] = mapped_column(Numeric(19, 2))
    currency: Mapped[Currency]
    description: Mapped[str]
    meta_data: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[PaymentStatus] = mapped_column(
        default=PaymentStatus.PENDING, index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    webhook_url: Mapped[Optional[str]]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    processed_at: Mapped[Optional[datetime]]

    attempts: Mapped[Optional[int]] = mapped_column(default=0)

    def __repr__(self) -> str:
        return (
            f"<Payment id={self.id} status={self.status} "
            f"amount={self.amount} {self.currency}>"
        )


class OutboxModel(Base):
    __tablename__ = "outbox"

    aggregate_id: Mapped[int]
    event_type: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[OutboxStatus] = mapped_column(default=OutboxStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
