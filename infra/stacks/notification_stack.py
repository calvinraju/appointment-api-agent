"""Notification infrastructure stack: SNS, SES, EventBridge."""

from aws_cdk import (
    Stack,
    aws_sns as sns,
    aws_ses as ses,
    aws_lambda as lambda_,
    aws_iam as iam,
)
from constructs import Construct


class NotificationStack(Stack):
    """Creates notification infrastructure for reminders and alerts."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        send_reminder_function: lambda_.Function,
        **kwargs  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # SNS Topic for operational alerts
        self.ops_alerts_topic = sns.Topic(
            self,
            "OpsAlertsTopic",
            display_name="Appointment AI Operational Alerts",
        )

        # Placeholder subscription (update with actual email)
        # self.ops_alerts_topic.add_subscription(
        #     subscriptions.EmailSubscription("ops@example.com")
        # )

        # SES Email Identity (verify domain or email)
        # Note: Email verification needs to be done manually or via custom resource
        # This is a placeholder configuration

        # Create configuration set for email tracking
        self.ses_config_set = ses.CfnConfigurationSet(
            self,
            "EmailConfigSet",
            name="appointment-reminders",
        )

        # Event destination for bounce/complaint tracking
        ses.CfnConfigurationSetEventDestination(
            self,
            "EmailEventDestination",
            configuration_set_name=self.ses_config_set.name,
            event_destination=ses.CfnConfigurationSetEventDestination.EventDestinationProperty(
                matching_event_types=["bounce", "complaint", "reject"],
                enabled=True,
                sns_destination=ses.CfnConfigurationSetEventDestination.SnsDestinationProperty(
                    topic_arn=self.ops_alerts_topic.topic_arn,
                ),
            ),
        )

        # Grant SES permissions to publish to SNS
        self.ops_alerts_topic.add_to_resource_policy(
            iam.PolicyStatement(
                actions=["sns:Publish"],
                principals=[iam.ServicePrincipal("ses.amazonaws.com")],
                resources=[self.ops_alerts_topic.topic_arn],
            )
        )

        # EventBridge Scheduler execution role
        self.scheduler_role = iam.Role(
            self,
            "SchedulerExecutionRole",
            assumed_by=iam.ServicePrincipal("scheduler.amazonaws.com"),
        )

        # Grant scheduler permission to invoke reminder Lambda
        send_reminder_function.grant_invoke(self.scheduler_role)
