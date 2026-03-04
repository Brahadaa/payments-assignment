import os


class Config:
    """Application configuration loaded from environment variables."""

    BANK_SIMULATOR_URL: str = os.getenv("BANK_SIMULATOR_URL", "http://localhost:8080")
    BANK_TIMEOUT_SECONDS: float = float(os.getenv("BANK_TIMEOUT_SECONDS", "30"))
    SUPPORTED_CURRENCIES: tuple[str, ...] = ("GBP", "USD", "EUR")
