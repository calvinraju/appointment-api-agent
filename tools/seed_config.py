#!/usr/bin/env python3
"""Seed initial configuration data into DynamoDB."""

import argparse
import json
import os
import sys
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Union
import boto3


def convert_floats_to_decimal(obj: Any) -> Any:
    """
    Recursively convert all float values to Decimal for DynamoDB compatibility.

    DynamoDB doesn't accept Python float types - they must be Decimal.
    This function walks through nested dicts and lists, converting all floats.
    """
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {key: convert_floats_to_decimal(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(item) for item in obj]
    else:
        return obj


def seed_config(environment: str = "dev") -> None:
    """Seed configuration tables with example data."""

    # Support LocalStack for local development
    endpoint_url = os.getenv("LOCALSTACK_URL")
    if endpoint_url:
        print(f"Using LocalStack endpoint: {endpoint_url}")
        dynamodb = boto3.resource(
            "dynamodb", region_name="us-east-1", endpoint_url=endpoint_url
        )
    else:
        dynamodb = boto3.resource("dynamodb")

    # Get table name (would come from stack outputs in production)
    config_table_name = f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable"

    try:
        table = dynamodb.Table(config_table_name)
    except Exception as e:
        print(f"Error accessing table {config_table_name}: {e}")
        print("Make sure the stack is deployed and table name is correct")
        sys.exit(1)

    now = datetime.utcnow().isoformat() + "Z"

    # Services Configuration
    services_config = {
        "pk": "BUS#default",
        "sk": "TYPE#services",
        "name": "Default Business",
        "timezone": "America/New_York",
        "services": [
            {
                "service_id": "consultation",
                "name": "Initial Consultation",
                "duration_minutes": 30,
                "buffer_minutes": 10,
                "description": "30-minute consultation session",
                "active": True,
                "staff_ids": ["staff-1", "staff-2"],
                "price": 75.00,
            },
            {
                "service_id": "standard",
                "name": "Standard Service",
                "duration_minutes": 60,
                "buffer_minutes": 15,
                "description": "Standard 60-minute service",
                "active": True,
                "staff_ids": ["staff-1", "staff-2", "staff-3"],
                "price": 150.00,
            },
            {
                "service_id": "extended",
                "name": "Extended Session",
                "duration_minutes": 120,
                "buffer_minutes": 20,
                "description": "Extended 2-hour session",
                "active": True,
                "staff_ids": ["staff-1"],
                "price": 300.00,
            },
        ],
        "routing": {
            "default_staff": "staff-1",
            "allow_staff_preference": True,
        },
        "updated_at": now,
    }

    # Business Hours Configuration
    hours_config = {
        "pk": "BUS#default",
        "sk": "TYPE#hours",
        "timezone": "America/New_York",
        "hours": [
            {
                "day_of_week": 0,  # Monday
                "open_time": "09:00",
                "close_time": "17:00",
                "breaks": [{"start": "12:00", "end": "13:00"}],
            },
            {
                "day_of_week": 1,  # Tuesday
                "open_time": "09:00",
                "close_time": "17:00",
                "breaks": [{"start": "12:00", "end": "13:00"}],
            },
            {
                "day_of_week": 2,  # Wednesday
                "open_time": "09:00",
                "close_time": "17:00",
                "breaks": [{"start": "12:00", "end": "13:00"}],
            },
            {
                "day_of_week": 3,  # Thursday
                "open_time": "09:00",
                "close_time": "17:00",
                "breaks": [{"start": "12:00", "end": "13:00"}],
            },
            {
                "day_of_week": 4,  # Friday
                "open_time": "09:00",
                "close_time": "17:00",
                "breaks": [{"start": "12:00", "end": "13:00"}],
            },
        ],
        "updated_at": now,
    }

    # Routing Configuration
    routing_config = {
        "pk": "BUS#default",
        "sk": "TYPE#routing",
        "routing": {
            "default_staff": "staff-1",
            "allow_staff_preference": True,
            "load_balancing": "round_robin",
            "handoff_threshold": 0.4,
            "max_reprompts": 2,
            "enable_human_handoff": True,
        },
        "updated_at": now,
    }

    # Convert all floats to Decimal for DynamoDB compatibility
    services_config = convert_floats_to_decimal(services_config)
    hours_config = convert_floats_to_decimal(hours_config)
    routing_config = convert_floats_to_decimal(routing_config)

    # Insert configurations
    try:
        print(f"Seeding services configuration...")
        table.put_item(Item=services_config)
        print("✓ Services configuration created")

        print(f"Seeding business hours configuration...")
        table.put_item(Item=hours_config)
        print("✓ Business hours configuration created")

        print(f"Seeding routing configuration...")
        table.put_item(Item=routing_config)
        print("✓ Routing configuration created")

        print("\n✓ Configuration seeding complete!")
        print("\nNext steps:")
        print("1. Review configuration in DynamoDB console")
        print("2. Customize services and hours for your business")
        print("3. Run: make seed-faq")

    except Exception as e:
        print(f"✗ Error seeding configuration: {e}")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed configuration data")
    parser.add_argument(
        "--environment",
        default="dev",
        choices=["dev", "prod"],
        help="Environment to seed (default: dev)",
    )

    args = parser.parse_args()
    seed_config(args.environment)


if __name__ == "__main__":
    main()
