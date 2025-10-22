"""End-to-end workflow integration tests."""

import os
from unittest.mock import patch
from services.check_availability.handler import lambda_handler as check_availability
from services.book_appointment.handler import lambda_handler as book_appointment
from services.cancel_reschedule.handler import lambda_handler as cancel_reschedule
from services.faq_rag.handler import lambda_handler as faq_rag
from services.send_reminder.handler import lambda_handler as send_reminder


class TestAppointmentWorkflows:
    """End-to-end workflow tests for appointment booking."""

    def test_complete_booking_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
    ):
        """Test complete appointment booking workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock calendar provider for both functions
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_check_provider, patch(
            "services.book_appointment.handler.CustomDBCalendarProvider"
        ) as mock_book_provider:

            # Setup mock for check availability
            mock_check_calendar = mock_check_provider.return_value
            mock_check_calendar.get_available_slots.return_value = [
                {
                    "start_time": "2024-12-20T10:00:00Z",
                    "end_time": "2024-12-20T10:30:00Z",
                    "staff_id": None,
                }
            ]

            # Setup mock for book appointment
            mock_book_calendar = mock_book_provider.return_value
            mock_book_calendar.book_appointment.return_value = {
                "appointment_id": "workflow-appointment-123",
                "confirmation_code": "WORK123",
            }

            # Step 1: Check availability
            check_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CheckAvailability",
                    "slots": {
                        "ServiceType": {"value": {"interpretedValue": "consultation"}},
                        "Date": {"value": {"interpretedValue": "2024-12-20"}},
                        "TimeOfDay": {"value": {"interpretedValue": "morning"}},
                    },
                },
            }

            check_response = check_availability(check_event, mock_lambda_context)

            # Verify availability check succeeded
            assert check_response["dialogAction"]["type"] == "ElicitSlot"
            assert "availableSlots" in check_response["sessionAttributes"]

            # Step 2: Book appointment using session data from step 1
            book_event = {
                "sessionAttributes": check_response["sessionAttributes"],
                "currentIntent": {
                    "name": "BookAppointment",
                    "slots": {
                        "CustomerName": {"value": {"interpretedValue": "Jane Smith"}},
                        "CustomerPhone": {
                            "value": {"interpretedValue": "+1-555-987-6543"}
                        },
                        "CustomerEmail": {
                            "value": {"interpretedValue": "jane.smith@example.com"}
                        },
                        "SelectedTime": {"value": {"interpretedValue": "10:00 AM"}},
                    },
                },
            }

            book_response = book_appointment(book_event, mock_lambda_context)

            # Verify booking succeeded
            assert book_response["dialogAction"]["type"] == "Close"
            assert book_response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert "WORK123" in book_response["dialogAction"]["message"]["content"]

            # Verify both calendar providers were called
            mock_check_calendar.get_available_slots.assert_called_once()
            mock_book_calendar.book_appointment.assert_called_once()

    def test_faq_to_booking_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        seeded_faq_content,
        test_tables,
    ):
        """Test FAQ inquiry leading to booking workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock Bedrock for FAQ
        with patch("services.faq_rag.handler.boto3.client") as mock_boto_client, patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_check_provider:

            # Setup FAQ mock
            mock_bedrock = mock_boto_client.return_value
            mock_bedrock.invoke_model.return_value = {
                "body": {
                    "read": lambda: '{"content": [{"text": "We offer consultations and follow-up appointments."}]}'
                }
            }

            # Setup availability mock
            mock_check_calendar = mock_check_provider.return_value
            mock_check_calendar.get_available_slots.return_value = [
                {
                    "start_time": "2024-12-20T14:00:00Z",
                    "end_time": "2024-12-20T14:30:00Z",
                    "staff_id": None,
                }
            ]

            # Step 1: Ask about services
            faq_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "FAQ",
                    "slots": {
                        "Question": {
                            "value": {"interpretedValue": "What services do you offer?"}
                        }
                    },
                },
            }

            faq_response = faq_rag(faq_event, mock_lambda_context)

            # Verify FAQ response
            assert faq_response["dialogAction"]["type"] == "Close"
            assert faq_response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert (
                "services" in faq_response["dialogAction"]["message"]["content"].lower()
            )

            # Step 2: Check availability for consultation
            check_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CheckAvailability",
                    "slots": {
                        "ServiceType": {"value": {"interpretedValue": "consultation"}},
                        "Date": {"value": {"interpretedValue": "2024-12-20"}},
                        "TimeOfDay": {"value": {"interpretedValue": "afternoon"}},
                    },
                },
            }

            check_response = check_availability(check_event, mock_lambda_context)

            # Verify availability check
            assert check_response["dialogAction"]["type"] == "ElicitSlot"
            assert (
                "availability"
                in check_response["dialogAction"]["message"]["content"].lower()
            )

    def test_cancellation_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test appointment cancellation workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock calendar provider
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.cancel_appointment.return_value = True

            # Test cancellation
            cancel_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CancelReschedule",
                    "slots": {
                        "Action": {"value": {"interpretedValue": "cancel"}},
                        "ConfirmationCode": {
                            "value": {
                                "interpretedValue": test_appointment[
                                    "confirmation_code"
                                ]
                            }
                        },
                    },
                },
            }

            cancel_response = cancel_reschedule(cancel_event, mock_lambda_context)

            # Verify cancellation succeeded
            assert cancel_response["dialogAction"]["type"] == "Close"
            assert cancel_response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert (
                "cancelled"
                in cancel_response["dialogAction"]["message"]["content"].lower()
            )

            # Verify calendar provider was called
            mock_calendar.cancel_appointment.assert_called_once()

    def test_rescheduling_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test appointment rescheduling workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock calendar provider
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.reschedule_appointment.return_value = {
                "appointment_id": "rescheduled-workflow-123",
                "confirmation_code": "RESCHED123",
            }

            # Test rescheduling
            reschedule_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CancelReschedule",
                    "slots": {
                        "Action": {"value": {"interpretedValue": "reschedule"}},
                        "ConfirmationCode": {
                            "value": {
                                "interpretedValue": test_appointment[
                                    "confirmation_code"
                                ]
                            }
                        },
                        "NewDate": {"value": {"interpretedValue": "2024-12-21"}},
                        "NewTime": {"value": {"interpretedValue": "3:00 PM"}},
                    },
                },
            }

            reschedule_response = cancel_reschedule(
                reschedule_event, mock_lambda_context
            )

            # Verify rescheduling succeeded
            assert reschedule_response["dialogAction"]["type"] == "Close"
            assert (
                reschedule_response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            )
            assert (
                "rescheduled"
                in reschedule_response["dialogAction"]["message"]["content"].lower()
            )
            assert (
                "RESCHED123"
                in reschedule_response["dialogAction"]["message"]["content"]
            )

            # Verify calendar provider was called
            mock_calendar.reschedule_appointment.assert_called_once()

    def test_reminder_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test reminder sending workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SNS and SES
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_sns = mock_boto_client.return_value
            mock_ses = mock_boto_client.return_value

            mock_sns.publish.return_value = {"MessageId": "workflow-sms-id"}
            mock_ses.send_email.return_value = {"MessageId": "workflow-email-id"}

            # Test reminder sending
            reminder_event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["sms", "email"],
            }

            reminder_response = send_reminder(reminder_event, mock_lambda_context)

            # Verify reminder sending succeeded
            assert reminder_response["statusCode"] == 200
            assert reminder_response["body"]["success"] is True
            assert "sms" in reminder_response["body"]["sent_channels"]
            assert "email" in reminder_response["body"]["sent_channels"]

            # Verify SNS and SES were called
            mock_sns.publish.assert_called_once()
            mock_ses.send_email.assert_called_once()

    def test_error_handling_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
    ):
        """Test error handling across the workflow."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock calendar provider to fail
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.get_available_slots.side_effect = Exception(
                "Calendar service down"
            )

            # Test availability check with service failure
            check_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CheckAvailability",
                    "slots": {
                        "ServiceType": {"value": {"interpretedValue": "consultation"}},
                        "Date": {"value": {"interpretedValue": "2024-12-20"}},
                        "TimeOfDay": {"value": {"interpretedValue": "morning"}},
                    },
                },
            }

            check_response = check_availability(check_event, mock_lambda_context)

            # Verify error handling
            assert check_response["dialogAction"]["type"] == "Close"
            assert check_response["dialogAction"]["fulfillmentState"] == "Failed"
            assert (
                "error" in check_response["dialogAction"]["message"]["content"].lower()
            )

    def test_multi_customer_workflow(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
    ):
        """Test workflow with multiple customers."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Create multiple test customers
        customers_table = test_tables["customers"]
        customer1 = {
            "customer_id": "customer-1",
            "first_name": "Alice",
            "last_name": "Johnson",
            "phone": "+1-555-111-1111",
            "email": "alice@example.com",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        customer2 = {
            "customer_id": "customer-2",
            "first_name": "Bob",
            "last_name": "Smith",
            "phone": "+1-555-222-2222",
            "email": "bob@example.com",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }

        customers_table.put_item(Item=customer1)
        customers_table.put_item(Item=customer2)

        # Mock calendar provider
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_check_provider, patch(
            "services.book_appointment.handler.CustomDBCalendarProvider"
        ) as mock_book_provider:

            mock_check_calendar = mock_check_provider.return_value
            mock_check_calendar.get_available_slots.return_value = [
                {
                    "start_time": "2024-12-20T10:00:00Z",
                    "end_time": "2024-12-20T10:30:00Z",
                    "staff_id": None,
                }
            ]

            mock_book_calendar = mock_book_provider.return_value
            mock_book_calendar.book_appointment.return_value = {
                "appointment_id": "multi-customer-appointment",
                "confirmation_code": "MULTI123",
            }

            # Book appointment for customer 1
            check_event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CheckAvailability",
                    "slots": {
                        "ServiceType": {"value": {"interpretedValue": "consultation"}},
                        "Date": {"value": {"interpretedValue": "2024-12-20"}},
                        "TimeOfDay": {"value": {"interpretedValue": "morning"}},
                    },
                },
            }

            check_response = check_availability(check_event, mock_lambda_context)

            book_event = {
                "sessionAttributes": check_response["sessionAttributes"],
                "currentIntent": {
                    "name": "BookAppointment",
                    "slots": {
                        "CustomerName": {
                            "value": {"interpretedValue": "Alice Johnson"}
                        },
                        "CustomerPhone": {
                            "value": {"interpretedValue": customer1["phone"]}
                        },
                        "CustomerEmail": {
                            "value": {"interpretedValue": customer1["email"]}
                        },
                        "SelectedTime": {"value": {"interpretedValue": "10:00 AM"}},
                    },
                },
            }

            book_response = book_appointment(book_event, mock_lambda_context)

            # Verify booking succeeded
            assert book_response["dialogAction"]["type"] == "Close"
            assert book_response["dialogAction"]["fulfillmentState"] == "Fulfilled"

            # Verify both calendar providers were called
            mock_check_calendar.get_available_slots.assert_called()
            mock_book_calendar.book_appointment.assert_called()
