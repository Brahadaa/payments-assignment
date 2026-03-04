from pydantic import BaseModel, Field


class PaymentRequest(BaseModel):
    """Incoming payment request from merchant."""
    card_number: str = Field(..., min_length=1)
    expiry_month: int
    expiry_year: int
    currency: str = Field(..., min_length=1)
    amount: int
    cvv: str = Field(..., min_length=1)


class PaymentResponse(BaseModel):
    """Response for successfully processed payments (Authorized/Declined)."""
    id: str
    status: str
    last_four_card_digits: str
    expiry_month: int
    expiry_year: int
    currency: str
    amount: int


class ValidationErrorDetail(BaseModel):
    """A single structured validation error."""
    field: str
    code: str
    message: str


class RejectedResponse(BaseModel):
    """Response when payment is rejected due to validation errors."""
    status: str = "Rejected"
    errors: list[ValidationErrorDetail]
