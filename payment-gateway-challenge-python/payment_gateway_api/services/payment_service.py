import logging
from uuid import UUID, uuid4

from payment_gateway_api.domain.enums import PaymentStatus
from payment_gateway_api.domain.exceptions import PaymentNotFoundError, PaymentValidationError
from payment_gateway_api.domain.models import Payment
from payment_gateway_api.domain.validators import get_last_four, validate_payment_request
from payment_gateway_api.ports.clients.bank import BankClient
from payment_gateway_api.dtos.bank import BankPaymentRequest
from payment_gateway_api.ports.repository.payments import PaymentRepository


logger = logging.getLogger(__name__)


class PaymentService:
    """Orchestrates payment processing and retrieval.

    Depends on abstractions (ports), not concrete adapters.
    """

    def __init__(
        self, bank_client: BankClient, repository: PaymentRepository
    ) -> None:
        self._bank_client = bank_client
        self._repository = repository

    async def process_payment(
        self,
        card_number: str,
        expiry_month: int,
        expiry_year: int,
        currency: str,
        amount: int,
        cvv: str,
    ) -> Payment:
        """Process a payment: validate → call bank → store → return.

        Raises:
            PaymentValidationError: If input fails validation (Rejected).
            BankError: If bank call fails (502).
        """
        payment_id = uuid4()
        logger.info("Processing payment %s", payment_id)

        # Step 1: Validate — raises PaymentValidationError if invalid
        validate_payment_request(
            card_number=card_number,
            expiry_month=expiry_month,
            expiry_year=expiry_year,
            currency=currency,
            amount=amount,
            cvv=cvv,
        )

        # Step 2: Call bank — adapter handles format conversion
        bank_request = BankPaymentRequest(
            card_number=card_number,
            expiry_month=expiry_month,
            expiry_year=expiry_year,
            currency=currency,
            amount=amount,
            cvv=cvv,
        )
        # CVV is in bank_request only — after this call, it's gone
        bank_response = await self._bank_client.process_payment(bank_request)

        logger.info(
            "Bank response for payment %s: authorized=%s",
            payment_id,
            bank_response.authorized,
        )

        # Step 3: Build and store payment (no CVV, no full card number)
        status = (
            PaymentStatus.AUTHORIZED
            if bank_response.authorized
            else PaymentStatus.DECLINED
        )

        payment = Payment(
            id=payment_id,
            status=status,
            last_four_card_digits=get_last_four(card_number),
            expiry_month=expiry_month,
            expiry_year=expiry_year,
            currency=currency,
            amount=amount,
            authorization_code=bank_response.authorization_code,
        )

        await self._repository.save(payment)
        logger.info("Payment %s stored with status %s", payment_id, status.value)

        return payment

    async def get_payment(self, payment_id: UUID) -> Payment:
        """Retrieve a previously processed payment by ID.

        Raises:
            PaymentNotFoundError: If no payment exists with the given ID.
        """
        payment = await self._repository.get(payment_id)
        if payment is None:
            raise PaymentNotFoundError(str(payment_id))
        return payment
