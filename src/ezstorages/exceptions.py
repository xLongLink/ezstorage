class AccountingError(ValueError):
    """Reject invalid accounting input or state."""


class IdempotencyError(AccountingError):
    """An idempotency key was reused for a different request."""
