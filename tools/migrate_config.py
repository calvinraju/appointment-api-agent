#!/usr/bin/env python3
"""Migrate configuration schema between versions."""

import argparse
import json
import os
import sys
from datetime import datetime
import boto3


def get_boto3_resource(service: str, **kwargs):
    """Get boto3 resource with LocalStack support."""
    endpoint_url = os.getenv("LOCALSTACK_URL")
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["region_name"] = kwargs.get("region_name", "us-east-1")
    return boto3.resource(service, **kwargs)


def migrate_v1_to_v2(config: dict) -> dict:
    """
    Migrate configuration from v1 to v2 schema.

    Example migration: Add new fields, restructure data, etc.
    """
    print("Migrating v1 → v2...")

    # Add version field
    config["schema_version"] = "v2"

    # Example: Add new routing fields
    if "routing" in config:
        if "load_balancing" not in config["routing"]:
            config["routing"]["load_balancing"] = "round_robin"

        if "handoff_threshold" not in config["routing"]:
            config["routing"]["handoff_threshold"] = 0.4

    # Example: Ensure all services have buffer_minutes
    if "services" in config:
        for service in config["services"]:
            if "buffer_minutes" not in service:
                service["buffer_minutes"] = 10

    # Update timestamp
    config["updated_at"] = datetime.utcnow().isoformat() + "Z"

    return config


def migrate_v2_to_v3(config: dict) -> dict:
    """Migrate configuration from v2 to v3 schema."""
    print("Migrating v2 → v3...")

    # Future migration logic here
    config["schema_version"] = "v3"
    config["updated_at"] = datetime.utcnow().isoformat() + "Z"

    return config


def backup_config(table_name: str, pk: str, sk: str) -> None:
    """Backup configuration before migration."""
    dynamodb = get_boto3_resource("dynamodb")
    table = dynamodb.Table(table_name)

    try:
        response = table.get_item(Key={"pk": pk, "sk": sk})

        if "Item" in response:
            backup_file = (
                f"config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )

            with open(backup_file, "w") as f:
                json.dump(response["Item"], f, indent=2, default=str)

            print(f"✓ Backup saved to: {backup_file}")
        else:
            print("⚠ No existing configuration found to backup")

    except Exception as e:
        print(f"✗ Error backing up configuration: {e}")
        sys.exit(1)


def migrate_config(
    environment: str,
    from_version: str,
    to_version: str,
    dry_run: bool = False,
) -> None:
    """Migrate configuration between schema versions."""

    dynamodb = get_boto3_resource("dynamodb")
    config_table_name = f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable"

    try:
        table = dynamodb.Table(config_table_name)
    except Exception as e:
        print(f"✗ Error accessing table: {e}")
        sys.exit(1)

    # Backup first
    print("\nBacking up existing configuration...")
    backup_config(config_table_name, "BUS#default", "TYPE#services")

    # Read current config
    print("\nReading current configuration...")
    response = table.get_item(Key={"pk": "BUS#default", "sk": "TYPE#services"})

    if "Item" not in response:
        print("✗ No configuration found")
        sys.exit(1)

    config = response["Item"]
    print(f"Current version: {config.get('schema_version', 'v1')}")

    # Perform migration
    if from_version == "v1" and to_version == "v2":
        migrated_config = migrate_v1_to_v2(config)
    elif from_version == "v2" and to_version == "v3":
        migrated_config = migrate_v2_to_v3(config)
    else:
        print(f"✗ Migration path {from_version} → {to_version} not supported")
        sys.exit(1)

    print(f"Migrated to: {migrated_config.get('schema_version')}")

    if dry_run:
        print("\n--- DRY RUN: Changes not applied ---")
        print(json.dumps(migrated_config, indent=2, default=str))
    else:
        print("\nApplying migration...")
        table.put_item(Item=migrated_config)
        print("✓ Migration complete!")

        print("\nNext steps:")
        print("1. Verify configuration in DynamoDB console")
        print("2. Test the system")
        print("3. If issues, restore from backup file")


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate configuration schema")
    parser.add_argument(
        "--environment",
        default="dev",
        choices=["dev", "prod"],
        help="Environment (default: dev)",
    )
    parser.add_argument(
        "--from",
        dest="from_version",
        required=True,
        choices=["v1", "v2"],
        help="Source schema version",
    )
    parser.add_argument(
        "--to",
        dest="to_version",
        required=True,
        choices=["v2", "v3"],
        help="Target schema version",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without applying",
    )

    args = parser.parse_args()

    migrate_config(
        args.environment,
        args.from_version,
        args.to_version,
        args.dry_run,
    )


if __name__ == "__main__":
    main()
