"""Unit tests for PII scrubbing functionality."""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.common.pii_scrubber import PIIScrubber


def test_scrub_phone_numbers():
    """Test phone number redaction."""
    test_cases = [
        ("Call me at 555-123-4567", "Call me at [REDACTED]"),
        ("Phone: (555) 123-4567", "Phone: [REDACTED]"),
        ("Contact: 555.123.4567", "Contact: [REDACTED]"),
        ("+1-555-123-4567", "[REDACTED]"),
    ]

    for input_text, expected in test_cases:
        result = PIIScrubber.scrub_text(input_text)
        assert result == expected, f"Failed for: {input_text}"


def test_scrub_emails():
    """Test email address redaction."""
    test_cases = [
        ("Email: user@example.com", "Email: [REDACTED]"),
        ("Contact me@test.co", "Contact [REDACTED]"),
        ("john.doe+tag@company.org", "[REDACTED]"),
    ]

    for input_text, expected in test_cases:
        result = PIIScrubber.scrub_text(input_text)
        assert result == expected, f"Failed for: {input_text}"


def test_scrub_ssn():
    """Test SSN redaction."""
    text = "SSN: 123-45-6789"
    result = PIIScrubber.scrub_text(text)
    assert result == "SSN: [REDACTED]"


def test_scrub_dict():
    """Test dictionary scrubbing."""
    data = {
        "name": "John Doe",
        "phone": "555-123-4567",
        "email": "john@example.com",
        "ssn": "123-45-6789",
        "nested": {
            "phone": "555-987-6543",
        },
    }

    scrubbed = PIIScrubber.scrub_dict(data)

    assert scrubbed["name"] == "John Doe"  # Not in keys_to_scrub
    assert scrubbed["phone"] == "[REDACTED]"
    assert scrubbed["email"] == "[REDACTED]"
    assert scrubbed["ssn"] == "[REDACTED]"
    assert scrubbed["nested"]["phone"] == "[REDACTED]"


def test_scrub_text_no_pii():
    """Test text without PII remains unchanged."""
    text = "This is a normal message with no sensitive data."
    result = PIIScrubber.scrub_text(text)
    assert result == text


def test_custom_redaction_string():
    """Test custom redaction string."""
    text = "Call 555-123-4567"
    result = PIIScrubber.scrub_text(text, redact_with="***")
    assert result == "Call ***"
