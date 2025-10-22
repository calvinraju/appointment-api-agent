"""Structured JSON logging utility."""

import json
import logging
import os
import sys
from datetime import datetime
from typing import Any, Dict, Optional


class StructuredLogger:
    """Structured JSON logger for Lambda functions."""

    def __init__(self, name: str, level: str = "INFO"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level))

        # Remove default handlers
        self.logger.handlers = []

        # Add structured handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        self.logger.addHandler(handler)

        self.service_name = name
        self.environment = os.getenv("ENVIRONMENT", "dev")

    def _log(
        self,
        level: str,
        message: str,
        extra: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None,
    ) -> None:
        """Log structured JSON message."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level,
            "service": self.service_name,
            "environment": self.environment,
            "message": message,
        }

        if extra:
            log_entry["extra"] = extra

        if error:
            log_entry["error"] = {
                "type": type(error).__name__,
                "message": str(error),
            }

        self.logger.log(getattr(logging, level), json.dumps(log_entry, default=str))

    def info(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log info message."""
        self._log("INFO", message, extra)

    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log warning message."""
        self._log("WARNING", message, extra)

    def error(
        self,
        message: str,
        extra: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None,
    ) -> None:
        """Log error message."""
        self._log("ERROR", message, extra, error)

    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log debug message."""
        self._log("DEBUG", message, extra)


def get_logger(name: str) -> StructuredLogger:
    """Get or create a structured logger."""
    log_level = os.getenv("LOG_LEVEL", "INFO")
    return StructuredLogger(name, log_level)
