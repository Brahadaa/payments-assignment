import logging

import httpx

from payment_gateway_api.config import Config
from payment_gateway_api.domain.exceptions import BankError
from payment_gateway_api.dtos.bank import BankPaymentRequest, BankPaymentResponse


logger = logging.getLogger(__name__)


class HttpBankClient:
    """Adapter: calls the acquiring bank simulator over HTTP."""

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._client = http_client
        self._base_url = Config.BANK_SIMULATOR_URL

    async def process_payment(
        self, request: BankPaymentRequest
    ) -> BankPaymentResponse:
        url = f"{self._base_url}/payments"
        payload = {
            "card_number": request.card_number,
            "expiry_date": f"{request.expiry_month:02d}/{request.expiry_year}",
            "currency": request.currency,
            "amount": request.amount,
            "cvv": request.cvv,
        }

        try:
            response = await self._client.post(url, json=payload)
        except httpx.TimeoutException:
            logger.error("Bank request timed out")
            raise BankError("Bank request timed out")
        except httpx.RequestError as exc:
            logger.error("Bank request failed: %s", exc)
            raise BankError(f"Bank request failed: {exc}")

        if response.status_code == 200:
            data = response.json()
            return BankPaymentResponse(
                authorized=data["authorized"],
                authorization_code=data.get("authorization_code", ""),
            )

        if response.status_code == 503:
            logger.error("Bank returned 503 Service Unavailable")
            raise BankError(
                "Bank is unavailable", status_code=response.status_code
            )

        # 400 or other unexpected status — likely a bug in our request
        logger.error(
            "Unexpected bank response: status=%d body=%s",
            response.status_code,
            response.text,
        )
        raise BankError(
            f"Unexpected bank response: {response.status_code}",
            status_code=response.status_code,
        )
