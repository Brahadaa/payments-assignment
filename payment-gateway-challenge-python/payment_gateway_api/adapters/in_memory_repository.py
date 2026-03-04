"""In-memory payment repository backed by a dict.

Uses asyncio.Lock for safe concurrent access — ready for
multi-worker or high-throughput deployment scenarios.
"""
import asyncio
from typing import Optional
from uuid import UUID

from payment_gateway_api.domain.models import Payment


class InMemoryPaymentRepository:
    """
    The lock ensures atomicity under concurrent async access
    (e.g., multiple in-flight payment requests writing simultaneously).
    """

    def __init__(self) -> None:
        self._store: dict[UUID, Payment] = {}
        self._lock = asyncio.Lock()

    async def save(self, payment: Payment) -> None:
        async with self._lock:
            self._store[payment.id] = payment

    async def get(self, payment_id: UUID) -> Optional[Payment]:
        async with self._lock:
            return self._store.get(payment_id)
