"""Pydantic models for data validation and type safety."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class AppointmentStatus(str, Enum):
    """Appointment status enumeration."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class AppointmentSource(str, Enum):
    """Appointment source enumeration."""

    PHONE = "phone"
    WEB = "web"
    MOBILE = "mobile"
    WALK_IN = "walk_in"


class CustomerContactMethod(BaseModel):
    """Customer contact method."""

    phone: Optional[str] = None
    email: Optional[str] = None
    sms_opted_in: bool = True
    email_opted_in: bool = True


class Customer(BaseModel):
    """Customer data model."""

    customer_id: str
    name: str
    contact: CustomerContactMethod
    preferences: Dict[str, Any] = Field(default_factory=dict)
    created_at: str
    updated_at: str


class Appointment(BaseModel):
    """Appointment data model."""

    business_id: str
    appointment_id: str
    date: str  # YYYY-MM-DD
    start_time: str  # ISO 8601
    end_time: str  # ISO 8601
    service_type: str
    duration_minutes: int
    staff_id: Optional[str] = None
    customer_id: str
    customer_name: str
    customer_phone: str
    status: AppointmentStatus
    source: AppointmentSource
    external_calendar_id: Optional[str] = None  # For Google/MS sync
    reminders_scheduled: bool = False
    confirmation_code: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str
    updated_at: str

    @field_validator("date")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        """Ensure date is in YYYY-MM-DD format."""
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")


class ServiceDefinition(BaseModel):
    """Service definition model."""

    service_id: str
    name: str
    duration_minutes: int
    buffer_minutes: int = 0
    description: Optional[str] = None
    active: bool = True
    staff_ids: List[str] = Field(default_factory=list)
    price: Optional[float] = None


class BusinessHours(BaseModel):
    """Business hours configuration."""

    day_of_week: int  # 0=Monday, 6=Sunday
    open_time: str  # HH:MM
    close_time: str  # HH:MM
    breaks: List[Dict[str, str]] = Field(
        default_factory=list
    )  # [{"start": "12:00", "end": "13:00"}]


class BusinessConfig(BaseModel):
    """Business configuration model."""

    business_id: str
    name: str
    timezone: str = "America/New_York"
    services: List[ServiceDefinition]
    hours: List[BusinessHours]
    routing: Dict[str, Any] = Field(default_factory=dict)
    updated_at: str


class TimeSlot(BaseModel):
    """Available time slot."""

    start_time: str  # ISO 8601
    end_time: str  # ISO 8601
    staff_id: Optional[str] = None


class AvailabilityRequest(BaseModel):
    """Request model for checking availability."""

    business_id: str = "default"
    service_type: str
    date: Optional[str] = None  # YYYY-MM-DD
    time_of_day: Optional[str] = None  # morning, afternoon, evening, or specific time
    staff_preference: Optional[str] = None


class BookingRequest(BaseModel):
    """Request model for booking an appointment."""

    business_id: str = "default"
    service_type: str
    start_time: str  # ISO 8601
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = None
    staff_preference: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CancellationRequest(BaseModel):
    """Request model for cancelling/rescheduling an appointment."""

    customer_phone: str
    confirmation_code: Optional[str] = None
    appointment_date: Optional[str] = None  # YYYY-MM-DD
    action: str  # "cancel" or "reschedule"


class FAQRequest(BaseModel):
    """Request model for FAQ queries."""

    question: str
    business_id: str = "default"
    max_chunks: int = 3


class CallLogEntry(BaseModel):
    """Call log entry model."""

    contact_id: str
    customer_phone: Optional[str] = None
    transcript_s3_uri: Optional[str] = None
    intent_sequence: List[str]
    outcome: str  # success, handoff, error, abandoned
    handoff: bool = False
    latency_ms: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str
    ttl: int  # Unix timestamp for DynamoDB TTL (30 days default)
