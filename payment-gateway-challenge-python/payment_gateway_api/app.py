from contextlib import asynccontextmanager
from typing import Dict

import httpx
from fastapi import FastAPI

from payment_gateway_api.adapters.http_bank_client import HttpBankClient
from payment_gateway_api.adapters.in_memory_repository import InMemoryPaymentRepository
from payment_gateway_api.api.error_handlers import register_error_handlers
from payment_gateway_api.api.routes import router
from payment_gateway_api.config import Config
from payment_gateway_api.services.payment_service import PaymentService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage app lifecycle: create/close HTTP client."""
    repository = InMemoryPaymentRepository()
    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(Config.BANK_TIMEOUT_SECONDS)
    )
    bank_client = HttpBankClient(http_client)

    app.state.payment_service = PaymentService(
        bank_client=bank_client, repository=repository
    )

    yield

    await http_client.aclose()


app = FastAPI(title="Payment Gateway API", lifespan=lifespan)


@app.get("/")
async def ping() -> Dict[str, str]:
    return {"app": "payment-gateway-api"}


app.include_router(router)
register_error_handlers(app)
