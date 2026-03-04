from datetime import date
from dataclasses import dataclass

from payment_gateway_api.domain.error_codes import ErrorCode
from payment_gateway_api.domain.exceptions import PaymentValidationError


# Supported currencies — defined here as a domain constant.
# In production, this would be configurable per merchant.
SUPPORTED_CURRENCIES = ("GBP", "USD", "EUR")


@dataclass(frozen=True)
class ValidationError:
    """A structured validation error."""
    field: str
    code: ErrorCode

    @property
    def message(self) -> str:
        return self.code.message


def validate_payment_request(
    card_number: str,
    expiry_month: int,
    expiry_year: int,
    currency: str,
    amount: int,
    cvv: str,
) -> None:
    """Validate all fields of a payment request.

    Collects all errors and raises PaymentValidationError if any are found.
    Does NOT call the bank — this is pure validation.
    """
    errors: list[ValidationError] = []

    errors.extend(_validate_card_number(card_number))
    errors.extend(_validate_expiry(expiry_month, expiry_year))
    errors.extend(_validate_currency(currency))
    errors.extend(_validate_amount(amount))
    errors.extend(_validate_cvv(cvv))

    if errors:
        raise PaymentValidationError(errors)


def _validate_card_number(card_number: str) -> list[ValidationError]:
    errors = []
    if not card_number:
        errors.append(ValidationError("card_number", ErrorCode.CARD_NUMBER_REQUIRED))
        return errors
    if not card_number.isdigit():
        errors.append(ValidationError("card_number", ErrorCode.CARD_NUMBER_NOT_NUMERIC))
    if not (14 <= len(card_number) <= 19):
        errors.append(ValidationError("card_number", ErrorCode.CARD_NUMBER_INVALID_LENGTH))
    return errors


def _validate_expiry(month: int, year: int) -> list[ValidationError]:
    errors = []
    if not (1 <= month <= 12):
        errors.append(ValidationError("expiry_month", ErrorCode.EXPIRY_MONTH_OUT_OF_RANGE))
    else:
        today = date.today()
        if (year, month) < (today.year, today.month):
            errors.append(ValidationError("expiry_date", ErrorCode.EXPIRY_DATE_IN_PAST))
    return errors


def _validate_currency(currency: str) -> list[ValidationError]:
    if currency not in SUPPORTED_CURRENCIES:
        return [ValidationError("currency", ErrorCode.CURRENCY_NOT_SUPPORTED)]
    return []


def _validate_amount(amount: int) -> list[ValidationError]:
    if amount <= 0:
        return [ValidationError("amount", ErrorCode.AMOUNT_NOT_POSITIVE)]
    return []


def _validate_cvv(cvv: str) -> list[ValidationError]:
    errors = []
    if not cvv:
        errors.append(ValidationError("cvv", ErrorCode.CVV_REQUIRED))
        return errors
    if not cvv.isdigit():
        errors.append(ValidationError("cvv", ErrorCode.CVV_NOT_NUMERIC))
    if not (3 <= len(cvv) <= 4):
        errors.append(ValidationError("cvv", ErrorCode.CVV_INVALID_LENGTH))
    return errors


def get_last_four(card_number: str) -> str:
    """Extract the last 4 digits of a card number.

    Returns str (not int) to preserve leading zeros.
    """
    return card_number[-4:]
