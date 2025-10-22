# LocalStack Development Guide

## Overview

This project supports LocalStack for local development and testing. LocalStack provides a local AWS cloud stack that runs in a single container.

## Setup

### 1. Install LocalStack

```bash
# Using pip
pip install localstack

# Or using Docker (recommended)
docker run --rm -it -p 4566:4566 -p 4571:4571 localstack/localstack
```

### 2. Start LocalStack

```bash
# Start LocalStack
localstack start

# Or with Docker
docker run -d -p 4566:4566 -p 4571:4571 --name localstack localstack/localstack
```

### 3. Configure Environment

Set the LocalStack endpoint:

```bash
export LOCALSTACK_URL=http://localhost:4566
```

Or add to your `.env` file:

```bash
LOCALSTACK_URL=http://localhost:4566
```

## Usage

### Running Tools with LocalStack

All tools automatically detect the `LOCALSTACK_URL` environment variable:

```bash
# Set LocalStack endpoint
export LOCALSTACK_URL=http://localhost:4566

# Run seeders
make seed-config
make seed-faq

# Run smoke tests
make smoke-test

# Run migration tools
python3 tools/migrate_config.py --from v1 --to v2
```

### Supported Services

LocalStack supports the following AWS services used by this project:

- ✅ **DynamoDB**: Tables, items, queries
- ✅ **S3**: Buckets, objects, uploads
- ✅ **Lambda**: Function invocation (limited)
- ✅ **SNS**: Topic creation, publishing
- ✅ **SES**: Email sending (mocked)
- ⚠️ **Amazon Connect**: Not supported
- ⚠️ **Lex V2**: Not supported
- ⚠️ **Bedrock**: Not supported

### Limitations

**Not Supported in LocalStack:**
- Amazon Connect (phone system)
- Lex V2 (NLU bot)
- Bedrock (AI models)
- CloudWatch (monitoring)
- EventBridge Scheduler

**Workarounds:**
- Use AWS Console for Connect/Lex testing
- Mock Bedrock responses in tests
- Use CloudWatch logs for monitoring

## Development Workflow

### 1. Local Development

```bash
# Start LocalStack
localstack start

# Set environment
export LOCALSTACK_URL=http://localhost:4566

# Create tables manually (LocalStack doesn't support CDK)
aws dynamodb create-table \
  --table-name AppointmentAI-Dev-Data-ConfigTable \
  --attribute-definitions \
    AttributeName=pk,AttributeType=S \
    AttributeName=sk,AttributeType=S \
  --key-schema \
    AttributeName=pk,KeyType=HASH \
    AttributeName=sk,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST \
  --endpoint-url http://localhost:4566

# Seed data
make seed-config
make seed-faq

# Test
make smoke-test
```

### 2. Testing Lambda Functions

```bash
# Test individual functions
python3 -c "
import os
os.environ['LOCALSTACK_URL'] = 'http://localhost:4566'
os.environ['APPOINTMENTS_TABLE'] = 'AppointmentAI-Dev-Data-AppointmentsTable'
from services.check_availability.handler import lambda_handler
print(lambda_handler({}, None))
"
```

### 3. Integration Testing

```bash
# Run full test suite with LocalStack
export LOCALSTACK_URL=http://localhost:4566
pytest tests/ -v
```

## LocalStack Configuration

### Services Configuration

LocalStack can be configured via environment variables:

```bash
# Enable specific services
SERVICES=dynamodb,s3,lambda,sns,ses

# Set data directory
DATA_DIR=/tmp/localstack/data

# Enable debug logging
DEBUG=1
```

### Docker Compose

Create `docker-compose.yml` for easy setup:

```yaml
version: '3.8'
services:
  localstack:
    container_name: localstack
    image: localstack/localstack:latest
    ports:
      - "4566:4566"
      - "4571:4571"
    environment:
      - SERVICES=dynamodb,s3,lambda,sns,ses
      - DEBUG=1
      - DATA_DIR=/tmp/localstack/data
    volumes:
      - "/var/run/docker.sock:/var/run/docker.sock"
      - "/tmp/localstack:/tmp/localstack"
```

## Troubleshooting

### Common Issues

**1. Connection Refused**
```bash
# Check if LocalStack is running
curl http://localhost:4566/health

# Restart LocalStack
localstack stop
localstack start
```

**2. Table Not Found**
```bash
# List tables
aws dynamodb list-tables --endpoint-url http://localhost:4566

# Create missing tables
aws dynamodb create-table --table-name MyTable --endpoint-url http://localhost:4566
```

**3. Lambda Invocation Fails**
```bash
# Check Lambda functions
aws lambda list-functions --endpoint-url http://localhost:4566

# Note: Lambda support in LocalStack is limited
```

### Debug Mode

Enable debug logging:

```bash
export DEBUG=1
export LOCALSTACK_URL=http://localhost:4566
make seed-config
```

### Reset LocalStack

```bash
# Stop and remove all data
localstack stop
rm -rf /tmp/localstack

# Restart
localstack start
```

## Best Practices

### 1. Environment Isolation

Use different LocalStack instances for different environments:

```bash
# Development
export LOCALSTACK_URL=http://localhost:4566

# Testing
export LOCALSTACK_URL=http://localhost:4567
```

### 2. Data Persistence

Mount LocalStack data directory for persistence:

```bash
docker run -v /tmp/localstack:/tmp/localstack localstack/localstack
```

### 3. CI/CD Integration

Use LocalStack in GitHub Actions:

```yaml
- name: Start LocalStack
  run: |
    docker run -d -p 4566:4566 --name localstack localstack/localstack
    sleep 10

- name: Run Tests
  run: |
    export LOCALSTACK_URL=http://localhost:4566
    make test
```

## Resources

- [LocalStack Documentation](https://docs.localstack.cloud/)
- [LocalStack GitHub](https://github.com/localstack/localstack)
- [AWS CLI with LocalStack](https://docs.localstack.cloud/user-guide/integrations/aws-cli/)

## Support

For LocalStack-specific issues:
- Check LocalStack logs: `localstack logs`
- Review [LocalStack troubleshooting guide](https://docs.localstack.cloud/user-guide/troubleshooting/)
- Open issue in [LocalStack repository](https://github.com/localstack/localstack/issues)
