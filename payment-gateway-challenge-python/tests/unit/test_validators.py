"""Unit tests for payment validation rules."""
from datetime import date

import pytest

from payment_gateway_api.domain.error_codes import ErrorCode
from payment_gateway_api.domain.exceptions import PaymentValidationError
from payment_gateway_api.domain.validators import get_last_four, validate_payment_request


# --- Helpers ---

def _valid_args(**overrides):
    """Build valid payment args with optional overrides."""
    defaults = {
        "card_number": "2222405343248877",
        "expiry_month": 4,
        "expiry_year": 2030,
        "currency": "GBP",
        "amount": 100,
        "cvv": "123",
    }
    defaults.update(overrides)
    return defaults


def _has_error(errors, code: ErrorCode) -> bool:
    """Check if a specific ErrorCode is present in the error list."""
    return any(e.code == code for e in errors)


# --- Card Number ---

class TestCardNumberValidation:

    def test_valid_14_digit_card(self):
        validate_payment_request(**_valid_args(card_number="12345678901234"))

    def test_valid_19_digit_card(self):
        validate_payment_request(**_valid_args(card_number="1234567890123456789"))

    def test_too_short_card_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(card_number="1234567890123"))
        assert _has_error(exc_info.value.errors, ErrorCode.CARD_NUMBER_INVALID_LENGTH)

    def test_too_long_card_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(card_number="12345678901234567890"))
        assert _has_error(exc_info.value.errors, ErrorCode.CARD_NUMBER_INVALID_LENGTH)

    def test_non_numeric_card_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(card_number="2222ABCD43248877"))
        assert _has_error(exc_info.value.errors, ErrorCode.CARD_NUMBER_NOT_NUMERIC)

    def test_empty_card_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(card_number=""))
        assert _has_error(exc_info.value.errors, ErrorCode.CARD_NUMBER_REQUIRED)


# --- Expiry Date ---

class TestExpiryValidation:

    def test_future_date_valid(self):
        validate_payment_request(**_valid_args(expiry_month=12, expiry_year=2030))

    def test_current_month_valid(self):
        """Card is valid through the end of its expiry month."""
        today = date.today()
        validate_payment_request(
            **_valid_args(expiry_month=today.month, expiry_year=today.year)
        )

    def test_past_month_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(expiry_month=1, expiry_year=2020))
        assert _has_error(exc_info.value.errors, ErrorCode.EXPIRY_DATE_IN_PAST)

    def test_month_too_low_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(expiry_month=0, expiry_year=2030))
        assert _has_error(exc_info.value.errors, ErrorCode.EXPIRY_MONTH_OUT_OF_RANGE)

    def test_month_too_high_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(expiry_month=13, expiry_year=2030))
        assert _has_error(exc_info.value.errors, ErrorCode.EXPIRY_MONTH_OUT_OF_RANGE)

    def test_negative_month_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(expiry_month=-1, expiry_year=2030))
        assert _has_error(exc_info.value.errors, ErrorCode.EXPIRY_MONTH_OUT_OF_RANGE)

    def test_december_future_year_valid(self):
        """December of a future year should always be valid."""
        validate_payment_request(**_valid_args(expiry_month=12, expiry_year=2099))

    def test_negative_year_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(expiry_month=6, expiry_year=-1))
        assert _has_error(exc_info.value.errors, ErrorCode.EXPIRY_DATE_IN_PAST)


# --- Currency ---

class TestCurrencyValidation:

    @pytest.mark.parametrize("currency", ["GBP", "USD", "EUR"])
    def test_supported_currencies_valid(self, currency):
        validate_payment_request(**_valid_args(currency=currency))

    def test_unsupported_currency_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(currency="JPY"))
        assert _has_error(exc_info.value.errors, ErrorCode.CURRENCY_NOT_SUPPORTED)

    def test_lowercase_currency_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(currency="gbp"))
        assert _has_error(exc_info.value.errors, ErrorCode.CURRENCY_NOT_SUPPORTED)


# --- Amount ---

class TestAmountValidation:

    def test_valid_amount(self):
        validate_payment_request(**_valid_args(amount=1))

    def test_zero_amount_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(amount=0))
        assert _has_error(exc_info.value.errors, ErrorCode.AMOUNT_NOT_POSITIVE)

    def test_negative_amount_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(amount=-100))
        assert _has_error(exc_info.value.errors, ErrorCode.AMOUNT_NOT_POSITIVE)

    def test_very_large_amount_valid(self):
        """Gateway should not impose arbitrary upper limits on amount."""
        validate_payment_request(**_valid_args(amount=999_999_999))


# --- CVV ---

class TestCvvValidation:

    def test_3_digit_cvv_valid(self):
        validate_payment_request(**_valid_args(cvv="123"))

    def test_4_digit_cvv_valid(self):
        validate_payment_request(**_valid_args(cvv="1234"))

    def test_2_digit_cvv_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(cvv="12"))
        assert _has_error(exc_info.value.errors, ErrorCode.CVV_INVALID_LENGTH)

    def test_5_digit_cvv_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(cvv="12345"))
        assert _has_error(exc_info.value.errors, ErrorCode.CVV_INVALID_LENGTH)

    def test_non_numeric_cvv_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(cvv="12a"))
        assert _has_error(exc_info.value.errors, ErrorCode.CVV_NOT_NUMERIC)

    def test_empty_cvv_rejected(self):
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(**_valid_args(cvv=""))
        assert _has_error(exc_info.value.errors, ErrorCode.CVV_REQUIRED)


# --- Multiple Errors ---

class TestMultipleErrors:

    def test_collects_all_errors(self):
        """All validation errors should be returned, not just the first."""
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(
                card_number="abc",
                expiry_month=13,
                currency="XYZ",
                expiry_year=2030,
                amount=-1,
                cvv="1",
            )
        assert len(exc_info.value.errors) >= 4

    def test_error_fields_are_set(self):
        """Each error should reference the field it belongs to."""
        with pytest.raises(PaymentValidationError) as exc_info:
            validate_payment_request(
                card_number="abc",
                expiry_month=13,
                currency="XYZ",
                expiry_year=2030,
                amount=-1,
                cvv="1",
            )
        fields = {e.field for e in exc_info.value.errors}
        assert "card_number" in fields
        assert "expiry_month" in fields
        assert "currency" in fields
        assert "amount" in fields
        assert "cvv" in fields


# --- Card Masking ---

class TestGetLastFour:

    def test_returns_last_four(self):
        assert get_last_four("2222405343248877") == "8877"

    def test_preserves_leading_zeros(self):
        assert get_last_four("1234567890120012") == "0012"
