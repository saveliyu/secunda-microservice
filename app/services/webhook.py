import asyncio
import httpx
import structlog

logger = structlog.get_logger(__name__)


async def send_payment_webhook(
    url: str, status: str, operation_id: str, payment_id: int, max_attempts: int = 4
):
    async with httpx.AsyncClient() as client:
        for attempt in range(1, max_attempts + 1):
            try:
                r = await client.post(
                    url=url, json={"payment": {"id": payment_id, "status": status}}
                )
                if r.status_code == 200:
                    logger.info(
                        "Payment webhook successfully sent.",
                        payment_id=payment_id,
                        operation_id=operation_id,
                        attempts=attempt,
                    )
                    return True
                logger.info(
                    "Webhook failed.",
                    payment_id=payment_id,
                    operation_id=operation_id,
                    attempts=attempt,
                )
            except Exception as e:
                logger.warning(
                    "Webhook request failed",
                    payment_id=payment_id,
                    operation_id=operation_id,
                    attempt=attempt,
                    error=str(e),
                )
            if attempt < max_attempts:
                delay = 2 ** (attempt - 1)
                await asyncio.sleep(delay)
    logger.error(
        "Payment webhook delivery failed",
        payment_id=payment_id,
        operation_id=operation_id,
    )
    return False
