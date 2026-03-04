"""End-to-end tests against the real bank simulator.

Requires:
  - Bank simulator running: `docker compose up -d`
  - Gateway server running: `python3 main.py`

Run with: pytest tests/e2e/ -v
Skip if bank simulator isn't available: these tests are marked with
`pytest.mark.e2e` so they can be selectively included/excluded.
"""
import os

import pytest
import httpx

# Gateway base URL — default assumes server running locally
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")
BANK_URL = os.getenv("BANK_SIMULATOR_URL", "http://localhost:8080")


def _bank_is_available() -> bool:
    """Check if the bank simulator is reachable."""
    try:
        r = httpx.get(BANK_URL, timeout=2.0)
        return True
    except Exception:
        return False


def _gateway_is_available() -> bool:
    """Check if the gateway is reachable."""
    try:
        r = httpx.get(f"{GATEWAY_URL}/", timeout=2.0)
        return r.status_code == 200
    except Exception:
        return False


skip_if_no_infra = pytest.mark.skipif(
    not (_bank_is_available() and _gateway_is_available()),
    reason="Bank simulator or gateway not running (start with: docker compose up -d && python3 main.py)",
)


@skip_if_no_infra
class TestE2EAuthorizedPayment:
    """Card ending in odd digit → bank authorizes."""

    def test_odd_card_authorized(self):
        response = httpx.post(
            f"{GATEWAY_URL}/payments",
            json={
                "card_number": "2222405343248877",  # ends in 7 (odd)
                "expiry_month": 4,
                "expiry_year": 2030,
                "currency": "GBP",
                "amount": 100,
                "cvv": "123",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "Authorized"
        assert data["last_four_card_digits"] == "8877"
        assert data["currency"] == "GBP"
        assert data["amount"] == 100
        assert "id" in data
        # CVV and full card number must never appear
        assert "cvv" not in data
        assert "card_number" not in data

    def test_authorized_payment_retrievable(self):
        # Create
        post_resp = httpx.post(
            f"{GATEWAY_URL}/payments",
            json={
                "card_number": "2222405343248871",  # ends in 1 (odd)
                "expiry_month": 6,
                "expiry_year": 2030,
                "currency": "USD",
                "amount": 5050,
                "cvv": "456",
            },
        )
        assert post_resp.status_code == 200
        payment_id = post_resp.json()["id"]

        # Retrieve
        get_resp = httpx.get(f"{GATEWAY_URL}/payments/{payment_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["id"] == payment_id
        assert get_resp.json()["status"] == "Authorized"
        assert get_resp.json() == post_resp.json()


@skip_if_no_infra
class TestE2EDeclinedPayment:
    """Card ending in even (non-zero) digit → bank declines."""

    def test_even_card_declined(self):
        response = httpx.post(
            f"{GATEWAY_URL}/payments",
            json={
                "card_number": "2222405343248874",  # ends in 4 (even)
                "expiry_month": 4,
                "expiry_year": 2030,
                "currency": "GBP",
                "amount": 100,
                "cvv": "123",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "Declined"
        assert data["last_four_card_digits"] == "8874"


@skip_if_no_infra
class TestE2EBankUnavailable:
    """Card ending in 0 → bank returns 503."""

    def test_zero_card_returns_502(self):
        response = httpx.post(
            f"{GATEWAY_URL}/payments",
            json={
                "card_number": "2222405343248870",  # ends in 0
                "expiry_month": 4,
                "expiry_year": 2030,
                "currency": "GBP",
                "amount": 100,
                "cvv": "123",
            },
        )

        assert response.status_code == 502


@skip_if_no_infra
class TestE2ERejectedPayment:
    """Invalid input → rejected, bank never called."""

    def test_invalid_input_rejected(self):
        response = httpx.post(
            f"{GATEWAY_URL}/payments",
            json={
                "card_number": "abc",
                "expiry_month": 13,
                "expiry_year": 2020,
                "currency": "JPY",
                "amount": -1,
                "cvv": "1",
            },
        )

        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "Rejected"
        assert len(data["errors"]) >= 4


@skip_if_no_infra
class TestE2ENotFound:
    """GET unknown payment → 404."""

    def test_unknown_payment_404(self):
        response = httpx.get(
            f"{GATEWAY_URL}/payments/550e8400-e29b-41d4-a716-446655440000"
        )
        assert response.status_code == 404
