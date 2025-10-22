"""Unit tests for check_availability Lambda function."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.check_availability.handler import lambda_handler, _filter_by_time_of_day
from services.common.models import TimeSlot


@pytest.fixture
def mock_env(monkeypatch):
    """Set up mock environment variables."""
    monkeypatch.setenv("APPOINTMENTS_TABLE", "test-appointments")
    monkeypatch.setenv("CONFIG_TABLE", "test-config")
    monkeypatch.setenv("BUSINESS_ID", "default")


@pytest.fixture
def lex_event():
    """Create a sample Lex event."""
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    return {
        "sessionState": {
            "intent": {
                "slots": {
                    "ServiceType": {"value": {"interpretedValue": "consultation"}},
                    "Date": {"value": {"interpretedValue": tomorrow}},
                    "TimeOfDay": {"value": {"interpretedValue": "morning"}},
                }
            }
        }
    }


def test_filter_by_time_of_day():
    """Test time of day filtering."""
    slots = [
        TimeSlot(start_time="2024-10-21T09:00:00Z", end_time="2024-10-21T09:30:00Z"),
        TimeSlot(start_time="2024-10-21T14:00:00Z", end_time="2024-10-21T14:30:00Z"),
        TimeSlot(start_time="2024-10-21T18:00:00Z", end_time="2024-10-21T18:30:00Z"),
    ]

    # Test morning filter
    morning_slots = _filter_by_time_of_day(slots, "morning")
    assert len(morning_slots) == 1
    assert "09:00" in morning_slots[0].start_time

    # Test afternoon filter
    afternoon_slots = _filter_by_time_of_day(slots, "afternoon")
    assert len(afternoon_slots) == 1
    assert "14:00" in afternoon_slots[0].start_time

    # Test evening filter
    evening_slots = _filter_by_time_of_day(slots, "evening")
    assert len(evening_slots) == 1
    assert "18:00" in evening_slots[0].start_time


@patch("services.check_availability.handler.CustomDbProvider")
def test_lambda_handler_success(mock_provider, lex_event, mock_env):
    """Test successful availability check."""
    # Mock provider response
    mock_instance = Mock()
    mock_instance.get_available_slots.return_value = [
        TimeSlot(start_time="2024-10-21T09:00:00Z", end_time="2024-10-21T09:30:00Z"),
        TimeSlot(start_time="2024-10-21T10:00:00Z", end_time="2024-10-21T10:30:00Z"),
    ]
    mock_provider.return_value = mock_instance

    # Invoke handler
    response = lambda_handler(lex_event, None)

    # Verify response
    assert "sessionState" in response
    assert "messages" in response
    assert len(response["messages"]) > 0

    # Verify message contains times
    message = response["messages"][0]["content"]
    assert "9:00" in message or "10:00" in message


@patch("services.check_availability.handler.CustomDbProvider")
def test_lambda_handler_no_availability(mock_provider, lex_event, mock_env):
    """Test when no slots are available."""
    # Mock empty response
    mock_instance = Mock()
    mock_instance.get_available_slots.return_value = []
    mock_provider.return_value = mock_instance

    # Invoke handler
    response = lambda_handler(lex_event, None)

    # Verify response indicates no availability
    message = response["messages"][0]["content"]
    assert "don't have availability" in message.lower()


def test_lambda_handler_missing_service(mock_env):
    """Test missing service type slot."""
    event = {"sessionState": {"intent": {"slots": {}}}}

    response = lambda_handler(event, None)

    # Should elicit service type
    assert response["sessionState"]["dialogAction"]["type"] == "ElicitSlot"
    assert response["sessionState"]["dialogAction"]["slotToElicit"] == "ServiceType"
