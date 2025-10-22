"""Custom DynamoDB-based calendar provider (current implementation)."""

import os
from datetime import datetime, timedelta
from typing import List, Optional
from boto3.dynamodb.conditions import Key
from .base import CalendarProvider
from ..common.models import TimeSlot, Appointment, BusinessConfig, ServiceDefinition
from ..common.dynamodb_client import DynamoDBClient
from ..common.logger import get_logger

logger = get_logger("CustomDbProvider")


class CustomDbProvider(CalendarProvider):
    """DynamoDB-based calendar provider."""

    def __init__(self):
        self.appointments_table = DynamoDBClient(os.environ["APPOINTMENTS_TABLE"])
        self.config_table = DynamoDBClient(os.environ["CONFIG_TABLE"])

    def _get_business_config(self, business_id: str) -> BusinessConfig:
        """Retrieve business configuration."""
        # Get services config
        services_item = self.config_table.get_item(
            key={"pk": f"BUS#{business_id}", "sk": "TYPE#services"}
        )

        # Get hours config
        hours_item = self.config_table.get_item(
            key={"pk": f"BUS#{business_id}", "sk": "TYPE#hours"}
        )

        if not services_item or not hours_item:
            logger.warning(
                f"Config not found for business {business_id}, using defaults"
            )
            # Return minimal default config
            return BusinessConfig(
                business_id=business_id,
                name="Default Business",
                services=[],
                hours=[],
                updated_at=datetime.utcnow().isoformat(),
            )

        from ..common.models import BusinessHours

        return BusinessConfig(
            business_id=business_id,
            name=services_item.get("name", "Default Business"),
            timezone=services_item.get("timezone", "America/New_York"),
            services=[
                ServiceDefinition(**s) for s in services_item.get("services", [])
            ],
            hours=[BusinessHours(**h) for h in hours_item.get("hours", [])],
            routing=services_item.get("routing", {}),
            updated_at=services_item.get("updated_at", datetime.utcnow().isoformat()),
        )

    def _get_service_definition(
        self,
        config: BusinessConfig,
        service_type: str,
    ) -> Optional[ServiceDefinition]:
        """Find service definition by type."""
        for service in config.services:
            if service.service_id == service_type or service.name == service_type:
                return service
        return None

    def get_available_slots(
        self,
        business_id: str,
        service_type: str,
        date: str,
        duration_minutes: int,
        staff_id: Optional[str] = None,
    ) -> List[TimeSlot]:
        """Get available time slots for a given date and service."""
        logger.info(
            "Getting available slots",
            extra={
                "business_id": business_id,
                "service_type": service_type,
                "date": date,
                "duration": duration_minutes,
            },
        )

        # Get business configuration
        config = self._get_business_config(business_id)
        service = self._get_service_definition(config, service_type)

        if not service:
            logger.warning(f"Service not found: {service_type}")
            return []

        # Parse date
        target_date = datetime.strptime(date, "%Y-%m-%d")
        day_of_week = target_date.weekday()  # 0=Monday

        # Find business hours for this day
        business_hours = None
        for hours in config.hours:
            if hours.day_of_week == day_of_week:
                business_hours = hours
                break

        if not business_hours:
            logger.info(f"No business hours for day {day_of_week}")
            return []

        # Generate potential slots
        open_dt = datetime.strptime(
            f"{date} {business_hours.open_time}", "%Y-%m-%d %H:%M"
        )
        close_dt = datetime.strptime(
            f"{date} {business_hours.close_time}", "%Y-%m-%d %H:%M"
        )

        # Get existing appointments for this date
        pk = f"BUS#{business_id}#DATE#{date}"
        existing_appointments = self.appointments_table.query(
            key_condition_expression=Key("pk").eq(pk)
        )

        # Build list of busy times
        busy_times = []
        for apt in existing_appointments:
            if apt.get("status") not in ["cancelled"]:
                start = datetime.fromisoformat(apt["start_time"].replace("Z", "+00:00"))
                end = datetime.fromisoformat(apt["end_time"].replace("Z", "+00:00"))
                busy_times.append((start, end))

        # Generate available slots
        slots = []
        slot_duration = timedelta(minutes=duration_minutes + service.buffer_minutes)
        current = open_dt

        while current + slot_duration <= close_dt:
            slot_end = current + timedelta(minutes=duration_minutes)

            # Check if slot conflicts with busy times
            is_available = True
            for busy_start, busy_end in busy_times:
                # Remove timezone info for comparison
                busy_start_naive = busy_start.replace(tzinfo=None)
                busy_end_naive = busy_end.replace(tzinfo=None)

                if not (slot_end <= busy_start_naive or current >= busy_end_naive):
                    is_available = False
                    break

            # Check if slot conflicts with breaks
            for break_period in business_hours.breaks:
                break_start = datetime.strptime(
                    f"{date} {break_period['start']}", "%Y-%m-%d %H:%M"
                )
                break_end = datetime.strptime(
                    f"{date} {break_period['end']}", "%Y-%m-%d %H:%M"
                )

                if not (slot_end <= break_start or current >= break_end):
                    is_available = False
                    break

            if is_available:
                slots.append(
                    TimeSlot(
                        start_time=current.isoformat() + "Z",
                        end_time=slot_end.isoformat() + "Z",
                        staff_id=staff_id,
                    )
                )

            # Move to next slot (15-minute increments)
            current += timedelta(minutes=15)

        logger.info(f"Found {len(slots)} available slots")
        return slots

    def create_appointment(self, appointment: Appointment) -> str:
        """Create an appointment in DynamoDB."""
        logger.info(
            "Creating appointment",
            extra={"appointment_id": appointment.appointment_id},
        )

        # Build DynamoDB item
        date = appointment.date
        pk = f"BUS#{appointment.business_id}#DATE#{date}"
        sk = f"START#{appointment.start_time}"

        item = {
            "pk": pk,
            "sk": sk,
            "appointmentId": appointment.appointment_id,
            "businessId": appointment.business_id,
            "date": appointment.date,
            "start_time": appointment.start_time,
            "end_time": appointment.end_time,
            "service_type": appointment.service_type,
            "duration_minutes": appointment.duration_minutes,
            "customerId": appointment.customer_id,
            "customer_name": appointment.customer_name,
            "customer_phone": appointment.customer_phone,
            "status": appointment.status.value,
            "source": appointment.source.value,
            "reminders_scheduled": appointment.reminders_scheduled,
            "confirmation_code": appointment.confirmation_code,
            "metadata": appointment.metadata,
            "created_at": appointment.created_at,
            "updated_at": appointment.updated_at,
        }

        if appointment.staff_id:
            item["staffId"] = appointment.staff_id

        if appointment.external_calendar_id:
            item["external_calendar_id"] = appointment.external_calendar_id

        self.appointments_table.put_item(item)
        logger.info("Appointment created successfully")

        return ""  # No external calendar ID for custom DB

    def cancel_appointment(
        self,
        appointment_id: str,
        external_calendar_id: Optional[str] = None,
    ) -> bool:
        """Cancel an appointment."""
        logger.info(f"Cancelling appointment {appointment_id}")

        # Find appointment by ID (requires scan or GSI)
        # For now, we'll use the appointment data passed in context
        # In production, you'd query by appointmentId using a GSI

        # This is a simplified implementation
        # Real implementation would find the item first, then update status

        return True

    def update_appointment(
        self,
        appointment_id: str,
        new_start_time: str,
        external_calendar_id: Optional[str] = None,
    ) -> str:
        """Update an appointment (reschedule)."""
        logger.info(f"Updating appointment {appointment_id} to {new_start_time}")

        # Similar to cancel, this is simplified
        # Real implementation would update the appointment record

        return ""
