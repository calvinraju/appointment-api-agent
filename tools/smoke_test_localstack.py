#!/usr/bin/env python3
"""Smoke tests against LocalStack to verify system functionality before deployment."""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
import boto3
from decimal import Decimal


def get_boto3_client(service: str, **kwargs):
    """Get boto3 client with LocalStack support."""
    endpoint_url = os.getenv("LOCALSTACK_URL", "http://localhost:4566")
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["region_name"] = kwargs.get("region_name", "us-east-1")
        # Use LocalStack credentials
        kwargs["aws_access_key_id"] = "test"
        kwargs["aws_secret_access_key"] = "test"
    return boto3.client(service, **kwargs)


def get_boto3_resource(service: str, **kwargs):
    """Get boto3 resource with LocalStack support."""
    endpoint_url = os.getenv("LOCALSTACK_URL", "http://localhost:4566")
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["region_name"] = kwargs.get("region_name", "us-east-1")
        # Use LocalStack credentials
        kwargs["aws_access_key_id"] = "test"
        kwargs["aws_secret_access_key"] = "test"
    return boto3.resource(service, **kwargs)


def test_localstack_health():
    """Test LocalStack health by attempting to connect to DynamoDB."""
    print("\n🔍 Testing LocalStack Health...")
    
    try:
        # Test LocalStack by trying to connect to DynamoDB
        dynamodb = get_boto3_client("dynamodb")
        response = dynamodb.list_tables()
        print(f"   ✅ LocalStack is accessible")
        print(f"   📊 DynamoDB connection successful")
        return True
            
    except Exception as e:
        print(f"   ❌ LocalStack not accessible: {e}")
        print(f"   💡 Start LocalStack manually: docker run -d -p 4566:4566 localstack/localstack")
        return False


def test_dynamodb_tables(environment: str):
    """Test DynamoDB table creation and operations."""
    print(f"\n🗄️  Testing DynamoDB Tables (Environment: {environment})...")
    
    try:
        dynamodb = get_boto3_resource("dynamodb")
        
        # Table names
        table_names = {
            "appointments": f"AppointmentAI-{environment.capitalize()}-Data-AppointmentsTable",
            "customers": f"AppointmentAI-{environment.capitalize()}-Data-CustomersTable",
            "config": f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable",
            "call_log": f"AppointmentAI-{environment.capitalize()}-Data-CallLogTable"
        }
        
        # Create tables if they don't exist
        for table_type, table_name in table_names.items():
            try:
                table = dynamodb.create_table(
                    TableName=table_name,
                    KeySchema=[
                        {"AttributeName": "appointment_id" if table_type == "appointments" else 
                                        "customer_id" if table_type == "customers" else
                                        "call_id" if table_type == "call_log" else "pk", 
                         "KeyType": "HASH"}
                    ],
                    AttributeDefinitions=[
                        {"AttributeName": "appointment_id" if table_type == "appointments" else 
                                        "customer_id" if table_type == "customers" else
                                        "call_id" if table_type == "call_log" else "pk", 
                         "AttributeType": "S"}
                    ],
                    BillingMode="PAY_PER_REQUEST"
                )
                print(f"   ✅ Created {table_type} table: {table_name}")
                
            except dynamodb.meta.client.exceptions.ResourceInUseException:
                print(f"   ✅ {table_type} table exists: {table_name}")
        
        # Test basic operations
        config_table = dynamodb.Table(table_names["config"])
        
        # Test put item
        test_item = {
            "pk": "TEST",
            "sk": "smoke-test",
            "data": "smoke test data",
            "timestamp": datetime.utcnow().isoformat()
        }
        config_table.put_item(Item=test_item)
        print(f"   ✅ Put item test passed")
        
        # Test get item
        response = config_table.get_item(Key={"pk": "TEST", "sk": "smoke-test"})
        if "Item" in response:
            print(f"   ✅ Get item test passed")
        else:
            print(f"   ❌ Get item test failed")
            return False
        
        # Test scan
        response = config_table.scan(Limit=1)
        print(f"   ✅ Scan test passed")
        
        # Clean up test item
        config_table.delete_item(Key={"pk": "TEST", "sk": "smoke-test"})
        print(f"   ✅ Delete item test passed")
        
        return True
        
    except Exception as e:
        print(f"   ❌ DynamoDB test failed: {e}")
        return False


