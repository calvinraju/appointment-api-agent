"""Integration tests for check_availability Lambda function."""

import os
from unittest.mock import patch
from services.check_availability.handler import lambda_handler


class TestCheckAvailabilityIntegration:
    """Integration tests for check_availability Lambda."""

    def test_check_availability_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_config,
        test_tables,
    ):
        """Test successful availability check."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to return available slots
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.get_available_slots.return_value = [
                {
                    "start_time": "2024-12-20T10:00:00Z",
                    "end_time": "2024-12-20T10:30:00Z",
                    "staff_id": None,
                },
                {
                    "start_time": "2024-12-20T14:00:00Z",
                    "end_time": "2024-12-20T14:30:00Z",
                    "staff_id": None,
                },
            ]

            # Test event
            event = {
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

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "ElicitSlot"
            assert response["dialogAction"]["slotToElicit"] == "TimeOfDay"
            assert (
                "availability" in response["dialogAction"]["message"]["content"].lower()
            )
            assert "consultation" in response["dialogAction"]["message"]["content"]
            assert "2024-12-20" in response["dialogAction"]["message"]["content"]

            # Check session attributes
            assert "availableSlots" in response["sessionAttributes"]
            assert "selectedService" in response["sessionAttributes"]
            assert "selectedDate" in response["sessionAttributes"]

    def test_check_availability_no_slots(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test availability check when no slots are available."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to return no slots
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.get_available_slots.return_value = []

            # Test event
            event = {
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

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "ElicitSlot"
            assert response["dialogAction"]["slotToElicit"] == "TimeOfDay"
            assert (
                "don't have availability"
                in response["dialogAction"]["message"]["content"].lower()
            )

    def test_check_availability_missing_service(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test availability check with missing service slot."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing service
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "CheckAvailability",
                "slots": {
                    "ServiceType": {"value": None},
                    "Date": {"value": {"interpretedValue": "2024-12-20"}},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "ServiceType"
        assert "service" in response["dialogAction"]["message"]["content"].lower()

    def test_check_availability_missing_date(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test availability check with missing date slot."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing date
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "CheckAvailability",
                "slots": {
                    "ServiceType": {"value": {"interpretedValue": "consultation"}},
                    "Date": {"value": None},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "Date"
        assert "date" in response["dialogAction"]["message"]["content"].lower()

    def test_check_availability_time_filtering(
        self, lambda_environment_variables, mock_lambda_context, seeded_config
    ):
        """Test time of day filtering functionality."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to return slots at different times
        with patch(
            "services.check_availability.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.get_available_slots.return_value = [
                {
                    "start_time": "2024-12-20T09:00:00Z",  # Morning
                    "end_time": "2024-12-20T09:30:00Z",
                    "staff_id": None,
                },
                {
                    "start_time": "2024-12-20T14:00:00Z",  # Afternoon
                    "end_time": "2024-12-20T14:30:00Z",
                    "staff_id": None,
                },
                {
                    "start_time": "2024-12-20T18:00:00Z",  # Evening
                    "end_time": "2024-12-20T18:30:00Z",
                    "staff_id": None,
                },
            ]

            # Test morning filtering
            event = {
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

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "ElicitSlot"
            # Should only show morning slots (9 AM)
            available_slots = response["sessionAttributes"]["availableSlots"]
            import json

            slots = json.loads(available_slots)
            assert len(slots) == 1  # Only morning slot
            assert "09:00" in slots[0]["start_time"]
