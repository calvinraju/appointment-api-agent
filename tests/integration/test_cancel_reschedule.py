"""Integration tests for cancel_reschedule Lambda function."""

import os
from unittest.mock import patch
from services.cancel_reschedule.handler import lambda_handler


class TestCancelRescheduleIntegration:
    """Integration tests for cancel_reschedule Lambda."""

    def test_cancel_appointment_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test successful appointment cancellation."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.cancel_appointment.return_value = True

            # Test event
            event = {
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

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert "cancelled" in response["dialogAction"]["message"]["content"].lower()

            # Verify calendar provider was called
            mock_calendar.cancel_appointment.assert_called_once()

    def test_reschedule_appointment_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test successful appointment rescheduling."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.reschedule_appointment.return_value = {
                "appointment_id": "rescheduled-appointment-123",
                "confirmation_code": "NEW123",
            }

            # Test event
            event = {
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
                        "NewTime": {"value": {"interpretedValue": "2:00 PM"}},
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert (
                "rescheduled" in response["dialogAction"]["message"]["content"].lower()
            )
            assert "NEW123" in response["dialogAction"]["message"]["content"]

            # Verify calendar provider was called
            mock_calendar.reschedule_appointment.assert_called_once()

    def test_cancel_missing_confirmation_code(
        self, lambda_environment_variables, mock_lambda_context, test_tables
    ):
        """Test cancellation with missing confirmation code."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing confirmation code
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "CancelReschedule",
                "slots": {
                    "Action": {"value": {"interpretedValue": "cancel"}},
                    "ConfirmationCode": {"value": None},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "ConfirmationCode"
        assert (
            "confirmation code"
            in response["dialogAction"]["message"]["content"].lower()
        )

    def test_reschedule_missing_new_date(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
    ):
        """Test rescheduling with missing new date."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing new date
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "CancelReschedule",
                "slots": {
                    "Action": {"value": {"interpretedValue": "reschedule"}},
                    "ConfirmationCode": {
                        "value": {
                            "interpretedValue": test_appointment["confirmation_code"]
                        }
                    },
                    "NewDate": {"value": None},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "NewDate"
        assert "new date" in response["dialogAction"]["message"]["content"].lower()

    def test_reschedule_missing_new_time(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
    ):
        """Test rescheduling with missing new time."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing new time
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "CancelReschedule",
                "slots": {
                    "Action": {"value": {"interpretedValue": "reschedule"}},
                    "ConfirmationCode": {
                        "value": {
                            "interpretedValue": test_appointment["confirmation_code"]
                        }
                    },
                    "NewDate": {"value": {"interpretedValue": "2024-12-21"}},
                    "NewTime": {"value": None},
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "NewTime"
        assert "new time" in response["dialogAction"]["message"]["content"].lower()

    def test_cancel_invalid_confirmation_code(
        self, lambda_environment_variables, mock_lambda_context, test_tables
    ):
        """Test cancellation with invalid confirmation code."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to return False (appointment not found)
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.cancel_appointment.return_value = False

            # Test event with invalid confirmation code
            event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "CancelReschedule",
                    "slots": {
                        "Action": {"value": {"interpretedValue": "cancel"}},
                        "ConfirmationCode": {
                            "value": {"interpretedValue": "INVALID123"}
                        },
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Failed"
            assert "not found" in response["dialogAction"]["message"]["content"].lower()

    def test_reschedule_calendar_error(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
    ):
        """Test rescheduling when calendar provider fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to raise an exception
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.reschedule_appointment.side_effect = Exception(
                "Calendar service unavailable"
            )

            # Test event
            event = {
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
                        "NewTime": {"value": {"interpretedValue": "2:00 PM"}},
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Failed"
            assert "error" in response["dialogAction"]["message"]["content"].lower()

    def test_cancel_calendar_error(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
    ):
        """Test cancellation when calendar provider fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock the calendar provider to raise an exception
        with patch(
            "services.cancel_reschedule.handler.CustomDBCalendarProvider"
        ) as mock_provider:
            mock_calendar = mock_provider.return_value
            mock_calendar.cancel_appointment.side_effect = Exception(
                "Calendar service unavailable"
            )

            # Test event
            event = {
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

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Failed"
            assert "error" in response["dialogAction"]["message"]["content"].lower()
