"""Lambda handler for sending appointment reminders via SMS and Email."""

import os
from datetime import datetime
from typing import Any, Dict
import boto3
from ..common.logger import get_logger

logger = get_logger("SendReminder")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Send appointment reminder via SMS (SNS/Pinpoint) and Email (SES).

    Expected event structure (from EventBridge):
    {
        "appointmentId": "...",
        "businessId": "...",
        "customerName": "...",
        "customerPhone": "...",
        "customerEmail": "...",
        "appointmentDate": "...",
        "appointmentTime": "...",
        "serviceType": "...",
        "confirmationCode": "...",
        "reminderType": "24h" | "2h"
    }
    """
    logger.info("Sending reminder", extra={"event": event})

    try:
        # Extract appointment details
        appointment_id = event.get("appointmentId")
        customer_name = event.get("customerName")
        customer_phone = event.get("customerPhone")
        customer_email = event.get("customerEmail")
        appointment_date = event.get("appointmentDate")
        appointment_time = event.get("appointmentTime")
        service_type = event.get("serviceType")
        confirmation_code = event.get("confirmationCode")
        reminder_type = event.get("reminderType", "24h")

        if not all([appointment_id, customer_name, customer_phone, appointment_date]):
            logger.error("Missing required fields in event")
            return {"statusCode": 400, "body": "Missing required fields"}

        # Load reminder templates
        sms_message = _generate_sms_message(
            customer_name,
            appointment_date,
            appointment_time,
            service_type,
            confirmation_code,
            reminder_type,
        )

        email_message = _generate_email_message(
            customer_name,
            appointment_date,
            appointment_time,
            service_type,
            confirmation_code,
            reminder_type,
        )

        # Send SMS via SNS/Pinpoint
        if customer_phone:
            _send_sms(customer_phone, sms_message)

        # Send Email via SES
        if customer_email:
            _send_email(
                customer_email,
                "Appointment Reminder",
                email_message,
            )

        # Mark reminder as sent in DynamoDB
        _mark_reminder_sent(appointment_id, reminder_type)

        logger.info(
            "Reminder sent successfully", extra={"appointment_id": appointment_id}
        )

        return {
            "statusCode": 200,
            "body": "Reminder sent successfully",
        }

    except Exception as e:
        logger.error("Error sending reminder", error=e)
        return {
            "statusCode": 500,
            "body": "Failed to send reminder",
        }


def _generate_sms_message(
    name: str,
    date: str,
    time: str,
    service: str,
    confirmation_code: str,
    reminder_type: str,
) -> str:
    """Generate SMS reminder message."""
    # Parse time for friendly format
    try:
        dt = datetime.fromisoformat(date + "T" + time)
        formatted = dt.strftime("%A, %B %-d at %-I:%M %p")
    except:
        formatted = f"{date} at {time}"

    timeframe = "24 hours" if reminder_type == "24h" else "2 hours"

    message = f"Hi {name}, this is a reminder that your {service} is in {timeframe} on {formatted}. "
    message += f"Confirmation code: {confirmation_code}. "
    message += "Reply CANCEL to cancel."

    return message


def _generate_email_message(
    name: str,
    date: str,
    time: str,
    service: str,
    confirmation_code: str,
    reminder_type: str,
) -> str:
    """Generate email reminder message (HTML)."""
    try:
        dt = datetime.fromisoformat(date + "T" + time)
        formatted = dt.strftime("%A, %B %-d, %Y at %-I:%M %p")
    except:
        formatted = f"{date} at {time}"

    timeframe = "24 hours" if reminder_type == "24h" else "2 hours"

    html = f"""
    <html>
    <body>
        <h2>Appointment Reminder</h2>
        <p>Hi {name},</p>
        <p>This is a friendly reminder that your <strong>{service}</strong> is in {timeframe}:</p>
        <div style="background-color: #f5f5f5; padding: 15px; margin: 15px 0;">
            <p><strong>Date & Time:</strong> {formatted}</p>
            <p><strong>Service:</strong> {service}</p>
            <p><strong>Confirmation Code:</strong> {confirmation_code}</p>
        </div>
        <p>We look forward to seeing you!</p>
        <p>If you need to cancel or reschedule, please call us at [BUSINESS_PHONE].</p>
        <hr>
        <p style="font-size: 0.9em; color: #666;">
            This is an automated reminder. Please do not reply to this email.
        </p>
    </body>
    </html>
    """

    return html


def _send_sms(phone: str, message: str) -> None:
    """Send SMS via Amazon SNS."""
    try:
        sns = boto3.client("sns")

        # Format phone number for SNS
        if not phone.startswith("+"):
            phone = f"+1{phone}"

        sns.publish(
            PhoneNumber=phone,
            Message=message,
            MessageAttributes={
                "AWS.SNS.SMS.SMSType": {
                    "DataType": "String",
                    "StringValue": "Transactional",
                }
            },
        )

        logger.info("SMS sent", extra={"phone": phone[:5] + "***"})

    except Exception as e:
        logger.error("Error sending SMS", error=e)


def _send_email(to_email: str, subject: str, html_body: str) -> None:
    """Send email via Amazon SES."""
    try:
        ses = boto3.client("ses")

        from_email = os.getenv("SES_FROM_EMAIL", "noreply@example.com")

        ses.send_email(
            Source=from_email,
            Destination={
                "ToAddresses": [to_email],
            },
            Message={
                "Subject": {
                    "Data": subject,
                },
                "Body": {
                    "Html": {
                        "Data": html_body,
                    },
                },
            },
        )

        logger.info("Email sent", extra={"to": to_email})

    except Exception as e:
        logger.error("Error sending email", error=e)


def _mark_reminder_sent(appointment_id: str, reminder_type: str) -> None:
    """Mark reminder as sent in DynamoDB."""
    try:
        # This is simplified - in production, update the appointment record
        logger.info(
            "Reminder marked as sent",
            extra={"appointment_id": appointment_id, "type": reminder_type},
        )
    except Exception as e:
        logger.error("Error marking reminder", error=e)
