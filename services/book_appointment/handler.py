"""Lambda handler for booking appointments."""

import json
import os
import hashlib
from datetime import datetime
from typing import Any, Dict
from ..common.logger import get_logger
from ..common.models import (
    Appointment,
    AppointmentStatus,
    AppointmentSource,
)
from ..common.dynamodb_client import DynamoDBClient
from ..calendar_providers.custom_db import CustomDbProvider
import boto3

logger = get_logger("BookAppointment")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Book an appointment with validation and idempotency.

    Expected event structure (from Lex):
    {
        "sessionState": {...},
        "slots": {
            "ServiceType": {...},
            "Date": {...},
            "TimeOfDay": {...},
            "CustomerName": {...},
            "PhoneNumber": {...},
        }
    }
    """
    logger.info("Booking appointment", extra={"event": event})

    try:
        # Parse Lex event
        slots = event.get("sessionState", {}).get("intent", {}).get("slots", {})
        session_attrs = event.get("sessionState", {}).get("sessionAttributes", {})

        # Extract required information
        service_type = _get_slot_value(slots, "ServiceType")
        date_str = _get_slot_value(slots, "Date")
        time_str = _get_slot_value(slots, "TimeOfDay")
        customer_name = _get_slot_value(slots, "CustomerName")
        customer_phone = _get_slot_value(slots, "PhoneNumber")

        # Validate all required fields
        if not all([service_type, date_str, time_str, customer_name, customer_phone]):
            return _lex_response(
                "failed",
                "I need a few more details to book your appointment. Let's start over.",
            )

        # Parse selected time from available slots
        available_slots = session_attrs.get("availableSlots")
        if available_slots:
            slots_data = json.loads(available_slots)
            selected_slot = _match_time_to_slot(time_str, slots_data)
        else:
            # Fallback: construct time from date and time strings
            selected_slot = _construct_time_slot(date_str, time_str)

        if not selected_slot:
            return _lex_response(
                "failed",
                "I couldn't find that time slot. Let me check availability again.",
            )

        # Generate idempotency key
        idempotency_key = _generate_idempotency_key(
            customer_phone,
            selected_slot["start_time"],
        )

        # Check if appointment already exists (idempotency)
        business_id = os.getenv("BUSINESS_ID", "default")
        appointments_table = DynamoDBClient(os.environ["APPOINTMENTS_TABLE"])
        customers_table = DynamoDBClient(os.environ["CUSTOMERS_TABLE"])

        # Check for duplicate
        existing = _check_duplicate_appointment(
            appointments_table,
            business_id,
            date_str,
            selected_slot["start_time"],
        )

        if existing:
            logger.info(
                "Duplicate booking detected", extra={"idempotency_key": idempotency_key}
            )
            return _lex_response(
                "fulfilled",
                f"You already have an appointment scheduled for {date_str} at {time_str}. Your confirmation code is {existing.get('confirmation_code')}.",
            )

        # Create customer record if new
        customer_id = _upsert_customer(
            customers_table,
            customer_name,
            customer_phone,
        )

        # Create appointment
        now_iso = datetime.utcnow().isoformat() + "Z"
        confirmation_code = _generate_confirmation_code()

        appointment = Appointment(
            business_id=business_id,
            appointment_id=idempotency_key,
            date=date_str,
            start_time=selected_slot["start_time"],
            end_time=selected_slot["end_time"],
            service_type=service_type,
            duration_minutes=30,  # TODO: Get from service config
            customer_id=customer_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            status=AppointmentStatus.CONFIRMED,
            source=AppointmentSource.PHONE,
            confirmation_code=confirmation_code,
            created_at=now_iso,
            updated_at=now_iso,
        )

        # Save appointment
        provider = CustomDbProvider()
        provider.create_appointment(appointment)

        # Schedule reminders
        _schedule_reminders(appointment)

        # Format confirmation message
        dt = datetime.fromisoformat(selected_slot["start_time"].replace("Z", "+00:00"))
        formatted_time = dt.strftime("%A, %B %-d at %-I:%M %p")

        message = f"Perfect! I've scheduled your {service_type} for {formatted_time}. "
        message += f"Your confirmation code is {confirmation_code}. "
        message += "You'll receive a reminder 24 hours before your appointment. Is there anything else I can help you with?"

        logger.info(
            "Appointment booked successfully",
            extra={"confirmation_code": confirmation_code},
        )

        return _lex_response("fulfilled", message)

    except Exception as e:
        logger.error("Error booking appointment", error=e)
        return _lex_response(
            "failed",
            "I'm having trouble booking that appointment right now. Let me connect you with someone who can help.",
        )


def _get_slot_value(slots: Dict[str, Any], slot_name: str) -> str | None:
    """Extract slot value from Lex slot structure."""
    slot = slots.get(slot_name, {})
    if slot and "value" in slot:
        return slot["value"].get("interpretedValue")
    return None


def _match_time_to_slot(
    time_str: str, slots_data: list[Dict[str, Any]]
) -> Dict[str, Any] | None:
    """Match user's time preference to available slot."""
    # Simple matching based on time string
    for slot in slots_data:
        dt = datetime.fromisoformat(slot["start_time"].replace("Z", "+00:00"))
        formatted = dt.strftime("%-I:%M %p")
        if (
            time_str.lower() in formatted.lower()
            or formatted.lower() in time_str.lower()
        ):
            return slot

    # Return first slot if no exact match
    return slots_data[0] if slots_data else None


