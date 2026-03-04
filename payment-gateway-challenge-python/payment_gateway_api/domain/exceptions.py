class PaymentValidationError(Exception):
    """Raised when payment request fails domain validation.

    Contains a list of structured ValidationError objects (code + message).
    """
    def __init__(self, errors: list):
        self.errors = errors
        super().__init__(f"Validation failed: {len(errors)} error(s)")


class BankError(Exception):
    """Raised when the bank returns an unexpected error (e.g., 503, timeout)."""
    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


class PaymentNotFoundError(Exception):
    """Raised when a requested payment does not exist."""
    def __init__(self, payment_id: str):
        self.payment_id = payment_id
        super().__init__(f"Payment {payment_id} not found")
