class AccountingError(ValueError):
    """Reject invalid accounting input or state."""


class AccessError(AccountingError):
    """Reject an operation outside the host-provided ledger grants."""


class IdempotencyError(AccountingError):
    """An idempotency key was reused for a different request."""
