"""Lambda handler for checking appointment availability."""

import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict
from ..common.logger import get_logger
from ..common.models import TimeSlot
from ..calendar_providers.custom_db import CustomDbProvider

logger = get_logger("CheckAvailability")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Check availability for appointments.

    Expected event structure (from Lex):
    {
        "sessionState": {...},
        "invocationSource": "DialogCodeHook" | "FulfillmentCodeHook",
        "slots": {
            "ServiceType": {"value": {"interpretedValue": "..."}},
            "Date": {"value": {"interpretedValue": "..."}},
            "TimeOfDay": {"value": {"interpretedValue": "..."}},
            ...
        }
    }
    """
    logger.info("Checking availability", extra={"event": event})

    try:
        # Parse Lex event
        slots = event.get("sessionState", {}).get("intent", {}).get("slots", {})

        # Extract slot values
        service_type = _get_slot_value(slots, "ServiceType")
        date_str = _get_slot_value(slots, "Date")
        time_of_day = _get_slot_value(slots, "TimeOfDay")

        if not service_type:
            return _lex_response(
                "elicit_slot",
                "ServiceType",
                "What type of service would you like to schedule?",
            )

        # If no date provided, suggest next 3 days
        if not date_str:
            today = datetime.now()
            tomorrow = today + timedelta(days=1)
            return _lex_response(
                "elicit_slot",
                "Date",
                f"What date works for you? I have availability tomorrow, {tomorrow.strftime('%A')}, or later this week.",
            )

        # Normalize date
        if date_str:
            try:
                target_date = datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                # Try parsing other formats
                target_date = datetime.now() + timedelta(days=1)
            date_str = target_date.strftime("%Y-%m-%d")

        # Get business config to determine service duration
        business_id = os.getenv("BUSINESS_ID", "default")

        # Initialize calendar provider
        provider = CustomDbProvider()

        # Default duration (will be overridden by service config)
        duration = 30

        # Get available slots
        slots_list = provider.get_available_slots(
            business_id=business_id,
            service_type=service_type,
            date=date_str,
            duration_minutes=duration,
        )

        if not slots_list:
            return _lex_response(
                "confirm_intent",
                None,
                f"I'm sorry, we don't have availability on {date_str}. Would you like to try a different date?",
            )

        # Filter by time of day if specified
        if time_of_day:
            slots_list = _filter_by_time_of_day(slots_list, time_of_day)

        if not slots_list:
            return _lex_response(
                "elicit_slot",
                "TimeOfDay",
                f"We don't have availability in the {time_of_day} on {date_str}. Would morning or afternoon work better?",
            )

        # Format response with available times
        available_times = _format_available_times(slots_list[:5])  # Show top 5

        message = f"I have availability for {service_type} on {date_str}. "
        message += f"Would any of these times work for you? {available_times}"

        # Store slots in session for booking
        session_attributes = {
            "availableSlots": json.dumps([s.model_dump() for s in slots_list[:5]]),
            "selectedService": service_type,
            "selectedDate": date_str,
        }

        return _lex_response(
            "elicit_slot",
            "TimeOfDay",
            message,
            session_attributes=session_attributes,
        )

    except Exception as e:
        logger.error("Error checking availability", error=e)
        return _lex_response(
            "failed",
            None,
            "I'm having trouble checking availability right now. Let me connect you with someone who can help.",
        )


def _get_slot_value(slots: Dict[str, Any], slot_name: str) -> str | None:
    """Extract slot value from Lex slot structure."""
    slot = slots.get(slot_name, {})
    if slot and "value" in slot:
        return slot["value"].get("interpretedValue")
    return None


def _filter_by_time_of_day(slots: list[TimeSlot], time_of_day: str) -> list[TimeSlot]:
    """Filter slots by time of day preference."""
    time_of_day_lower = time_of_day.lower()

    filtered = []
    for slot in slots:
        dt = datetime.fromisoformat(slot.start_time.replace("Z", "+00:00"))
        hour = dt.hour

        if time_of_day_lower == "morning" and 6 <= hour < 12:
            filtered.append(slot)
        elif time_of_day_lower == "afternoon" and 12 <= hour < 17:
            filtered.append(slot)
        elif time_of_day_lower == "evening" and 17 <= hour < 21:
            filtered.append(slot)
        elif time_of_day_lower not in ["morning", "afternoon", "evening"]:
            # If specific time mentioned (not a period), try to match
            # For now, include all slots if it's not a standard period
            filtered.append(slot)

    return filtered


def _format_available_times(slots: list[TimeSlot]) -> str:
    """Format available time slots for speech."""
    times = []
    for slot in slots:
        dt = datetime.fromisoformat(slot.start_time.replace("Z", "+00:00"))
        time_str = dt.strftime("%-I:%M %p")
        times.append(time_str)

    if len(times) == 1:
        return times[0]
    elif len(times) == 2:
        return f"{times[0]} or {times[1]}"
    else:
        return ", ".join(times[:-1]) + f", or {times[-1]}"


def _lex_response(
    dialog_action: str,
    slot_to_elicit: str | None,
    message: str,
    session_attributes: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Build Lex response."""
    response: Dict[str, Any] = {
        "sessionState": {
            "dialogAction": {
                "type": dialog_action.title().replace("_", ""),
            },
            "intent": {
                "name": "BookAppointment",
                "state": "InProgress",
            },
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": message,
            }
        ],
    }

    if slot_to_elicit:
        response["sessionState"]["dialogAction"]["slotToElicit"] = slot_to_elicit

    if session_attributes:
        response["sessionState"]["sessionAttributes"] = session_attributes

    return response
