#!/usr/bin/env python3
"""Upload FAQ content to S3 for RAG retrieval."""

import argparse
import os
import sys
from pathlib import Path
import boto3


def seed_faq(environment: str = "dev") -> None:
    """Upload FAQ content to S3."""

    # Support LocalStack for local development
    endpoint_url = os.getenv("LOCALSTACK_URL")
    if endpoint_url:
        print(f"Using LocalStack endpoint: {endpoint_url}")
        s3 = boto3.client("s3", region_name="us-east-1", endpoint_url=endpoint_url)
        cloudformation = boto3.client("cloudformation", region_name="us-east-1", endpoint_url=endpoint_url)
    else:
        s3 = boto3.client("s3")
        cloudformation = boto3.client("cloudformation")

    # Get actual bucket name from CloudFormation stack outputs
    stack_name = f"AppointmentAI-{environment.capitalize()}-Data"
    try:
        response = cloudformation.describe_stacks(StackName=stack_name)
        outputs = response["Stacks"][0]["Outputs"]
        
        # Find the FAQ bucket output
        bucket_name = None
        for output in outputs:
            if "FAQContentBucket" in output["OutputKey"]:
                bucket_value = output["OutputValue"]
                # Extract bucket name from ARN if it's an ARN
                if bucket_value.startswith("arn:aws:s3:::"):
                    bucket_name = bucket_value.replace("arn:aws:s3:::", "")
                else:
                    bucket_name = bucket_value
                break
        
        if not bucket_name:
            raise ValueError(f"FAQ bucket not found in stack outputs")
            
        print(f"Found FAQ bucket: {bucket_name}")
        
    except Exception as e:
        print(f"✗ Error getting bucket name from stack: {e}")
        print(f"Falling back to hardcoded bucket name pattern...")
        bucket_name = f"appointmentai-{environment}-data-faqcontentbucket"

    # FAQ content file
    faq_file = Path("docs/FAQ_CONTENT.md")

    if not faq_file.exists():
        print(f"✗ FAQ file not found: {faq_file}")
        sys.exit(1)

    try:
        print(f"Uploading FAQ content to S3...")

        with open(faq_file, "r") as f:
            content = f.read()

        s3.put_object(
            Bucket=bucket_name,
            Key="faq/general.md",
            Body=content.encode("utf-8"),
            ContentType="text/markdown",
            ServerSideEncryption="aws:kms",
        )

        print(f"✓ Uploaded {faq_file} to s3://{bucket_name}/faq/general.md")

        print("\n✓ FAQ seeding complete!")
        print("\nNext steps:")
        print("1. Test FAQ by calling the system")
        print("2. Ask: 'What are your hours?'")
        print("3. Update FAQ content in docs/FAQ_CONTENT.md")
        print("4. Re-run this script to update S3")

    except Exception as e:
        print(f"✗ Error uploading FAQ content: {e}")
        print(f"\nNote: Make sure the bucket exists and you have permission to upload")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload FAQ content to S3")
    parser.add_argument(
        "--environment",
        default="dev",
        choices=["dev", "prod"],
        help="Environment (default: dev)",
    )

    args = parser.parse_args()
    seed_faq(args.environment)


if __name__ == "__main__":
    main()
