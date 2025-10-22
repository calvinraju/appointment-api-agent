# LocalStack Smoke Tests

## Overview

The LocalStack smoke tests verify that all AWS services work correctly against a local LocalStack instance before deployment to real AWS.

## Prerequisites

1. **Docker**: LocalStack runs in a Docker container
2. **LocalStack**: Start LocalStack manually before running tests

## Quick Start

### 1. Start LocalStack

```bash
# Start LocalStack container
docker run -d -p 4566:4566 -p 4571:4571 --name localstack localstack/localstack

# Wait for LocalStack to be ready (about 10-15 seconds)
sleep 15
```

### 2. Run Smoke Tests

```bash
# Run smoke tests
make smoke-test-localstack

# Or run directly
python3 tools/smoke_test_localstack.py --environment dev
```

### 3. Stop LocalStack

```bash
# Stop and remove container
docker stop localstack
docker rm localstack
```

## Test Coverage

The smoke tests verify:

- ✅ **LocalStack Health**: Connection to LocalStack
- ✅ **DynamoDB**: Table creation, CRUD operations
- ✅ **S3**: Bucket creation, object operations
- ✅ **Lambda**: Function listing and invocation
- ✅ **SNS**: Topic creation and message publishing
- ✅ **SES**: Configuration and quota checks
- ✅ **Integration Workflow**: End-to-end data flow

## Test Results

### Success Example
```
🚀 Running LocalStack Smoke Tests
============================================================
Environment: dev
LocalStack URL: http://localhost:4566
============================================================

🔍 Testing LocalStack Health...
   ✅ LocalStack is accessible
   📊 DynamoDB connection successful

🗄️  Testing DynamoDB Tables (Environment: dev)...
   ✅ Created appointments table: AppointmentAI-Dev-Data-AppointmentsTable
   ✅ Created customers table: AppointmentAI-Dev-Data-CustomersTable
   ✅ Created config table: AppointmentAI-Dev-Data-ConfigTable
   ✅ Created call_log table: AppointmentAI-Dev-Data-CallLogTable
   ✅ Put item test passed
   ✅ Get item test passed
   ✅ Scan test passed
   ✅ Delete item test passed

🪣  Testing S3 Bucket (Environment: dev)...
   ✅ Created S3 bucket: appointmentai-dev-faq-content
   ✅ Put object test passed
   ✅ Get object test passed
   ✅ List objects test passed
   ✅ Delete object test passed

⚡ Testing Lambda Functions (Environment: dev)...
   ⚠️  No Lambda functions found (expected for LocalStack)
   💡 Lambda functions will be deployed via CDK

📢 Testing SNS Topic (Environment: dev)...
   ✅ Created SNS topic: appointmentai-dev-notifications
   ✅ SNS publish test passed

📧 Testing SES Configuration (Environment: dev)...
   ✅ SES quota check passed
   📊 Max send rate: 14.0 emails/second
   📧 Verified emails: 0
   ⚠️  No verified email addresses (expected for LocalStack)

🔄 Testing Integration Workflow (Environment: dev)...
   ✅ Configuration created
   ✅ FAQ content uploaded
   ✅ Test notification sent
   ✅ Data integrity verified
   ✅ Test data cleaned up

============================================================
📊 Test Results Summary
============================================================
Localstack Health    ✅ PASS
Dynamodb             ✅ PASS
S3                   ✅ PASS
Lambda               ✅ PASS
Sns                  ✅ PASS
Ses                  ✅ PASS
Integration          ✅ PASS
============================================================
Passed: 7/7
🎉 All smoke tests passed! System is ready for deployment.
```

## Troubleshooting

### LocalStack Not Accessible
```bash
# Check if LocalStack is running
docker ps | grep localstack

# Check LocalStack logs
docker logs localstack

# Restart LocalStack
docker restart localstack
```

### Port Already in Use
```bash
# Find process using port 4566
lsof -i :4566

# Kill the process or use different port
docker run -d -p 4567:4566 --name localstack localstack/localstack
```

### Permission Issues
```bash
# Ensure Docker is running
docker --version

# Check Docker daemon
docker info
```

## Environment Variables

- `LOCALSTACK_URL`: LocalStack endpoint (default: http://localhost:4566)
- `ENVIRONMENT`: Environment name (default: dev)

## Integration with CI/CD

### GitHub Actions
```yaml
- name: Start LocalStack
  run: |
    docker run -d -p 4566:4566 --name localstack localstack/localstack
    sleep 15

- name: Run Smoke Tests
  run: |
    make smoke-test-localstack

- name: Cleanup
  run: |
    docker stop localstack
    docker rm localstack
```

### Local Development
```bash
# Start LocalStack in background
docker run -d -p 4566:4566 --name localstack localstack/localstack

# Run tests
make smoke-test-localstack

# Clean up when done
docker stop localstack && docker rm localstack
```

## Advanced Usage

### Custom LocalStack Configuration
```bash
# Start with specific services
docker run -d -p 4566:4566 \
  -e SERVICES=dynamodb,s3,lambda,sns,ses \
  -e DEBUG=1 \
  --name localstack localstack/localstack
```

### Different Environment
```bash
# Test production environment
python3 tools/smoke_test_localstack.py --environment prod
```

### Custom LocalStack URL
```bash
# Use different port
LOCALSTACK_URL=http://localhost:4567 python3 tools/smoke_test_localstack.py
```

## Benefits

- ✅ **Pre-deployment validation**: Catch issues before AWS deployment
- ✅ **Fast feedback**: Quick test execution
- ✅ **Cost-effective**: No AWS charges for testing
- ✅ **Offline development**: Work without internet
- ✅ **CI/CD integration**: Automated testing pipeline
- ✅ **Real AWS services**: Test actual DynamoDB/S3 operations
