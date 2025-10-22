"""Data infrastructure stack: DynamoDB, S3, Secrets Manager, KMS."""

from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    SecretValue,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_kms as kms,
    aws_secretsmanager as secretsmanager,
    aws_ec2 as ec2,
)
from constructs import Construct


class DataStack(Stack):
    """Creates data storage infrastructure including DynamoDB tables, S3 buckets, and encryption keys."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        **kwargs  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # KMS Key for encryption at rest
        self.kms_key = kms.Key(
            self,
            "AppointmentAIKey",
            description="KMS key for AI Appointment Agent encryption",
            enable_key_rotation=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # DynamoDB Tables with on-demand billing and encryption

        # Appointments Table
        # PK: BUS#<businessId>#DATE#<yyyy-mm-dd>
        # SK: START#<iso-timestamp>
        self.appointments_table = dynamodb.Table(
            self,
            "AppointmentsTable",
            partition_key=dynamodb.Attribute(
                name="pk",
                type=dynamodb.AttributeType.STRING,
            ),
            sort_key=dynamodb.Attribute(
                name="sk",
                type=dynamodb.AttributeType.STRING,
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
            encryption_key=self.kms_key,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # GSI for customer lookups (find all appointments by customer)
        self.appointments_table.add_global_secondary_index(
            index_name="CustomerIndex",
            partition_key=dynamodb.Attribute(
                name="customerId",
                type=dynamodb.AttributeType.STRING,
            ),
            sort_key=dynamodb.Attribute(
                name="sk",
                type=dynamodb.AttributeType.STRING,
            ),
        )

        # GSI for staff lookups (find all appointments by staff member)
        self.appointments_table.add_global_secondary_index(
            index_name="StaffIndex",
            partition_key=dynamodb.Attribute(
                name="staffId",
                type=dynamodb.AttributeType.STRING,
            ),
            sort_key=dynamodb.Attribute(
                name="sk",
                type=dynamodb.AttributeType.STRING,
            ),
        )

        # Customers Table
        # PK: CUST#<phoneOrId>
        self.customers_table = dynamodb.Table(
            self,
            "CustomersTable",
            partition_key=dynamodb.Attribute(
                name="pk",
                type=dynamodb.AttributeType.STRING,
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
            encryption_key=self.kms_key,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # GSI for email lookups
        self.customers_table.add_global_secondary_index(
            index_name="EmailIndex",
            partition_key=dynamodb.Attribute(
                name="email",
                type=dynamodb.AttributeType.STRING,
            ),
        )

        # Config Table
        # PK: BUS#<businessId>
        # SK: TYPE#<services|hours|routing>
        self.config_table = dynamodb.Table(
            self,
            "ConfigTable",
            partition_key=dynamodb.Attribute(
                name="pk",
                type=dynamodb.AttributeType.STRING,
            ),
            sort_key=dynamodb.Attribute(
                name="sk",
                type=dynamodb.AttributeType.STRING,
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
            encryption_key=self.kms_key,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # CallLog Table
        # PK: CALL#<contactId>
        self.call_log_table = dynamodb.Table(
            self,
            "CallLogTable",
            partition_key=dynamodb.Attribute(
                name="pk",
                type=dynamodb.AttributeType.STRING,
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
            encryption_key=self.kms_key,
            removal_policy=RemovalPolicy.RETAIN,
            time_to_live_attribute="ttl",  # Auto-expire old logs
        )

        # GSI for outcome analysis
        self.call_log_table.add_global_secondary_index(
            index_name="OutcomeIndex",
            partition_key=dynamodb.Attribute(
                name="outcome",
                type=dynamodb.AttributeType.STRING,
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.STRING,
            ),
        )

        # S3 Buckets

        # FAQ Content Bucket
        self.faq_bucket = s3.Bucket(
            self,
            "FAQContentBucket",
            encryption=s3.BucketEncryption.KMS,
            encryption_key=self.kms_key,
            versioned=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                s3.LifecycleRule(
                    noncurrent_version_expiration=Duration.days(90),
                )
            ],
        )

        # Call Audio Bucket (optional, disabled by default via lifecycle)
        self.call_audio_bucket = s3.Bucket(
            self,
            "CallAudioBucket",
            encryption=s3.BucketEncryption.KMS,
            encryption_key=self.kms_key,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                s3.LifecycleRule(
                    enabled=False,  # Disabled by default
                    expiration=Duration.days(30),
                ),
            ],
        )

        # Secrets Manager for external calendar credentials (placeholders)

        # Google Calendar credentials (placeholder)
        self.google_calendar_secret = secretsmanager.Secret(
            self,
            "GoogleCalendarSecret",
            description="Google Calendar API credentials (placeholder)",
            secret_object_value={
                "client_id": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "client_secret": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "refresh_token": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
            },
            encryption_key=self.kms_key,
        )

        # Microsoft 365 Calendar credentials (placeholder)
        self.microsoft_calendar_secret = secretsmanager.Secret(
            self,
            "MicrosoftCalendarSecret",
            description="Microsoft 365 Calendar API credentials (placeholder)",
            secret_object_value={
                "client_id": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "client_secret": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "tenant_id": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "refresh_token": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
            },
            encryption_key=self.kms_key,
        )

        # SES/Pinpoint API keys (if needed beyond IAM)
        self.notification_secret = secretsmanager.Secret(
            self,
            "NotificationSecret",
            description="SES/Pinpoint API keys and configuration",
            secret_object_value={
                "ses_smtp_username": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "ses_smtp_password": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
                "pinpoint_application_id": SecretValue.unsafe_plain_text(
                    "PLACEHOLDER"
                ),
            },
            encryption_key=self.kms_key,
        )
