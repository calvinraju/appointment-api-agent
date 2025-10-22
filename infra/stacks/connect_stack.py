"""Amazon Connect infrastructure stack: Instance, Contact Flows."""

from aws_cdk import (
    Stack,
    aws_connect as connect,
    aws_lambda as lambda_,
    aws_iam as iam,
    CfnOutput,
)
from constructs import Construct


class ConnectStack(Stack):
    """Creates Amazon Connect instance and contact flows."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        lex_bot_id: str,
        lex_bot_alias_id: str,
        post_call_processor_function: lambda_.Function,
        **kwargs,  # type: ignore
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Amazon Connect Instance
        # Note: CDK L2 constructs for Connect are limited, using CfnInstance
        instance = connect.CfnInstance(
            self,
            "AppointmentAIConnectInstance",
            identity_management_type="CONNECT_MANAGED",
            instance_alias="appointment-ai-dev",  # Must be globally unique
            attributes=connect.CfnInstance.AttributesProperty(
                inbound_calls=True,
                outbound_calls=False,
                contactflow_logs=True,
            ),
        )

        self.connect_instance_id = instance.attr_id
        self.connect_instance_arn = instance.attr_arn

        # Phone Number Claim (placeholder - requires manual claiming in AWS Console)
        # Amazon Connect phone number claiming is not fully supported in CloudFormation
        # This would need to be done post-deployment via:
        # 1. AWS Console
        # 2. AWS CLI: aws connect claim-phone-number
        # 3. Custom Resource Lambda

        # Note: Integration associations will be created manually after deployment
        # This is because Amazon Connect integration associations require a real instance ID
        # and cannot be created with CloudFormation tokens during initial deployment
        
        # Store the integration details for post-deployment setup
        self.lex_bot_id = lex_bot_id
        self.lex_bot_alias_id = lex_bot_alias_id
        self.post_call_processor_function = post_call_processor_function

        # Grant Connect permission to invoke Lambda
        post_call_processor_function.add_permission(
            "AllowConnectInvoke",
            principal=iam.ServicePrincipal("connect.amazonaws.com"),
            source_account=self.account,
        )

        # Contact Flow (simplified - full flow would be complex JSON)
        # In production, create flows using Amazon Connect console or import
        # This is a basic placeholder showing the structure

        contact_flow_content = {
            "Version": "2019-10-30",
            "StartAction": "greeting",
            "Actions": [
                {
                    "Identifier": "greeting",
                    "Type": "MessageParticipant",
                    "Parameters": {
                        "Text": "Thank you for calling. This call may be recorded for quality assurance. How can I help you today?"
                    },
                    "Transitions": {
                        "NextAction": "invoke_lex",
                        "Errors": [],
                        "Conditions": [],
                    },
                },
                {
                    "Identifier": "invoke_lex",
                    "Type": "ConnectParticipantWithLexBot",
                    "Parameters": {
                        "LexBot": {
                            "Name": "BizSchedulerBot",
                            "Region": self.region,
                            "AliasArn": f"arn:aws:lex:{self.region}:{self.account}:bot-alias/{lex_bot_id}/{lex_bot_alias_id}",
                        }
                    },
                    "Transitions": {
                        "NextAction": "check_handoff",
                        "Errors": [
                            {
                                "ErrorType": "NoMatchingError",
                                "NextAction": "transfer_to_agent",
                            }
                        ],
                        "Conditions": [],
                    },
                },
                {
                    "Identifier": "check_handoff",
                    "Type": "CheckAttribute",
                    "Parameters": {"Attribute": "handoff", "ComparisonValue": "true"},
                    "Transitions": {
                        "NextAction": "end_call",
                        "Conditions": [
                            {
                                "Condition": "Evaluate",
                                "ConditionValue": "true",
                                "NextAction": "transfer_to_agent",
                            }
                        ],
                    },
                },
                {
                    "Identifier": "transfer_to_agent",
                    "Type": "MessageParticipant",
                    "Parameters": {
                        "Text": "Let me connect you with someone who can help."
                    },
                    "Transitions": {"NextAction": "end_call"},
                },
                {
                    "Identifier": "end_call",
                    "Type": "DisconnectParticipant",
                    "Parameters": {},
                },
            ],
        }

        # Note: Contact flow creation via CFN is complex and may require custom resources
        # Simplified placeholder showing the structure

        # Outputs
        CfnOutput(
            self,
            "ConnectInstanceIdOutput",
            value=self.connect_instance_id,
            description="Amazon Connect Instance ID",
        )

        CfnOutput(
            self,
            "ConnectConsoleURL",
            value=f"https://console.aws.amazon.com/connect/v2/app/instances/{self.connect_instance_id}",
            description="Amazon Connect Console URL",
        )

        CfnOutput(
            self,
            "PostDeploymentSteps",
            value="1. Create Lex bot integration. 2. Create Lambda integration. 3. Claim phone number. 4. Create contact flow. 5. Assign phone number to flow.",
            description="Manual steps required after deployment",
        )
        
        CfnOutput(
            self,
            "IntegrationCommands",
            value=f"aws connect associate-lex-bot --instance-id ${{ConnectInstanceId}} --lex-bot Name=BizSchedulerBot,LexRegion={self.region} && aws connect associate-lambda-function --instance-id ${{ConnectInstanceId}} --function-arn {post_call_processor_function.function_arn}",
            description="AWS CLI commands to create integrations",
        )
