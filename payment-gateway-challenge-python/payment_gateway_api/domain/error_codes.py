from enum import Enum


class ErrorCode(Enum):
    """Centralized error registry — single source of truth for codes and messages.

    Each member is a (code, default_message) tuple.
    Validators reference these directly, never raw strings.

    Usage:
        ErrorCode.CARD_NUMBER_REQUIRED.code    → "CARD_NUMBER_REQUIRED"
        ErrorCode.CARD_NUMBER_REQUIRED.message  → "Card number is required"
    """
    # Card number
    CARD_NUMBER_REQUIRED = ("CARD_NUMBER_REQUIRED", "Card number is required")
    CARD_NUMBER_NOT_NUMERIC = ("CARD_NUMBER_NOT_NUMERIC", "Card number must contain only numeric characters")
    CARD_NUMBER_INVALID_LENGTH = ("CARD_NUMBER_INVALID_LENGTH", "Card number must be between 14 and 19 characters long")

    # Expiry
    EXPIRY_MONTH_OUT_OF_RANGE = ("EXPIRY_MONTH_OUT_OF_RANGE", "Expiry month must be between 1 and 12")
    EXPIRY_DATE_IN_PAST = ("EXPIRY_DATE_IN_PAST", "Expiry date must be in the future")

    # Currency
    CURRENCY_NOT_SUPPORTED = ("CURRENCY_NOT_SUPPORTED", "Currency must be one of: GBP, USD, EUR")

    # Amount
    AMOUNT_NOT_POSITIVE = ("AMOUNT_NOT_POSITIVE", "Amount must be greater than 0")

    # CVV
    CVV_REQUIRED = ("CVV_REQUIRED", "CVV is required")
    CVV_NOT_NUMERIC = ("CVV_NOT_NUMERIC", "CVV must contain only numeric characters")
    CVV_INVALID_LENGTH = ("CVV_INVALID_LENGTH", "CVV must be 3 or 4 characters long")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def message(self) -> str:
        return self.value[1]
