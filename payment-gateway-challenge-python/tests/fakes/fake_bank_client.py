"""Fake bank client for testing."""
from payment_gateway_api.dtos.bank import BankPaymentRequest, BankPaymentResponse


class FakeBankClient:
    """Test double for BankClient that returns predictable responses.

    Configurable: set `authorized` and `authorization_code` before calling.
    """

    def __init__(
        self,
        authorized: bool = True,
        authorization_code: str = "test-auth-code-123",
    ) -> None:
        self.authorized = authorized
        self.authorization_code = authorization_code
        self.last_request: BankPaymentRequest | None = None
        self.call_count = 0

    async def process_payment(
        self, request: BankPaymentRequest
    ) -> BankPaymentResponse:
        self.last_request = request
        self.call_count += 1
        return BankPaymentResponse(
            authorized=self.authorized,
            authorization_code=self.authorization_code if self.authorized else "",
        )
