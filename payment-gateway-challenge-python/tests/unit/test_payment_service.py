"""Unit tests for PaymentService."""
import pytest

from payment_gateway_api.adapters.in_memory_repository import InMemoryPaymentRepository
from payment_gateway_api.domain.enums import PaymentStatus
from payment_gateway_api.domain.exceptions import BankError, PaymentNotFoundError, PaymentValidationError
from payment_gateway_api.services.payment_service import PaymentService
from tests.fakes.fake_bank_client import FakeBankClient


# --- Helpers ---

def _valid_args():
    return {
        "card_number": "2222405343248877",
        "expiry_month": 4,
        "expiry_year": 2030,
        "currency": "GBP",
        "amount": 100,
        "cvv": "123",
    }


def _make_service(authorized: bool = True) -> tuple[PaymentService, FakeBankClient, InMemoryPaymentRepository]:
    bank = FakeBankClient(authorized=authorized)
    repo = InMemoryPaymentRepository()
    return PaymentService(bank_client=bank, repository=repo), bank, repo


# --- Authorized Flow ---

class TestAuthorizedFlow:

    @pytest.mark.asyncio
    async def test_authorized_payment(self):
        service, bank, repo = _make_service(authorized=True)
        payment = await service.process_payment(**_valid_args())

        assert payment.status == PaymentStatus.AUTHORIZED
        assert payment.last_four_card_digits == "8877"
        assert payment.currency == "GBP"
        assert payment.amount == 100
        assert payment.authorization_code == "test-auth-code-123"

    @pytest.mark.asyncio
    async def test_authorized_payment_stored(self):
        service, bank, repo = _make_service(authorized=True)
        payment = await service.process_payment(**_valid_args())

        stored = await repo.get(payment.id)
        assert stored is not None
        assert stored.id == payment.id

    @pytest.mark.asyncio
    async def test_bank_receives_correct_expiry_fields(self):
        service, bank, repo = _make_service(authorized=True)
        await service.process_payment(**_valid_args())

        assert bank.last_request is not None
        assert bank.last_request.expiry_month == 4
        assert bank.last_request.expiry_year == 2030

    @pytest.mark.asyncio
    async def test_cvv_sent_to_bank(self):
        service, bank, repo = _make_service(authorized=True)
        await service.process_payment(**_valid_args())

        assert bank.last_request.cvv == "123"

    @pytest.mark.asyncio
    async def test_cvv_not_stored_in_payment(self):
        service, bank, repo = _make_service(authorized=True)
        payment = await service.process_payment(**_valid_args())

        # Payment model has no CVV attribute
        assert not hasattr(payment, "cvv")


# --- Declined Flow ---

class TestDeclinedFlow:

    @pytest.mark.asyncio
    async def test_declined_payment(self):
        service, bank, repo = _make_service(authorized=False)
        payment = await service.process_payment(**_valid_args())

        assert payment.status == PaymentStatus.DECLINED
        assert payment.authorization_code == ""

    @pytest.mark.asyncio
    async def test_declined_payment_stored(self):
        service, bank, repo = _make_service(authorized=False)
        payment = await service.process_payment(**_valid_args())

        stored = await repo.get(payment.id)
        assert stored is not None
        assert stored.status == PaymentStatus.DECLINED


# --- Rejected Flow ---

class TestRejectedFlow:

    @pytest.mark.asyncio
    async def test_invalid_input_raises_validation_error(self):
        service, bank, repo = _make_service(authorized=True)

        with pytest.raises(PaymentValidationError):
            await service.process_payment(
                card_number="abc",
                expiry_month=13,
                expiry_year=2020,
                currency="XYZ",
                amount=-1,
                cvv="1",
            )

    @pytest.mark.asyncio
    async def test_bank_not_called_on_invalid_input(self):
        service, bank, repo = _make_service(authorized=True)

        with pytest.raises(PaymentValidationError):
            await service.process_payment(
                card_number="abc",
                expiry_month=13,
                expiry_year=2020,
                currency="XYZ",
                amount=-1,
                cvv="1",
            )

        assert bank.call_count == 0


# --- Bank Error Handling ---

class TestBankErrorHandling:

    @pytest.mark.asyncio
    async def test_bank_error_propagated(self):
        """When bank raises an error, service should propagate BankError."""
        bank = FakeBankClient(authorized=True)
        repo = InMemoryPaymentRepository()
        service = PaymentService(bank_client=bank, repository=repo)

        # Make the bank raise an error
        async def _raise_error(request):
            raise BankError("Bank is unavailable", status_code=503)

        bank.process_payment = _raise_error

        with pytest.raises(BankError):
            await service.process_payment(**_valid_args())

    @pytest.mark.asyncio
    async def test_payment_not_stored_on_bank_error(self):
        """If bank fails, no payment should be stored."""
        bank = FakeBankClient(authorized=True)
        repo = InMemoryPaymentRepository()
        service = PaymentService(bank_client=bank, repository=repo)

        async def _raise_error(request):
            raise BankError("Bank timeout")

        bank.process_payment = _raise_error

        with pytest.raises(BankError):
            await service.process_payment(**_valid_args())

        # Nothing should be stored
        assert len(repo._store) == 0


# --- Retrieval ---

class TestPaymentRetrieval:

    @pytest.mark.asyncio
    async def test_get_existing_payment(self):
        service, bank, repo = _make_service(authorized=True)
        payment = await service.process_payment(**_valid_args())

        retrieved = await service.get_payment(payment.id)
        assert retrieved is not None
        assert retrieved.id == payment.id

    @pytest.mark.asyncio
    async def test_get_nonexistent_payment_raises_not_found(self):
        from uuid import uuid4
        service, bank, repo = _make_service(authorized=True)

        with pytest.raises(PaymentNotFoundError):
            await service.get_payment(uuid4())
