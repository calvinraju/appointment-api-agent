"""Monitoring infrastructure stack: CloudWatch Dashboards, Alarms, Budgets."""

from aws_cdk import (
    Stack,
    Duration,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_sns as sns,
    aws_budgets as budgets,
    aws_iam as iam,
)
from constructs import Construct
from typing import List


class MonitoringStack(Stack):
    """Creates monitoring, alarms, and budgets."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        lambda_functions: List[lambda_.Function],
        dynamodb_tables: List[dynamodb.Table],
        connect_instance_arn: str,
        lex_bot_id: str,
        **kwargs,  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # SNS Topic for alarms
        alarm_topic = sns.Topic(
            self,
            "AlarmTopic",
            display_name="Appointment AI Alarms",
        )

        # CloudWatch Dashboard
        dashboard = cloudwatch.Dashboard(
            self,
            "AppointmentAIDashboard",
            dashboard_name="AppointmentAI-Dashboard",
        )

        self.dashboard_name = dashboard.dashboard_name

        # Lambda Metrics
        lambda_widgets = []
        for func in lambda_functions:
            # Error rate alarm
            error_alarm = func.metric_errors(
                period=Duration.minutes(5),
                statistic="Sum",
            ).create_alarm(
                self,
                f"{func.node.id}ErrorAlarm",
                evaluation_periods=2,
                threshold=5,
                alarm_description=f"Errors in {func.node.id}",
            )
            error_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

            # Throttle alarm
            throttle_alarm = func.metric_throttles(
                period=Duration.minutes(5),
                statistic="Sum",
            ).create_alarm(
                self,
                f"{func.node.id}ThrottleAlarm",
                evaluation_periods=1,
                threshold=1,
                alarm_description=f"Throttling in {func.node.id}",
            )
            throttle_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

            # Duration widget
            lambda_widgets.append(
                cloudwatch.GraphWidget(
                    title=f"{func.node.id} Duration",
                    left=[
                        func.metric_duration(
                            statistic="Average",
                        ),
                        func.metric_duration(
                            statistic="p99",
                        ),
                    ],
                )
            )

            # Invocations and errors widget
            lambda_widgets.append(
                cloudwatch.GraphWidget(
                    title=f"{func.node.id} Invocations & Errors",
                    left=[func.metric_invocations()],
                    right=[func.metric_errors()],
                )
            )

        # Add Lambda widgets to dashboard
        for widget in lambda_widgets:
            dashboard.add_widgets(widget)

        # DynamoDB Metrics
        dynamodb_widgets = []
        for table in dynamodb_tables:
            # Throttled requests alarm
            read_throttle_alarm = table.metric_user_errors(
                period=Duration.minutes(5),
            ).create_alarm(
                self,
                f"{table.node.id}ReadThrottleAlarm",
                evaluation_periods=2,
                threshold=10,
                alarm_description=f"Read throttles in {table.node.id}",
            )
            read_throttle_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

            # DynamoDB widget
            dynamodb_widgets.append(
                cloudwatch.GraphWidget(
                    title=f"{table.node.id} Operations",
                    left=[
                        table.metric_consumed_read_capacity_units(),
                        table.metric_consumed_write_capacity_units(),
                    ],
                )
            )

        for widget in dynamodb_widgets:
            dashboard.add_widgets(widget)

        # Amazon Connect Metrics
        connect_widgets = [
            cloudwatch.GraphWidget(
                title="Connect Call Metrics",
                left=[
                    cloudwatch.Metric(
                        namespace="AWS/Connect",
                        metric_name="CallsPerInterval",
                        dimensions_map={
                            "InstanceId": connect_instance_arn.split("/")[-1],
                        },
                        statistic="Sum",
                        period=Duration.minutes(5),
                    ),
                ],
            ),
            cloudwatch.GraphWidget(
                title="Connect Concurrent Calls",
                left=[
                    cloudwatch.Metric(
                        namespace="AWS/Connect",
                        metric_name="ConcurrentCalls",
                        dimensions_map={
                            "InstanceId": connect_instance_arn.split("/")[-1],
                        },
                        statistic="Maximum",
                        period=Duration.minutes(1),
                    ),
                ],
            ),
        ]

        for widget in connect_widgets:
            dashboard.add_widgets(widget)

        # Lex Metrics
        lex_widgets = [
            cloudwatch.GraphWidget(
                title="Lex Missed Utterances",
                left=[
                    cloudwatch.Metric(
                        namespace="AWS/Lex",
                        metric_name="MissedUtterance",
                        dimensions_map={
                            "BotId": lex_bot_id,
                        },
                        statistic="Sum",
                        period=Duration.minutes(5),
                    ),
                ],
            ),
        ]

        for widget in lex_widgets:
            dashboard.add_widgets(widget)

        # High-level metrics widget
        overview_widget = cloudwatch.SingleValueWidget(
            title="System Overview",
            metrics=[
                cloudwatch.Metric(
                    namespace="AWS/Lambda",
                    metric_name="Invocations",
                    statistic="Sum",
                    period=Duration.hours(1),
                ),
                cloudwatch.Metric(
                    namespace="AWS/Connect",
                    metric_name="CallsPerInterval",
                    statistic="Sum",
                    period=Duration.hours(1),
                ),
            ],
            height=4,
        )

        dashboard.add_widgets(overview_widget)

        # AWS Budget Alert
        budget = budgets.CfnBudget(
            self,
            "MonthlyBudget",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_type="COST",
                time_unit="MONTHLY",
                budget_limit=budgets.CfnBudget.SpendProperty(
                    amount=100.0,
                    unit="USD",
                ),
                budget_name="AppointmentAI-Monthly-Budget",
            ),
            notifications_with_subscribers=[
                budgets.CfnBudget.NotificationWithSubscribersProperty(
                    notification=budgets.CfnBudget.NotificationProperty(
                        comparison_operator="GREATER_THAN",
                        notification_type="ACTUAL",
                        threshold=80,
                        threshold_type="PERCENTAGE",
                    ),
                    subscribers=[
                        budgets.CfnBudget.SubscriberProperty(
                            subscription_type="SNS",
                            address=alarm_topic.topic_arn,
                        )
                    ],
                )
            ],
        )

        # Grant budgets permission to publish to SNS
        alarm_topic.add_to_resource_policy(
            statement=iam.PolicyStatement(
                actions=["sns:Publish"],
                principals=[iam.ServicePrincipal("budgets.amazonaws.com")],
                resources=[alarm_topic.topic_arn],
            )
        )
