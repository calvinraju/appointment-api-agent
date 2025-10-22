"""Integration tests for book_appointment Lambda function."""

import os
from unittest.mock import patch
from services.book_appointment.handler import lambda_handler


class TestBookAppointmentIntegration:
    """Integration tests for book_appointment Lambda."""

    def test_book_appointment_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
        test_customer,
    ):
        """Test successful appointment booking."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider
        with patch(
            "services.book_appointment.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.book_appointment.return_value = {
                "appointment_id": "test-appointment-456",
                "confirmation_code": "XYZ789",
            }

            # Test event with all required slots
            event = {
                "sessionAttributes": {
                    "availableSlots": '[{"start_time": "2024-12-20T10:00:00Z", "end_time": "2024-12-20T10:30:00Z", "staff_id": null}]',
                    "selectedService": "consultation",
                    "selectedDate": "2024-12-20",
                },
                "currentIntent": {
                    "name": "BookAppointment",
                    "slots": {
                        "CustomerName": {"value": {"interpretedValue": "John Doe"}},
                        "CustomerPhone": {
                            "value": {"interpretedValue": "+1-555-123-4567"}
                        },
                        "CustomerEmail": {
                            "value": {"interpretedValue": "john.doe@example.com"}
                        },
                        "SelectedTime": {"value": {"interpretedValue": "10:00 AM"}},
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert "confirmed" in response["dialogAction"]["message"]["content"].lower()
            assert "XYZ789" in response["dialogAction"]["message"]["content"]

            # Verify calendar provider was called
            mock_calendar.book_appointment.assert_called_once()

    def test_book_appointment_missing_customer_name(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test booking with missing customer name."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing customer name
        event = {
            "sessionAttributes": {
                "availableSlots": '[{"start_time": "2024-12-20T10:00:00Z", "end_time": "2024-12-20T10:30:00Z", "staff_id": null}]',
                "selectedService": "consultation",
                "selectedDate": "2024-12-20",
            },
            "currentIntent": {
                "name": "BookAppointment",
                "slots": {
                    "CustomerName": {"value": None},
                    "CustomerPhone": {"value": {"interpretedValue": "+1-555-123-4567"}},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "CustomerName"
        assert "name" in response["dialogAction"]["message"]["content"].lower()

    def test_book_appointment_missing_phone(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test booking with missing customer phone."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing phone
        event = {
            "sessionAttributes": {
                "availableSlots": '[{"start_time": "2024-12-20T10:00:00Z", "end_time": "2024-12-20T10:30:00Z", "staff_id": null}]',
                "selectedService": "consultation",
                "selectedDate": "2024-12-20",
            },
            "currentIntent": {
                "name": "BookAppointment",
                "slots": {
                    "CustomerName": {"value": {"interpretedValue": "John Doe"}},
                    "CustomerPhone": {"value": None},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "CustomerPhone"
        assert "phone" in response["dialogAction"]["message"]["content"].lower()

    def test_book_appointment_missing_session_data(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test booking with missing session data."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing session data
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "BookAppointment",
                "slots": {
                    "CustomerName": {"value": {"interpretedValue": "John Doe"}},
                    "CustomerPhone": {"value": {"interpretedValue": "+1-555-123-4567"}},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "Close"
        assert response["dialogAction"]["fulfillmentState"] == "Failed"
        assert "error" in response["dialogAction"]["message"]["content"].lower()

    def test_book_appointment_calendar_error(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test booking when calendar provider fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to raise an exception
        with patch(
            "services.book_appointment.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.book_appointment.side_effect = Exception(
                "Calendar service unavailable"
            )

            # Test event
            event = {
                "sessionAttributes": {
                    "availableSlots": '[{"start_time": "2024-12-20T10:00:00Z", "end_time": "2024-12-20T10:30:00Z", "staff_id": null}]',
                    "selectedService": "consultation",
                    "selectedDate": "2024-12-20",
                },
                "currentIntent": {
                    "name": "BookAppointment",
                    "slots": {
                        "CustomerName": {"value": {"interpretedValue": "John Doe"}},
                        "CustomerPhone": {
                            "value": {"interpretedValue": "+1-555-123-4567"}
                        },
                        "CustomerEmail": {
                            "value": {"interpretedValue": "john.doe@example.com"}
                        },
                        "SelectedTime": {"value": {"interpretedValue": "10:00 AM"}},
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Failed"
            assert "error" in response["dialogAction"]["message"]["content"].lower()

    def test_book_appointment_existing_customer(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
        test_customer,
    ):
        """Test booking appointment for existing customer."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider
        with patch(
            "services.book_appointment.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.book_appointment.return_value = {
                "appointment_id": "test-appointment-789",
                "confirmation_code": "ABC456",
            }

            # Test event with existing customer phone
            event = {
                "sessionAttributes": {
                    "availableSlots": '[{"start_time": "2024-12-20T10:00:00Z", "end_time": "2024-12-20T10:30:00Z", "staff_id": null}]',
                    "selectedService": "consultation",
                    "selectedDate": "2024-12-20",
                },
                "currentIntent": {
                    "name": "BookAppointment",
                    "slots": {
                        "CustomerName": {"value": {"interpretedValue": "John Doe"}},
                        "CustomerPhone": {
                            "value": {"interpretedValue": test_customer["phone"]}
                        },
                        "CustomerEmail": {
                            "value": {"interpretedValue": "john.doe@example.com"}
                        },
                        "SelectedTime": {"value": {"interpretedValue": "10:00 AM"}},
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert "confirmed" in response["dialogAction"]["message"]["content"].lower()

            # Verify calendar provider was called
            mock_calendar.book_appointment.assert_called_once()
