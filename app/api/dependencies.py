import os
from typing import Annotated

from fastapi import Depends, status, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import db_helper
from app.repositories.payment import PaymentRepository
from app.services.payment import PaymentService
from app.services.payment_processor import PaymentProcessorService


async def verify_api_key(x_api_key: Annotated[str, Header(alias="X-API-Key")]):
    if settings.api.key != x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )


def get_payment_repository(
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
) -> PaymentRepository:
    return PaymentRepository(session)


def get_payment_processor_service(
    repository: Annotated[PaymentRepository, Depends(get_payment_repository)],
) -> PaymentProcessorService:
    return PaymentProcessorService(repository)


def get_payment_service(
    repository: Annotated[PaymentRepository, Depends(get_payment_repository)],
) -> PaymentService:
    return PaymentService(repository)
