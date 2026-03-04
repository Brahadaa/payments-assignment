# Design Document — Payment Gateway API

## Decision 1: Hexagonal Architecture (Ports & Adapters)

The system uses hexagonal architecture to separate business logic from infrastructure concerns. The core domain (validation, payment processing) has zero knowledge of HTTP frameworks, databases, or external services.

**Why this pattern:**

- **Testability.** Business logic is tested in isolation with fake adapters — no Docker, no network, sub-millisecond execution. Every unit test runs without any infrastructure.
- **Swappable adapters.** Storage can move from in-memory to PostgreSQL by writing a new adapter implementing the same `PaymentRepository` protocol — zero service changes. The same applies to the bank integration.
- **Clear boundaries.** Each layer has one job: domain validates, service orchestrates, adapter communicates, API translates HTTP. New engineers can navigate the codebase by folder name alone.
- **Protocol-based contracts.** Python's `Protocol` (structural typing) defines the ports. Any class with matching method signatures satisfies the contract — no inheritance required.

---

## Decision 2: Validation — Notification Pattern

Validation uses the **Notification Pattern**: collect all errors across all fields before raising, rather than failing on the first error.

**Why this pattern:**

- **Better developer experience.** If a payment request has 3 problems (bad card, expired date, invalid currency), the merchant fixes all 3 in one round trip instead of discovering them one at a time over 3 separate requests.
- **Domain-layer validation.** Validation lives in the domain, not in the API framework. This means the same validation rules apply regardless of how the service is invoked (HTTP, queue, CLI).
- **Procedural, not decorator-based.** Each field validator is a simple function that returns a list of errors. No magic, no framework coupling, easily testable.

---

## Decision 3: Structured Error Codes — Centralized Registry

All validation error codes and messages are defined in a single `ErrorCode` enum. Validators reference enum members, never raw strings.

**Response format:**

```json
{
    "status": "Rejected",
    "errors": [
        {"field": "card_number", "code": "CARD_NUMBER_NOT_NUMERIC", "message": "Card number must contain only numeric characters"},
        {"field": "currency", "code": "CURRENCY_NOT_SUPPORTED", "message": "Currency must be one of: GBP, USD, EUR"}
    ]
}
```

**Why this design:**

- **`field`** — clients can programmatically highlight the exact input that's wrong.
- **`code`** — machine-readable, enables programmatic handling (localization, conditional logic).
- **`message`** — human-readable, display-ready.
- **Centralized registry** — single source of truth. No duplication, no drift between the code returned and the message displayed.

---

## Decision 4: Layered API Responsibility

The API layer is split into focused files, each with one job:

| File | Responsibility |
|---|---|
| `routes.py` | Pure delegation — call service, return response. No error handling logic. |
| `error_handlers.py` | All exception → HTTP response mapping (centralized) |
| `mappers.py` | Domain → API response conversion |
| `schemas.py` | Pydantic request/response DTOs |

**Why:** Adding a new error type means editing one handler. Changing error format means modifying one file. Routes remain trivially readable at 2-3 lines each.

---

## Decision 5: Expiry Date Handling

- A card with expiry `03/2026` is valid **through the entire month** of March 2026, matching industry standard behavior.
- Our API accepts `expiry_month` (int) and `expiry_year` (int) as separate fields for type safety and cleaner validation. The bank expects `"MM/YYYY"` as a single string.
- The format conversion happens in the **bank adapter**, not the service — the bank's expected format is an infrastructure concern, not a business concern.

---

## Decision 6: CVV Lifecycle — Never Store, Never Log

CVV exists in memory only during the bank call. It is never persisted, never logged, and never returned.

**How:** The `Payment` domain model has **no CVV field** — it is structurally impossible to store. CVV is only present in the API request DTO and the bank request DTO. After the bank call completes, it exists only as a stack variable that gets garbage collected. Domain models override `__repr__` to prevent accidental logging of sensitive data.

**Why:** PCI-DSS prohibits storing CVV after authorization. The spec doesn't explicitly require this, but it is a fundamental compliance principle for any payment system.

---

## Decision 7: Card Masking

Full card numbers are never stored or returned. Only the last 4 digits are persisted as `str` (not `int`) to preserve leading zeros — card ending `0012` stays `"0012"`, not `12`.

---

## Decision 8: HTTP Status Codes

| Scenario | Status | Rationale |
|---|---|---|
| Authorized payment | 200 | Successful operation — bank authorized |
| Declined payment | 200 | Successful operation — "declined" is a valid business outcome, not an HTTP error |
| Rejected (validation) | 422 | Syntactically valid but semantically invalid |
| Payment not found | 404 | Standard REST convention |
| Bank unreachable | 502 | Invalid upstream response |
| Internal error | 500 | Unhandled exception |

---

## Decision 9: In-Memory Storage with Locking

Payments are stored in a Python `dict` protected by `asyncio.Lock`. The lock has near-zero overhead in a single-worker setup but ensures correctness under concurrent access if scaled.

Data is lost on restart — acceptable per spec: *"You do not need to integrate with a real storage engine or database."*

---

## Decision 10: Dependency Injection via `app.state`

The `PaymentService` is assembled during startup (lifespan context manager) and stored on `app.state`. Route handlers access it via `Depends(get_payment_service)`. Tests override this dependency to inject fakes — zero production code changes needed.

---

## Decision 11: No Retry or Circuit Breaker (By Design)

**Retry:** Intentionally omitted. Retrying failed bank calls risks double-charging the customer if the bank processed the payment but the response timed out. Retry must be paired with idempotency keys to be safe. Since the spec does not require idempotency, implementing retry alone would be a liability.

**Circuit breaker:** Documented as a production enhancement. Thanks to hexagonal architecture, it would require one new adapter wrapper and one line change in `app.py` — zero changes to the service, routes, or domain.

---

## Decision 12: Test Strategy

| Layer | Focus |
|---|---|
| **Validators (unit)** | Boundary edge cases, error codes and fields, all validation rules |
| **Payment service (unit)** | Authorized, Declined, Rejected flows; bank error handling; CVV not stored; payment not found |
| **API (integration)** | Full HTTP round-trips with fake adapters; structured error format; security checks (no CVV/card leakage) |
| **E2E** | Real bank simulator: odd card authorized, even card declined, card ending 0 → 502 |

Key test: `test_round_trip_data_integrity` — POST a payment, GET it back, assert responses are identical. Exercises validation, orchestration, storage, serialization, and card masking in one test.

---

## Assumptions

1. **No merchant authentication.** The gateway serves multiple merchants by nature, but we do not implement API key authentication or tenant isolation as the spec does not require it.
2. **No persistence guarantee.** In-memory storage; all payments lost on restart.
3. **No idempotency.** Retrying the same request creates a duplicate payment.
4. **Bank is the authority.** We don't second-guess the bank's decision.

---

## Production Enhancements

| Enhancement | Impact on Current Design |
|---|---|
| **Persistent storage** (PostgreSQL) | New adapter implementing `PaymentRepository` — zero service changes |
| **Merchant authentication** (API keys) | `Depends(get_current_merchant)` hook — zero route changes |
| **Idempotency keys** | Middleware + storage lookup before processing |
| **Circuit breaker** | Decorator on `BankClient` — zero service changes |
| **Retry with backoff** | Only after idempotency is implemented |
| **Structured JSON logging** | Logging configuration change |
| **Request tracing** | Correlation ID middleware |
| **API versioning** | Route prefix: `/v1/payments` |
