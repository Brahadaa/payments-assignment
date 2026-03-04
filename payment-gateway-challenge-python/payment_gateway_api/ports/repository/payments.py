"""Port: PaymentRepository protocol — how the gateway persists payments."""
from typing import Optional, Protocol
from uuid import UUID

from payment_gateway_api.domain.models import Payment


class PaymentRepository(Protocol):
    """Port: How the gateway stores and retrieves payments."""

    async def save(self, payment: Payment) -> None: ...
    async def get(self, payment_id: UUID) -> Optional[Payment]: ...
