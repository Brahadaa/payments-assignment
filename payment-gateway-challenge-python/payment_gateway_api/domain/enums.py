from enum import Enum


class PaymentStatus(str, Enum):
    """Possible states of a payment."""
    AUTHORIZED = "Authorized"
    DECLINED = "Declined"
    REJECTED = "Rejected"