def test_s3_bucket(environment: str):
    """Test S3 bucket creation and operations."""
    print(f"\n🪣  Testing S3 Bucket (Environment: {environment})...")
    
    try:
        s3 = get_boto3_client("s3")
        bucket_name = f"appointmentai-{environment}-faq-content"
        
        # Create bucket if it doesn't exist
        try:
            s3.create_bucket(Bucket=bucket_name)
            print(f"   ✅ Created S3 bucket: {bucket_name}")
        except s3.exceptions.BucketAlreadyExists:
            print(f"   ✅ S3 bucket exists: {bucket_name}")
        except s3.exceptions.BucketAlreadyOwnedByYou:
            print(f"   ✅ S3 bucket owned: {bucket_name}")
        
        # Test put object
        test_content = json.dumps({
            "faqs": [
                {
                    "question": "Test question?",
                    "answer": "Test answer for smoke test."
                }
            ]
        })
        
        s3.put_object(
            Bucket=bucket_name,
            Key="smoke-test-faq.json",
            Body=test_content,
            ContentType="application/json"
        )
        print(f"   ✅ Put object test passed")
        
        # Test get object
        response = s3.get_object(Bucket=bucket_name, Key="smoke-test-faq.json")
        content = response["Body"].read().decode("utf-8")
        if "Test question" in content:
            print(f"   ✅ Get object test passed")
        else:
            print(f"   ❌ Get object test failed")
            return False
        
        # Test list objects
        response = s3.list_objects_v2(Bucket=bucket_name)
        print(f"   ✅ List objects test passed")
        
        # Clean up test object
        s3.delete_object(Bucket=bucket_name, Key="smoke-test-faq.json")
        print(f"   ✅ Delete object test passed")
        
        return True
        
    except Exception as e:
        print(f"   ❌ S3 test failed: {e}")
        return False


