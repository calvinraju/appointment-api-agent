"""Compute infrastructure stack: Lambda Functions."""

from aws_cdk import (
    Stack,
    Duration,
    BundlingOptions,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_kms as kms,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct


class ComputeStack(Stack):
    """Creates Lambda functions for appointment agent."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        appointments_table: dynamodb.Table,
        customers_table: dynamodb.Table,
        config_table: dynamodb.Table,
        call_log_table: dynamodb.Table,
        faq_bucket: s3.Bucket,
        kms_key: kms.Key,
        **kwargs  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Common Lambda configuration
        common_env = {
            "APPOINTMENTS_TABLE": appointments_table.table_name,
            "CUSTOMERS_TABLE": customers_table.table_name,
            "CONFIG_TABLE": config_table.table_name,
            "CALL_LOG_TABLE": call_log_table.table_name,
            "FAQ_BUCKET": faq_bucket.bucket_name,
            "BUSINESS_ID": "default",
            "ENVIRONMENT": "dev",
            "LOG_LEVEL": "INFO",
        }

        # Lambda execution role with common permissions
        lambda_role = iam.Role(
            self,
            "LambdaExecutionRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaVPCAccessExecutionRole"
                ),
            ],
        )

        # Grant permissions
        appointments_table.grant_read_write_data(lambda_role)
        customers_table.grant_read_write_data(lambda_role)
        config_table.grant_read_data(lambda_role)
        call_log_table.grant_read_write_data(lambda_role)
        faq_bucket.grant_read(lambda_role)
        kms_key.grant_encrypt_decrypt(lambda_role)

        # Bedrock permissions for FAQ function
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=["*"],
            )
        )

        # SNS/SES permissions for reminders
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "sns:Publish",
                    "ses:SendEmail",
                    "ses:SendRawEmail",
                ],
                resources=["*"],
            )
        )

        # EventBridge Scheduler permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "scheduler:CreateSchedule",
                    "scheduler:DeleteSchedule",
                ],
                resources=["*"],
            )
        )

        # Check Availability Lambda
        self.check_availability_function = lambda_.Function(
            self,
            "CheckAvailability",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/check_availability/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(30),
            memory_size=512,
            environment=common_env,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Book Appointment Lambda
        self.book_appointment_function = lambda_.Function(
            self,
            "BookAppointment",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/book_appointment/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(30),
            memory_size=512,
            environment=common_env,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Cancel/Reschedule Lambda
        self.cancel_reschedule_function = lambda_.Function(
            self,
            "CancelReschedule",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/cancel_reschedule/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(30),
            memory_size=512,
            environment=common_env,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # FAQ RAG Lambda
        self.faq_function = lambda_.Function(
            self,
            "FAQRAG",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/faq_rag/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(60),  # Longer timeout for Bedrock calls
            memory_size=1024,
            environment=common_env,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Send Reminder Lambda
        self.send_reminder_function = lambda_.Function(
            self,
            "SendReminder",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/send_reminder/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(30),
            memory_size=512,
            environment={
                **common_env,
                "SES_FROM_EMAIL": "noreply@example.com",  # TODO: Update with actual email
            },
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Post Call Processor Lambda
        self.post_call_processor_function = lambda_.Function(
            self,
            "PostCallProcessor",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(
                "../",
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_11.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install -r requirements-lambda.txt -t /asset-output && cp -r services/post_call_processor/* /asset-output/"
                    ],
                ),
                exclude=[
                    "**/__pycache__",
                    "**/*.pyc",
                    "**/.pytest_cache",
                    "**/tests",
                    "**/.venv",
                    "**/venv",
                    "**/env",
                    "**/cdk.out",
                    "**/node_modules",
                    "**/.git",
                    "**/.gitignore",
                    "**/README.md",
                    "**/Makefile",
                    "**/pyproject.toml",
                    "**/pytest.ini",
                    "**/.coverage",
                    "**/htmlcov",
                    "**/dist",
                    "**/build",
                ],
            ),
            timeout=Duration.seconds(60),
            memory_size=512,
            environment=common_env,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            log_retention=logs.RetentionDays.ONE_MONTH,
        )
