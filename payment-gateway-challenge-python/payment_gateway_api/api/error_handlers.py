import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from payment_gateway_api.domain.enums import PaymentStatus
from payment_gateway_api.domain.exceptions import BankError, PaymentNotFoundError, PaymentValidationError


logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    """Register global exception handlers.

    Centralizes all exception → HTTP response mapping.
    Routes stay thin — they just call the service and return.
    """

    @app.exception_handler(PaymentValidationError)
    async def validation_error_handler(
        request: Request, exc: PaymentValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "status": PaymentStatus.REJECTED.value,
                "errors": [
                    {"field": e.field, "code": e.code.code, "message": e.message}
                    for e in exc.errors
                ],
            },
        )

    @app.exception_handler(PaymentNotFoundError)
    async def payment_not_found_handler(
        request: Request, exc: PaymentNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": "Payment not found"},
        )

    @app.exception_handler(BankError)
    async def bank_error_handler(
        request: Request, exc: BankError
    ) -> JSONResponse:
        logger.error("Bank error: %s", exc)
        return JSONResponse(
            status_code=502,
            content={"error": "Payment could not be processed. Please retry."},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error"},
        )
