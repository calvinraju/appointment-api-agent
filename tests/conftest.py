"""Pytest configuration and fixtures for integration tests."""

import os
import pytest
import boto3
from decimal import Decimal
import json
from datetime import datetime


@pytest.fixture(scope="session")
def localstack_endpoint():
    """Get LocalStack endpoint URL."""
    return os.getenv("LOCALSTACK_URL", "http://localhost:4566")


@pytest.fixture(scope="session")
def aws_region():
    """Get AWS region for tests."""
    return "us-east-1"


@pytest.fixture(scope="session")
def environment():
    """Get test environment name."""
    return "test"


@pytest.fixture(scope="session")
def business_id():
    """Get test business ID."""
    return "test-business"


@pytest.fixture(scope="session")
def boto3_session(localstack_endpoint, aws_region):
    """Create boto3 session with LocalStack configuration."""
    session = boto3.Session(region_name=aws_region)

    # Configure for LocalStack if endpoint is provided
    if localstack_endpoint:
        os.environ["AWS_ENDPOINT_URL"] = localstack_endpoint
        os.environ["AWS_ACCESS_KEY_ID"] = "test"
        os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
        os.environ["AWS_DEFAULT_REGION"] = aws_region

    return session


@pytest.fixture(scope="session")
def dynamodb_resource(boto3_session, localstack_endpoint):
    """Create DynamoDB resource."""
    if localstack_endpoint:
        return boto3_session.resource("dynamodb", endpoint_url=localstack_endpoint)
    return boto3_session.resource("dynamodb")


@pytest.fixture(scope="session")
def s3_client(boto3_session, localstack_endpoint):
    """Create S3 client."""
    if localstack_endpoint:
        return boto3_session.client("s3", endpoint_url=localstack_endpoint)
    return boto3_session.client("s3")


@pytest.fixture(scope="session")
def lambda_client(boto3_session, localstack_endpoint):
    """Create Lambda client."""
    if localstack_endpoint:
        return boto3_session.client("lambda", endpoint_url=localstack_endpoint)
    return boto3_session.client("lambda")


