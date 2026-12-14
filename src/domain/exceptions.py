"""
Domain Exceptions for Viajes Aventura.
Domain Layer.
"""


class DomainError(ValueError):
    """Base exception for business rule and domain validation errors."""
    pass


class AuthenticationError(DomainError):
    """Raised when user credentials are invalid or session is missing."""
    pass


class PermissionDeniedError(PermissionError):
    """Raised when an authenticated user lacks permissions for a requested action."""
    pass
