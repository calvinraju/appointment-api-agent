#!/usr/bin/env python3
"""CDK Application entry point for AI Appointment Scheduling Agent."""

import os
import aws_cdk as cdk
from stacks.networking_stack import NetworkingStack
from stacks.data_stack import DataStack
from stacks.compute_stack import ComputeStack
from stacks.lex_stack import LexStack
from stacks.connect_stack import ConnectStack
from stacks.notification_stack import NotificationStack
from stacks.monitoring_stack import MonitoringStack

app = cdk.App()

# Environment configuration
environment = app.node.try_get_context("environment") or "dev"
account = os.getenv("AWS_ACCOUNT_ID", "YOUR_AWS_ACCOUNT_ID")
region = os.getenv("AWS_REGION", "us-east-1")

env = cdk.Environment(account=account, region=region)

# Stack name prefix
prefix = f"AppointmentAI-{environment.capitalize()}"

# Tags applied to all resources
tags = {
    "Project": "AppointmentAI",
    "Environment": environment,
    "ManagedBy": "CDK",
    "CostCenter": "Engineering",
}

# Networking Stack (VPC, Subnets, NAT, Endpoints)
networking_stack = NetworkingStack(
    app,
    f"{prefix}-Networking",
    env=env,
    description="VPC infrastructure for AI Appointment Agent",
)

# Data Stack (DynamoDB, S3, Secrets Manager, KMS)
data_stack = DataStack(
    app,
    f"{prefix}-Data",
    vpc=networking_stack.vpc,
    env=env,
    description="Data storage and secrets for AI Appointment Agent",
)

# Compute Stack (Lambda Functions)
compute_stack = ComputeStack(
    app,
    f"{prefix}-Compute",
    vpc=networking_stack.vpc,
    appointments_table=data_stack.appointments_table,
    customers_table=data_stack.customers_table,
    config_table=data_stack.config_table,
    call_log_table=data_stack.call_log_table,
    faq_bucket=data_stack.faq_bucket,
    kms_key=data_stack.kms_key,
    env=env,
    description="Lambda functions for AI Appointment Agent",
)

# Notification Stack (SNS, SES, EventBridge)
notification_stack = NotificationStack(
    app,
    f"{prefix}-Notification",
    send_reminder_function=compute_stack.send_reminder_function,
    env=env,
    description="Notification and reminder infrastructure",
)

# Lex V2 Stack (Bot, Intents, Slots)
lex_stack = LexStack(
    app,
    f"{prefix}-Lex",
    check_availability_function=compute_stack.check_availability_function,
    book_appointment_function=compute_stack.book_appointment_function,
    cancel_reschedule_function=compute_stack.cancel_reschedule_function,
    faq_function=compute_stack.faq_function,
    config_table=data_stack.config_table,
    env=env,
    description="Lex V2 bot for AI Appointment Agent",
)

# Connect Stack (Amazon Connect Instance, Contact Flow)
connect_stack = ConnectStack(
    app,
    f"{prefix}-Connect",
    lex_bot_id=lex_stack.bot_id,
    lex_bot_alias_id=lex_stack.bot_alias_id,
    post_call_processor_function=compute_stack.post_call_processor_function,
    env=env,
    description="Amazon Connect instance and contact flows",
)

# Monitoring Stack (CloudWatch, Alarms, Budgets)
monitoring_stack = MonitoringStack(
    app,
    f"{prefix}-Monitoring",
    lambda_functions=[
        compute_stack.check_availability_function,
        compute_stack.book_appointment_function,
        compute_stack.cancel_reschedule_function,
        compute_stack.faq_function,
        compute_stack.send_reminder_function,
        compute_stack.post_call_processor_function,
    ],
    dynamodb_tables=[
        data_stack.appointments_table,
        data_stack.customers_table,
        data_stack.config_table,
        data_stack.call_log_table,
    ],
    connect_instance_arn=connect_stack.connect_instance_arn,
    lex_bot_id=lex_stack.bot_id,
    env=env,
    description="Monitoring, alarms, and budgets",
)

# Apply tags to all stacks
for stack in [
    networking_stack,
    data_stack,
    compute_stack,
    notification_stack,
    lex_stack,
    connect_stack,
    monitoring_stack,
]:
    for key, value in tags.items():
        cdk.Tags.of(stack).add(key, value)

# Outputs
cdk.CfnOutput(
    networking_stack,
    "VpcId",
    value=networking_stack.vpc.vpc_id,
    description="VPC ID",
)

cdk.CfnOutput(
    connect_stack,
    "ConnectInstanceId",
    value=connect_stack.connect_instance_id,
    description="Amazon Connect Instance ID",
)

cdk.CfnOutput(
    lex_stack,
    "LexBotId",
    value=lex_stack.bot_id,
    description="Lex V2 Bot ID",
)

cdk.CfnOutput(
    monitoring_stack,
    "DashboardURL",
    value=f"https://console.aws.amazon.com/cloudwatch/home?region={region}#dashboards:name={monitoring_stack.dashboard_name}",
    description="CloudWatch Dashboard URL",
)

app.synth()