@pytest.fixture(scope="session")
def test_tables(dynamodb_resource, environment):
    """Create test DynamoDB tables."""
    table_names = {
        "appointments": f"AppointmentAI-{environment.capitalize()}-Data-AppointmentsTable",
        "customers": f"AppointmentAI-{environment.capitalize()}-Data-CustomersTable",
        "config": f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable",
        "call_log": f"AppointmentAI-{environment.capitalize()}-Data-CallLogTable",
    }

    tables = {}

    # Create Appointments table
    tables["appointments"] = dynamodb_resource.create_table(
        TableName=table_names["appointments"],
        KeySchema=[{"AttributeName": "appointment_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "appointment_id", "AttributeType": "S"},
            {"AttributeName": "business_id", "AttributeType": "S"},
            {"AttributeName": "date", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "BusinessDateIndex",
                "KeySchema": [
                    {"AttributeName": "business_id", "KeyType": "HASH"},
                    {"AttributeName": "date", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    # Create Customers table
    tables["customers"] = dynamodb_resource.create_table(
        TableName=table_names["customers"],
        KeySchema=[{"AttributeName": "customer_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "customer_id", "AttributeType": "S"},
            {"AttributeName": "phone", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "PhoneIndex",
                "KeySchema": [{"AttributeName": "phone", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    # Create Config table
    tables["config"] = dynamodb_resource.create_table(
        TableName=table_names["config"],
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
            {"AttributeName": "sk", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "sk", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    # Create CallLog table
    tables["call_log"] = dynamodb_resource.create_table(
        TableName=table_names["call_log"],
        KeySchema=[{"AttributeName": "call_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "call_id", "AttributeType": "S"},
            {"AttributeName": "business_id", "AttributeType": "S"},
            {"AttributeName": "timestamp", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "BusinessTimestampIndex",
                "KeySchema": [
                    {"AttributeName": "business_id", "KeyType": "HASH"},
                    {"AttributeName": "timestamp", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    # Wait for tables to be created
    for table in tables.values():
        table.wait_until_exists()

    return tables


@pytest.fixture(scope="session")
def test_s3_bucket(s3_client, environment):
    """Create test S3 bucket for FAQ content."""
    bucket_name = f"appointmentai-{environment}-faq-content"

    try:
        s3_client.create_bucket(Bucket=bucket_name)
    except s3_client.exceptions.BucketAlreadyExists:
        pass

    return bucket_name


@pytest.fixture(scope="function")
def seeded_config(test_tables):
    """Seed test configuration data."""
    config_table = test_tables["config"]

    # Services configuration
    services_config = {
        "pk": "SERVICES",
        "sk": "default",
        "services": [
            {
                "service_id": "consultation",
                "name": "Consultation",
                "duration_minutes": Decimal("30"),
                "buffer_minutes": Decimal("5"),
                "price": Decimal("100.00"),
                "description": "Initial consultation",
            },
            {
                "service_id": "followup",
                "name": "Follow-up",
                "duration_minutes": Decimal("15"),
                "buffer_minutes": Decimal("5"),
                "price": Decimal("50.00"),
                "description": "Follow-up appointment",
            },
        ],
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    # Business hours configuration
    hours_config = {
        "pk": "HOURS",
        "sk": "default",
        "hours": {
            "monday": {"start": "09:00", "end": "17:00", "enabled": True},
            "tuesday": {"start": "09:00", "end": "17:00", "enabled": True},
            "wednesday": {"start": "09:00", "end": "17:00", "enabled": True},
            "thursday": {"start": "09:00", "end": "17:00", "enabled": True},
            "friday": {"start": "09:00", "end": "17:00", "enabled": True},
            "saturday": {"start": "10:00", "end": "14:00", "enabled": False},
            "sunday": {"start": "10:00", "end": "14:00", "enabled": False},
        },
        "timezone": "America/New_York",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    # Routing configuration
    routing_config = {
        "pk": "ROUTING",
        "sk": "default",
        "routing": {
            "handoff_threshold": Decimal("0.7"),
            "handoff_enabled": True,
            "max_retries": 3,
            "timeout_seconds": 30,
        },
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    # Insert configurations
    config_table.put_item(Item=services_config)
    config_table.put_item(Item=hours_config)
    config_table.put_item(Item=routing_config)

    return {
        "services": services_config,
        "hours": hours_config,
        "routing": routing_config,
    }


@pytest.fixture(scope="function")
def seeded_faq_content(test_s3_bucket, s3_client):
    """Seed test FAQ content in S3."""
    faq_content = {
        "faqs": [
            {
                "question": "What are your business hours?",
                "answer": "We are open Monday through Friday from 9 AM to 5 PM.",
            },
            {
                "question": "How do I cancel an appointment?",
                "answer": "You can cancel your appointment by calling us or using our online system.",
            },
            {
                "question": "What services do you offer?",
                "answer": "We offer consultations and follow-up appointments.",
            },
        ]
    }

    s3_client.put_object(
        Bucket=test_s3_bucket,
        Key="faq-content.json",
        Body=json.dumps(faq_content),
        ContentType="application/json",
    )

    return faq_content


@pytest.fixture(scope="function")
def test_customer(test_tables):
    """Create a test customer."""
    customers_table = test_tables["customers"]

    customer = {
        "customer_id": "test-customer-123",
        "first_name": "John",
        "last_name": "Doe",
        "phone": "+1-555-123-4567",
        "email": "john.doe@example.com",
        "preferences": {"preferred_contact": "phone", "timezone": "America/New_York"},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    customers_table.put_item(Item=customer)
    return customer


@pytest.fixture(scope="function")
def test_appointment(test_tables, test_customer):
    """Create a test appointment."""
    appointments_table = test_tables["appointments"]

    appointment = {
        "appointment_id": "test-appointment-123",
        "business_id": "test-business",
        "customer_id": test_customer["customer_id"],
        "service_id": "consultation",
        "date": "2024-12-20",
        "start_time": "2024-12-20T10:00:00Z",
        "end_time": "2024-12-20T10:30:00Z",
        "status": "confirmed",
        "confirmation_code": "ABC123",
        "reminders_scheduled": True,
        "metadata": {"source": "phone", "notes": "Test appointment"},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    appointments_table.put_item(Item=appointment)
    return appointment


@pytest.fixture(scope="function")
def lambda_environment_variables(environment, test_tables, test_s3_bucket, business_id):
    """Set up environment variables for Lambda functions."""
    env_vars = {
        "ENVIRONMENT": environment,
        "BUSINESS_ID": business_id,
        "APPOINTMENTS_TABLE": test_tables["appointments"].table_name,
        "CUSTOMERS_TABLE": test_tables["customers"].table_name,
        "CONFIG_TABLE": test_tables["config"].table_name,
        "CALL_LOG_TABLE": test_tables["call_log"].table_name,
        "FAQ_BUCKET": test_s3_bucket,
        "AWS_DEFAULT_REGION": "us-east-1",
    }

    # Add LocalStack endpoint if available
    localstack_url = os.getenv("LOCALSTACK_URL")
    if localstack_url:
        env_vars["LOCALSTACK_URL"] = localstack_url

    return env_vars


@pytest.fixture(scope="function")
def mock_lambda_context():
    """Create a mock Lambda context."""

    class MockContext:
        def __init__(self):
            self.function_name = "test-function"
            self.function_version = "1"
            self.invoked_function_arn = (
                "arn:aws:lambda:us-east-1:123456789012:function:test-function"
            )
            self.memory_limit_in_mb = 128
            self.remaining_time_in_millis = lambda: 30000
            self.log_group_name = "/aws/lambda/test-function"
            self.log_stream_name = "2024/01/01/[$LATEST]test-stream"
            self.aws_request_id = "test-request-id"

    return MockContext()
