"""Shared test fixtures."""
import pytest
from fastapi.testclient import TestClient

from payment_gateway_api.adapters.in_memory_repository import InMemoryPaymentRepository
from payment_gateway_api.api.routes import get_payment_service
from payment_gateway_api.app import app
from payment_gateway_api.services.payment_service import PaymentService
from tests.fakes.fake_bank_client import FakeBankClient


@pytest.fixture
def fake_bank_client():
    return FakeBankClient(authorized=True)


@pytest.fixture
def repository():
    return InMemoryPaymentRepository()


@pytest.fixture
def payment_service(fake_bank_client, repository):
    return PaymentService(bank_client=fake_bank_client, repository=repository)


@pytest.fixture
def client(payment_service):
    """FastAPI test client with fake adapters injected."""
    app.dependency_overrides[get_payment_service] = lambda: payment_service
    with TestClient(app) as c:
        yield c
    # Restore only the key we overrode, not all overrides
    app.dependency_overrides.pop(get_payment_service, None)


@pytest.fixture
def valid_payment_request():
    """A valid payment request payload."""
    return {
        "card_number": "2222405343248877",
        "expiry_month": 4,
        "expiry_year": 2030,
        "currency": "GBP",
        "amount": 100,
        "cvv": "123",
    }