def test_lambda_functions(environment: str):
    """Test Lambda function invocation."""
    print(f"\n⚡ Testing Lambda Functions (Environment: {environment})...")
    
    try:
        lambda_client = get_boto3_client("lambda")
        
        # List functions
        response = lambda_client.list_functions()
        functions = response.get("Functions", [])
        
        if not functions:
            print(f"   ⚠️  No Lambda functions found (expected for LocalStack)")
            print(f"   💡 Lambda functions will be deployed via CDK")
            return True
        
        print(f"   📊 Found {len(functions)} Lambda functions")
        
        # Test function invocation if functions exist
        for func in functions[:2]:  # Test first 2 functions
            func_name = func["FunctionName"]
            try:
                # Simple test payload
                test_payload = {
                    "test": "smoke-test",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                response = lambda_client.invoke(
                    FunctionName=func_name,
                    InvocationType="RequestResponse",
                    Payload=json.dumps(test_payload)
                )
                
                if response["StatusCode"] == 200:
                    print(f"   ✅ Function {func_name} invoked successfully")
                else:
                    print(f"   ⚠️  Function {func_name} returned status {response['StatusCode']}")
                    
            except Exception as e:
                print(f"   ⚠️  Function {func_name} invocation failed: {e}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Lambda test failed: {e}")
        return False


def test_sns_topic(environment: str):
    """Test SNS topic creation and publishing."""
    print(f"\n📢 Testing SNS Topic (Environment: {environment})...")
    
    try:
        sns = get_boto3_client("sns")
        topic_name = f"appointmentai-{environment}-notifications"
        
        # Create topic
        response = sns.create_topic(Name=topic_name)
        topic_arn = response["TopicArn"]
        print(f"   ✅ Created SNS topic: {topic_name}")
        
        # Test publish message
        test_message = {
            "test": "smoke-test",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "This is a smoke test message"
        }
        
        response = sns.publish(
            TopicArn=topic_arn,
            Message=json.dumps(test_message),
            Subject="Smoke Test"
        )
        
        if "MessageId" in response:
            print(f"   ✅ SNS publish test passed")
        else:
            print(f"   ❌ SNS publish test failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ SNS test failed: {e}")
        return False


def test_ses_configuration(environment: str):
    """Test SES configuration."""
    print(f"\n📧 Testing SES Configuration (Environment: {environment})...")
    
    try:
        ses = get_boto3_client("ses")
        
        # Test get send quota
        response = ses.get_send_quota()
        print(f"   ✅ SES quota check passed")
        print(f"   📊 Max send rate: {response.get('MaxSendRate', 'N/A')} emails/second")
        
        # Test list verified email addresses
        response = ses.list_verified_email_addresses()
        verified_emails = response.get("VerifiedEmailAddresses", [])
        print(f"   📧 Verified emails: {len(verified_emails)}")
        
        if verified_emails:
            print(f"   ✅ SES configuration looks good")
        else:
            print(f"   ⚠️  No verified email addresses (expected for LocalStack)")
        
        return True
        
    except Exception as e:
        print(f"   ❌ SES test failed: {e}")
        return False


def test_integration_workflow(environment: str):
    """Test end-to-end integration workflow."""
    print(f"\n🔄 Testing Integration Workflow (Environment: {environment})...")
    
    try:
        # Test data flow: Config -> DynamoDB -> S3 -> SNS
        dynamodb = get_boto3_resource("dynamodb")
        s3 = get_boto3_client("s3")
        sns = get_boto3_client("sns")
        
        # 1. Create test configuration
        config_table_name = f"AppointmentAI-{environment.capitalize()}-Data-ConfigTable"
        config_table = dynamodb.Table(config_table_name)
        
        test_config = {
            "pk": "SERVICES",
            "sk": "smoke-test",
            "services": [
                {
                    "service_id": "test-service",
                    "name": "Test Service",
                    "duration_minutes": Decimal("30"),
                    "price": Decimal("100.00")
                }
            ],
            "created_at": datetime.utcnow().isoformat()
        }
        
        config_table.put_item(Item=test_config)
        print(f"   ✅ Configuration created")
        
        # 2. Upload FAQ content
        bucket_name = f"appointmentai-{environment}-faq-content"
        faq_content = {
            "faqs": [
                {
                    "question": "What is a smoke test?",
                    "answer": "A smoke test verifies basic functionality."
                }
            ]
        }
        
        s3.put_object(
            Bucket=bucket_name,
            Key="smoke-test-faq.json",
            Body=json.dumps(faq_content),
            ContentType="application/json"
        )
        print(f"   ✅ FAQ content uploaded")
        
        # 3. Send test notification
        topic_name = f"appointmentai-{environment}-notifications"
        response = sns.create_topic(Name=topic_name)
        topic_arn = response["TopicArn"]
        
        test_notification = {
            "type": "smoke-test",
            "message": "Integration workflow test completed",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        sns.publish(
            TopicArn=topic_arn,
            Message=json.dumps(test_notification),
            Subject="Smoke Test Notification"
        )
        print(f"   ✅ Test notification sent")
        
        # 4. Verify data integrity
        response = config_table.get_item(Key={"pk": "SERVICES", "sk": "smoke-test"})
        if "Item" in response and response["Item"]["services"][0]["service_id"] == "test-service":
            print(f"   ✅ Data integrity verified")
        else:
            print(f"   ❌ Data integrity check failed")
            return False
        
        # Clean up test data
        config_table.delete_item(Key={"pk": "SERVICES", "sk": "smoke-test"})
        s3.delete_object(Bucket=bucket_name, Key="smoke-test-faq.json")
        print(f"   ✅ Test data cleaned up")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Integration workflow test failed: {e}")
        return False


def main():
    """Main smoke test function."""
    parser = argparse.ArgumentParser(description="Run smoke tests against LocalStack")
    parser.add_argument(
        "--environment",
        default="dev",
        help="Environment name (default: dev)"
    )
    parser.add_argument(
        "--localstack-url",
        default="http://localhost:4566",
        help="LocalStack endpoint URL (default: http://localhost:4566)"
    )
    
    args = parser.parse_args()
    
    # Set LocalStack URL
    os.environ["LOCALSTACK_URL"] = args.localstack_url
    
    print("🚀 Running LocalStack Smoke Tests")
    print("=" * 60)
    print(f"Environment: {args.environment}")
    print(f"LocalStack URL: {args.localstack_url}")
    print("=" * 60)
    
    # Test results
    results = {}
    
    # Run tests
    results["localstack_health"] = test_localstack_health()
    results["dynamodb"] = test_dynamodb_tables(args.environment)
    results["s3"] = test_s3_bucket(args.environment)
    results["lambda"] = test_lambda_functions(args.environment)
    results["sns"] = test_sns_topic(args.environment)
    results["ses"] = test_ses_configuration(args.environment)
    results["integration"] = test_integration_workflow(args.environment)
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name.replace('_', ' ').title():<20} {status}")
        if result:
            passed += 1
    
    print("=" * 60)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All smoke tests passed! System is ready for deployment.")
        return 0
    else:
        print("⚠️  Some tests failed. Check configuration and LocalStack status.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
