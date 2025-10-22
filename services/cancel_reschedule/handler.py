"""Lambda handler for cancelling or rescheduling appointments."""

import os
from datetime import datetime
from typing import Any, Dict, List
from ..common.logger import get_logger
from ..common.dynamodb_client import DynamoDBClient

logger = get_logger("CancelReschedule")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Cancel or reschedule an appointment.

    Expected event structure (from Lex):
    {
        "sessionState": {...},
        "slots": {
            "PhoneNumber": {...},
            "ConfirmationCode": {...},
            "Action": {"cancel" or "reschedule"},
        }
    }
    """
    logger.info("Cancel/reschedule request", extra={"event": event})

    try:
        # Parse Lex event
        slots = event.get("sessionState", {}).get("intent", {}).get("slots", {})

        customer_phone = _get_slot_value(slots, "PhoneNumber")
        confirmation_code = _get_slot_value(slots, "ConfirmationCode")
        action = _get_slot_value(slots, "Action")

        if not customer_phone:
            return _lex_response(
                "elicit_slot",
                "PhoneNumber",
                "What phone number is the appointment under?",
            )

        # Find appointments for this customer
        business_id = os.getenv("BUSINESS_ID", "default")
        appointments_table = DynamoDBClient(os.environ["APPOINTMENTS_TABLE"])

        appointments = _find_customer_appointments(
            appointments_table,
            business_id,
            customer_phone,
            confirmation_code,
        )

        if not appointments:
            return _lex_response(
                "failed",
                "I couldn't find any appointments for that phone number. Can you verify the number or confirmation code?",
            )

        # If multiple appointments, ask which one
        if len(appointments) > 1 and not confirmation_code:
            return _lex_response(
                "elicit_slot",
                "ConfirmationCode",
                f"I found {len(appointments)} appointments. What's your confirmation code?",
            )

        appointment = appointments[0]

        # Determine action
        if not action:
            return _lex_response(
                "elicit_slot",
                "Action",
                "Would you like to cancel or reschedule this appointment?",
            )

        action_lower = action.lower()

        if action_lower == "cancel":
            # Cancel the appointment
            _cancel_appointment(appointments_table, appointment)

            dt = datetime.fromisoformat(
                appointment["start_time"].replace("Z", "+00:00")
            )
            formatted_time = dt.strftime("%A, %B %-d at %-I:%M %p")

            message = f"I've cancelled your appointment on {formatted_time}. "
            message += "Is there anything else I can help you with?"

            logger.info(
                "Appointment cancelled",
                extra={"appointment_id": appointment["appointmentId"]},
            )

            return _lex_response("fulfilled", message)

        elif action_lower == "reschedule":
            # Offer to check availability
            message = "I can help you reschedule. What date would work better for you?"

            # Store appointment info in session for rescheduling
            session_attrs = {
                "reschedulingAppointmentId": appointment["appointmentId"],
                "originalDate": appointment["date"],
            }

            return _lex_response(
                "delegate",
                None,
                message,
                session_attributes=session_attrs,
            )

        else:
            return _lex_response(
                "elicit_slot",
                "Action",
                "I didn't understand. Would you like to cancel or reschedule?",
            )

    except Exception as e:
        logger.error("Error processing cancel/reschedule", error=e)
        return _lex_response(
            "failed",
            "I'm having trouble processing that request. Let me connect you with someone who can help.",
        )


def _get_slot_value(slots: Dict[str, Any], slot_name: str) -> str | None:
    """Extract slot value from Lex slot structure."""
    slot = slots.get(slot_name, {})
    if slot and "value" in slot:
        return slot["value"].get("interpretedValue")
    return None


def _find_customer_appointments(
    table: DynamoDBClient,
    business_id: str,
    customer_phone: str,
    confirmation_code: str | None = None,
) -> List[Dict[str, Any]]:
    """Find appointments for a customer."""
    # In production, use a GSI on customer_phone
    # For now, simplified scan (not ideal for production)

    # Get all future appointments
    today = datetime.now().strftime("%Y-%m-%d")

    appointments = []

    # This is simplified - in production, use CustomerIndex GSI
    # For demo purposes, we'll scan for appointments
    try:
        # Scan approach (use GSI in production)
        from boto3.dynamodb.conditions import Attr

        all_items = table.scan(
            filter_expression=Attr("customer_phone").eq(customer_phone)
            & Attr("date").gte(today)
            & Attr("status").eq("confirmed")
        )

        if confirmation_code:
            all_items = [
                item
                for item in all_items
                if item.get("confirmation_code") == confirmation_code
            ]

        appointments = all_items
    except Exception as e:
        logger.error("Error finding appointments", error=e)

    return appointments


def _cancel_appointment(table: DynamoDBClient, appointment: Dict[str, Any]) -> None:
    """Cancel an appointment by updating its status."""
    pk = appointment["pk"]
    sk = appointment["sk"]

    table.update_item(
        key={"pk": pk, "sk": sk},
        update_expression="SET #status = :status, updated_at = :updated_at",
        expression_attribute_names={"#status": "status"},
        expression_attribute_values={
            ":status": "cancelled",
            ":updated_at": datetime.utcnow().isoformat() + "Z",
        },
    )


def _lex_response(
    dialog_action: str,
    slot_to_elicit: str | None,
    message: str,
    session_attributes: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Build Lex response."""
    if dialog_action == "fulfilled":
        action_type = "Close"
        state = "Fulfilled"
    elif dialog_action == "failed":
        action_type = "Close"
        state = "Failed"
    elif dialog_action == "delegate":
        action_type = "Delegate"
        state = "InProgress"
    else:
        action_type = "ElicitSlot"
        state = "InProgress"

    response: Dict[str, Any] = {
        "sessionState": {
            "dialogAction": {
                "type": action_type,
            },
            "intent": {
                "name": "CancelOrRescheduleAppointment",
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

    if slot_to_elicit:
        response["sessionState"]["dialogAction"]["slotToElicit"] = slot_to_elicit

    if session_attributes:
        response["sessionState"]["sessionAttributes"] = session_attributes

    return response
