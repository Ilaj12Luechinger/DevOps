class NotFoundError(LookupError):
    """Raised when a referenced user, category or purchase does not exist."""


class ConflictError(Exception):
    """Raised when there is a Conflict in the Naming Process"""


class ValidationError(ValueError):
    """Raised when client input does not satisfy the Task invariants."""
