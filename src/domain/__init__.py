"""
Domain Layer Package.
Exports all business entities, security utilities, and domain exceptions.
"""
from .exceptions import DomainError, AuthenticationError, PermissionDeniedError
from .security import (
    hash_password,
    verify_password,
    validate_email_format,
    validate_password_strength,
)
from .user import User, VALID_ROLES
from .destination import Destination
from .itinerary_stop import ItineraryStop
from .package_departure import PackageDeparture, VALID_DEPARTURE_STATUSES, DEPARTURE_STATUS_LABELS
from .travel_package import TravelPackage
from .passenger import Passenger, VALID_TRAVEL_STATUSES, TRAVEL_STATUS_LABELS
from .trip_progress import TripProgress, VALID_STAGE_STATUSES, STAGE_STATUS_LABELS
from .departure_stage import DepartureStage, DepartureStageLog
from .reservation import Reservation, VALID_RESERVATION_STATUSES, RESERVATION_STATUS_LABELS

__all__ = [
    "DomainError",
    "AuthenticationError",
    "PermissionDeniedError",
    "hash_password",
    "verify_password",
    "validate_email_format",
    "validate_password_strength",
    "User",
    "VALID_ROLES",
    "Destination",
    "ItineraryStop",
    "PackageDeparture",
    "VALID_DEPARTURE_STATUSES",
    "DEPARTURE_STATUS_LABELS",
    "TravelPackage",
    "Passenger",
    "VALID_TRAVEL_STATUSES",
    "TRAVEL_STATUS_LABELS",
    "TripProgress",
    "VALID_STAGE_STATUSES",
    "STAGE_STATUS_LABELS",
    "DepartureStage",
    "DepartureStageLog",
    "Reservation",
    "VALID_RESERVATION_STATUSES",
    "RESERVATION_STATUS_LABELS",
]
