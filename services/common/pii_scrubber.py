"""PII scrubbing utility for logs and transcripts."""

import re
from typing import Any, Dict


class PIIScrubber:
    """Utility to redact PII from text and structured data."""

    # Regex patterns for common PII
    PHONE_PATTERN = re.compile(r"(\+?1?[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")
    EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
    SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

    # Credit card patterns (basic)
    CC_PATTERN = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")

    @classmethod
    def scrub_text(cls, text: str, redact_with: str = "[REDACTED]") -> str:
        """Scrub PII from text."""
        if not text:
            return text

        # Redact phone numbers - preserve spaces around the match
        def phone_replacer(match):
            # Get the full match including any leading/trailing spaces
            full_match = match.group(0)

            # Check if the match starts with a space
            if full_match.startswith(" "):
                return " " + redact_with
            else:
                return redact_with

        text = cls.PHONE_PATTERN.sub(phone_replacer, text)

        # Redact emails
        text = cls.EMAIL_PATTERN.sub(redact_with, text)

        # Redact SSNs
        text = cls.SSN_PATTERN.sub(redact_with, text)

        # Redact credit cards
        text = cls.CC_PATTERN.sub(redact_with, text)

        return text

    @classmethod
    def scrub_dict(
        cls,
        data: Dict[str, Any],
        keys_to_scrub: list[str] | None = None,
    ) -> Dict[str, Any]:
        """Scrub PII from dictionary values."""
        if keys_to_scrub is None:
            keys_to_scrub = [
                "phone",
                "email",
                "ssn",
                "credit_card",
                "customer_phone",
                "customer_email",
            ]

        scrubbed = {}
        for key, value in data.items():
            if key in keys_to_scrub:
                scrubbed[key] = "[REDACTED]"
            elif isinstance(value, str):
                scrubbed[key] = cls.scrub_text(value)
            elif isinstance(value, dict):
                scrubbed[key] = cls.scrub_dict(value, keys_to_scrub)
            elif isinstance(value, list):
                scrubbed[key] = [
                    (
                        cls.scrub_dict(item, keys_to_scrub)
                        if isinstance(item, dict)
                        else cls.scrub_text(item) if isinstance(item, str) else item
                    )
                    for item in value
                ]
            else:
                scrubbed[key] = value

        return scrubbed
