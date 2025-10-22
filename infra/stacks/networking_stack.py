"""Networking infrastructure stack: VPC, Subnets, NAT Gateways, VPC Endpoints."""

from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
)
from constructs import Construct


class NetworkingStack(Stack):
    """Creates VPC infrastructure with 2 AZs, public/private subnets, and NAT gateways."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:  # type: ignore
        super().__init__(scope, construct_id, **kwargs)

        # VPC with 2 AZs, public and private subnets
        self.vpc = ec2.Vpc(
            self,
            "AppointmentAIVpc",
            max_azs=2,
            nat_gateways=2,  # One NAT per AZ for high availability
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
            enable_dns_hostnames=True,
            enable_dns_support=True,
        )

        # VPC Endpoints for AWS Services (reduces NAT costs and improves security)

        # SSM Endpoints for Systems Manager access
        self.vpc.add_interface_endpoint(
            "SSMEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.SSM,
        )

        self.vpc.add_interface_endpoint(
            "SSMMessagesEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.SSM_MESSAGES,
        )

        self.vpc.add_interface_endpoint(
            "EC2MessagesEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.EC2_MESSAGES,
        )

        # DynamoDB Gateway Endpoint (no additional cost)
        self.vpc.add_gateway_endpoint(
            "DynamoDBEndpoint",
            service=ec2.GatewayVpcEndpointAwsService.DYNAMODB,
        )

        # S3 Gateway Endpoint (no additional cost)
        self.vpc.add_gateway_endpoint(
            "S3Endpoint",
            service=ec2.GatewayVpcEndpointAwsService.S3,
        )

        # Secrets Manager Endpoint for secure credential retrieval
        self.vpc.add_interface_endpoint(
            "SecretsManagerEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.SECRETS_MANAGER,
        )

        # Lambda Endpoint for Lambda invocations within VPC
        self.vpc.add_interface_endpoint(
            "LambdaEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.LAMBDA_,
        )

        # STS Endpoint for IAM role assumption
        self.vpc.add_interface_endpoint(
            "STSEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.STS,
        )

        # CloudWatch Logs Endpoint
        self.vpc.add_interface_endpoint(
            "CloudWatchLogsEndpoint",
            service=ec2.InterfaceVpcEndpointAwsService.CLOUDWATCH_LOGS,
        )
