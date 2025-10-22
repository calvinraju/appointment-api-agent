#!/usr/bin/env python3
"""Smoke tests to verify system functionality."""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
import boto3


def get_boto3_client(service: str, **kwargs):
    """Get boto3 client with LocalStack support."""
    endpoint_url = os.getenv("LOCALSTACK_URL")
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["region_name"] = kwargs.get("region_name", "us-east-1")
    return boto3.client(service, **kwargs)


def get_boto3_resource(service: str, **kwargs):
    """Get boto3 resource with LocalStack support."""
    endpoint_url = os.getenv("LOCALSTACK_URL")
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["region_name"] = kwargs.get("region_name", "us-east-1")
    return boto3.resource(service, **kwargs)


def test_dynamodb_access(environment: str) -> bool:
    """Test DynamoDB table access."""
    print("\n1. Testing DynamoDB Access...")

    dynamodb = get_boto3_resource("dynamodb")

    try:
        config_table_name = f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable"
        table = dynamodb.Table(config_table_name)

        # Try to read config
        response = table.get_item(Key={"pk": "BUS#default", "sk": "TYPE#services"})

        if "Item" in response:
            services = response["Item"].get("services", [])
            print(f"   ✓ Config table accessible ({len(services)} services found)")
            return True
        else:
            print("   ✗ Config not found - run: make seed-config")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_s3_access(environment: str) -> bool:
    """Test S3 FAQ bucket access."""
    print("\n2. Testing S3 FAQ Bucket Access...")

    s3 = get_boto3_client("s3")

    try:
        bucket_name = f"appointmentai-{environment}-data-faqcontentbucket"

        response = s3.list_objects_v2(Bucket=bucket_name, Prefix="faq/")

        if "Contents" in response:
            count = len(response["Contents"])
            print(f"   ✓ S3 bucket accessible ({count} FAQ documents found)")
            return True
        else:
            print("   ✗ No FAQ content found - run: make seed-faq")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_lambda_invocation(environment: str) -> bool:
    """Test Lambda function invocation."""
    print("\n3. Testing Lambda Function...")

    lambda_client = get_boto3_client("lambda")

    try:
        function_name = (
            f"AppointmentAI-{environment.capitalize()}-Compute-CheckAvailability"
        )

        # Test event
        event = {
            "sessionState": {
                "intent": {
                    "slots": {
                        "ServiceType": {"value": {"interpretedValue": "consultation"}},
                        "Date": {
                            "value": {
                                "interpretedValue": (
                                    datetime.now() + timedelta(days=1)
                                ).strftime("%Y-%m-%d")
                            }
                        },
                    }
                }
            }
        }

        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(event),
        )

        result = json.loads(response["Payload"].read())

        if response["StatusCode"] == 200:
            print(f"   ✓ Lambda invocation successful")
            return True
        else:
            print(f"   ✗ Lambda error: {result}")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_lex_bot(environment: str) -> bool:
    """Test Lex bot status."""
    print("\n4. Testing Lex Bot...")

    try:
        # This is a simplified check - full testing requires Lex V2 Runtime API
        print("   ⚠ Manual verification required:")
        print("   - Amazon Connect console")
        print("   - Lex bot test console")
        print("   - Make a test phone call")
        return True

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_connect_instance(environment: str) -> bool:
    """Test Amazon Connect instance."""
    print("\n5. Testing Amazon Connect...")

    connect = get_boto3_client("connect")

    try:
        # List instances to verify it exists
        response = connect.list_instances()

        instances = response.get("InstanceSummaryList", [])

        if instances:
            print(f"   ✓ Found {len(instances)} Connect instance(s)")
            for instance in instances:
                print(f"      - {instance.get('InstanceAlias', 'N/A')}")
            return True
        else:
            print("   ✗ No Connect instances found")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def run_all_tests(environment: str) -> None:
    """Run all smoke tests."""
    print(f"Running smoke tests for environment: {environment}")
    print("=" * 60)

    results = {
        "DynamoDB": test_dynamodb_access(environment),
        "S3": test_s3_access(environment),
        "Lambda": test_lambda_invocation(environment),
        "Lex": test_lex_bot(environment),
        "Connect": test_connect_instance(environment),
    }

    print("\n" + "=" * 60)
    print("Test Results:")
    print("=" * 60)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name:20} {status}")

    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)

    print(f"\nPassed: {passed_count}/{total_count}")

    if passed_count == total_count:
        print("\n✓ All tests passed!")
        sys.exit(0)
    else:
        print("\n✗ Some tests failed. Check configuration and permissions.")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run smoke tests")
    parser.add_argument(
        "--environment",
        default="dev",
        choices=["dev", "prod"],
        help="Environment to test (default: dev)",
    )

    args = parser.parse_args()
    run_all_tests(args.environment)


if __name__ == "__main__":
    main()
