from fastapi import APIRouter

from app.api.routers.v1 import payment

router = APIRouter(prefix="/v1")
router.include_router(payment.router)
