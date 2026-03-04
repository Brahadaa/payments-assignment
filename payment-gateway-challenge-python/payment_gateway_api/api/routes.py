from uuid import UUID

from fastapi import APIRouter, Depends, Request

from payment_gateway_api.api.mappers import to_payment_response
from payment_gateway_api.api.schemas import PaymentRequest, PaymentResponse, RejectedResponse
from payment_gateway_api.services.payment_service import PaymentService


router = APIRouter()


def get_payment_service(request: Request) -> PaymentService:
    """Reads the PaymentService from app.state (set during lifespan)."""
    return request.app.state.payment_service


@router.post(
    "/payments",
    response_model=PaymentResponse,
    responses={422: {"model": RejectedResponse}},
)
async def process_payment(
    request: PaymentRequest,
    service: PaymentService = Depends(get_payment_service),
) -> PaymentResponse:
    """Process a payment. Exceptions are handled by error_handlers.py."""
    payment = await service.process_payment(
        card_number=request.card_number,
        expiry_month=request.expiry_month,
        expiry_year=request.expiry_year,
        currency=request.currency,
        amount=request.amount,
        cvv=request.cvv,
    )
    return to_payment_response(payment)


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    service: PaymentService = Depends(get_payment_service),
) -> PaymentResponse:
    """Retrieve a payment. PaymentNotFoundError handled by error_handlers.py."""
    payment = await service.get_payment(payment_id)
    return to_payment_response(payment)
