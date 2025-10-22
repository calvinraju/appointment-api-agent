"""Base abstract class for calendar providers."""

from abc import ABC, abstractmethod
from typing import List, Optional
from ..common.models import TimeSlot, Appointment


class CalendarProvider(ABC):
    """Abstract base class for calendar providers."""

    @abstractmethod
    def get_available_slots(
        self,
        business_id: str,
        service_type: str,
        date: str,
        duration_minutes: int,
        staff_id: Optional[str] = None,
    ) -> List[TimeSlot]:
        """Get available time slots for a given date and service."""
        pass

    @abstractmethod
    def create_appointment(self, appointment: Appointment) -> str:
        """Create an appointment and return external calendar ID if applicable."""
        pass

    @abstractmethod
    def cancel_appointment(
        self,
        appointment_id: str,
        external_calendar_id: Optional[str] = None,
    ) -> bool:
        """Cancel an appointment."""
        pass

    @abstractmethod
    def update_appointment(
        self,
        appointment_id: str,
        new_start_time: str,
        external_calendar_id: Optional[str] = None,
    ) -> str:
        """Update an appointment (reschedule)."""
        pass