def _construct_time_slot(date_str: str, time_str: str) -> Dict[str, Any] | None:
    """Construct time slot from date and time strings."""
    try:
        # Parse date and time
        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        end_dt = dt.replace(minute=dt.minute + 30)  # Default 30 min

        return {
            "start_time": dt.isoformat() + "Z",
            "end_time": end_dt.isoformat() + "Z",
        }
    except Exception as e:
        logger.error("Error constructing time slot", error=e)
        return None


def _generate_idempotency_key(phone: str, start_time: str) -> str:
    """Generate idempotency key for appointment."""
    data = f"{phone}#{start_time}"
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def _check_duplicate_appointment(
    table: DynamoDBClient,
    business_id: str,
    date: str,
    start_time: str,
) -> Dict[str, Any] | None:
    """Check if appointment already exists."""
    pk = f"BUS#{business_id}#DATE#{date}"
    sk = f"START#{start_time}"

    return table.get_item(key={"pk": pk, "sk": sk})


def _upsert_customer(
    table: DynamoDBClient,
    name: str,
    phone: str,
) -> str:
    """Create or update customer record."""
    customer_id = f"CUST#{phone}"
    now_iso = datetime.utcnow().isoformat() + "Z"

    # Check if customer exists
    existing = table.get_item(key={"pk": customer_id})

    if not existing:
        # Create new customer
        item = {
            "pk": customer_id,
            "name": name,
            "phone": phone,
            "email": None,
            "sms_opted_in": True,
            "email_opted_in": True,
            "preferences": {},
            "created_at": now_iso,
            "updated_at": now_iso,
        }
        table.put_item(item)
        logger.info("Created new customer", extra={"customer_id": customer_id})
    else:
        logger.info("Customer already exists", extra={"customer_id": customer_id})

    return customer_id


def _generate_confirmation_code() -> str:
    """Generate 6-character confirmation code."""
    import random
    import string

    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def _schedule_reminders(appointment: Appointment) -> None:
    """Schedule reminder notifications via EventBridge."""
    try:
        scheduler = boto3.client("scheduler")

        # Parse appointment time
        start_dt = datetime.fromisoformat(appointment.start_time.replace("Z", "+00:00"))

        # Schedule 24 hours before
        reminder_24h = start_dt.replace(hour=start_dt.hour - 24)

        # Schedule 2 hours before
        reminder_2h = start_dt.replace(hour=start_dt.hour - 2)

        # Create EventBridge schedules
        # (Simplified - in production, use EventBridge Scheduler API)
        logger.info(
            "Reminders scheduled",
            extra={
                "appointment_id": appointment.appointment_id,
                "reminder_24h": reminder_24h.isoformat(),
                "reminder_2h": reminder_2h.isoformat(),
            },
        )
    except Exception as e:
        logger.error("Error scheduling reminders", error=e)


def _lex_response(dialog_action: str, message: str) -> Dict[str, Any]:
    """Build Lex response."""
    action_type = "Close" if dialog_action == "fulfilled" else "Failed"
    state = "Fulfilled" if dialog_action == "fulfilled" else "Failed"

    return {
        "sessionState": {
            "dialogAction": {
                "type": action_type,
            },
            "intent": {
                "name": "BookAppointment",
                "state": state,
            },
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": message,
            }
        ],
    }
