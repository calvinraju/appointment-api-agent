"""Google Calendar provider (stub for future implementation)."""

from typing import List, Optional
from .base import CalendarProvider
from ..common.models import TimeSlot, Appointment
from ..common.logger import get_logger

logger = get_logger("GoogleCalendarProvider")


class GoogleCalendarProvider(CalendarProvider):
    """Google Calendar integration (stub)."""

    def __init__(self, credentials: dict):
        """
        Initialize with Google Calendar credentials.

        Args:
            credentials: Dict with client_id, client_secret, refresh_token
        """
        self.credentials = credentials
        logger.info("GoogleCalendarProvider initialized (stub)")

    def get_available_slots(
        self,
        business_id: str,
        service_type: str,
        date: str,
        duration_minutes: int,
        staff_id: Optional[str] = None,
    ) -> List[TimeSlot]:
        """Get available time slots from Google Calendar (stub)."""
        raise NotImplementedError(
            "Google Calendar provider not yet implemented. "
            "This is a placeholder for future integration."
        )

    def create_appointment(self, appointment: Appointment) -> str:
        """Create appointment in Google Calendar (stub)."""
        raise NotImplementedError(
            "Google Calendar provider not yet implemented. "
            "This is a placeholder for future integration."
        )

    def cancel_appointment(
        self,
        appointment_id: str,
        external_calendar_id: Optional[str] = None,
    ) -> bool:
        """Cancel appointment in Google Calendar (stub)."""
        raise NotImplementedError(
            "Google Calendar provider not yet implemented. "
            "This is a placeholder for future integration."
        )

    def update_appointment(
        self,
        appointment_id: str,
        new_start_time: str,
        external_calendar_id: Optional[str] = None,
    ) -> str:
        """Update appointment in Google Calendar (stub)."""
        raise NotImplementedError(
            "Google Calendar provider not yet implemented. "
            "This is a placeholder for future integration."
        )
