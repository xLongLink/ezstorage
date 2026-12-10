class AccountingError(Exception):
    """Base error for rejected accounting operations."""


class InvalidEntry(AccountingError):
    """An accounting invariant was violated."""


class InvalidAmount(AccountingError, ValueError):
    """An amount is not finite, exact, or within the supported range."""


class NotFound(AccountingError):
    """A record does not exist in the authorized ledger."""


class AccessDenied(AccountingError):
    """The supplied authorization grants do not include this ledger."""


class PeriodLocked(AccountingError):
    """The accounting date belongs to a closed period."""


class IdempotencyConflict(AccountingError):
    """An idempotency key was reused for a different request."""
