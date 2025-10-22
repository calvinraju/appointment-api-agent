# Deployment Guide

## Overview

This guide explains how to deploy the AI Phone Scheduling Agent to AWS with proper configuration and security.

## Prerequisites

1. **AWS Account**: You need an active AWS account
2. **AWS CLI**: Configured with appropriate permissions
3. **Python 3.11+**: For Lambda functions and CDK
4. **Node.js 18+**: For AWS CDK
5. **Docker**: For Lambda bundling (optional but recommended)

## Initial Setup

### 1. Configure Environment Variables

Copy the environment template and fill in your values:

```bash
cp env.template .env
```

Edit `.env` with your actual values:

```bash
# Required: Your AWS Account ID (12-digit number)
AWS_ACCOUNT_ID=123456789012

# Required: Your preferred AWS region
AWS_REGION=us-east-1

# Optional: Environment name
ENVIRONMENT=dev

# Optional: Business configuration
BUSINESS_NAME=Your Business Name
SECURITY_CONTACT=security@yourcompany.com
SUPPORT_CONTACT=support@yourcompany.com
```

### 2. Install Dependencies

```bash
make install
```

### 3. Bootstrap CDK (First Time Only)

```bash
make bootstrap
```

This sets up the CDK toolkit in your AWS account.

## Deployment

### Deploy All Stacks

```bash
make deploy
```

This deploys all infrastructure components:
- Networking (VPC, subnets, NAT gateways)
- Data (DynamoDB, S3, Secrets Manager)
- Compute (Lambda functions)
- Lex (NLU bot)
- Connect (Phone system)
- Notifications (SNS, SES)
- Monitoring (CloudWatch, alarms)

### Deploy Individual Stacks

```bash
# Deploy only networking
cd infra
cdk deploy AppointmentAI-Dev-Networking -a "python3 app.py"

# Deploy only data
cdk deploy AppointmentAI-Dev-Data -a "python3 app.py"
```

### Environment-Specific Deployment

```bash
# Deploy to production
ENVIRONMENT=prod make deploy

# Deploy to staging
ENVIRONMENT=staging make deploy
```

## Post-Deployment Configuration

### 1. Seed Configuration Data

```bash
make seed-config
```

This populates DynamoDB with:
- Business services
- Operating hours
- Staff configuration
- Routing rules

### 2. Upload FAQ Content

```bash
make seed-faq
```

This uploads FAQ content to S3 for RAG-based responses.

### 3. Configure Amazon Connect

After deployment, you need to manually configure Connect:

1. **Claim Phone Number**:
   - Go to Amazon Connect console
   - Claim a phone number (DID)
   - Note the phone number

2. **Create Contact Flow**:
   - Create a new contact flow
   - Add Lex bot integration
   - Configure handoff logic

3. **Assign Phone Number**:
   - Assign the claimed number to your contact flow

### 4. Verify SES Email

```bash
# Verify your sending domain
aws ses verify-domain-identity --domain yourdomain.com

# Verify specific email addresses
aws ses verify-email-identity --email-address noreply@yourdomain.com
```

## Testing

### Run Smoke Tests

```bash
make smoke-test
```

This tests:
- Lambda function connectivity
- DynamoDB table access
- S3 bucket access
- SNS topic creation

### Test with LocalStack

```bash
# Start LocalStack
docker run -d -p 4566:4566 --name localstack localstack/localstack

# Run tests
make smoke-test-localstack
```

## Monitoring

### CloudWatch Dashboard

```bash
make open-dashboard
```

Or visit: https://console.aws.amazon.com/cloudwatch/home?region=YOUR_REGION#dashboards

### Key Metrics to Monitor

- Lambda invocations and errors
- DynamoDB read/write capacity
- Connect call volume
- Lex confidence scores
- Appointment booking success rate

## Security Configuration

### 1. IAM Permissions

The deployment creates least-privilege IAM roles. Review and adjust as needed:

```bash
# List created roles
aws iam list-roles --query 'Roles[?contains(RoleName, `AppointmentAI`)].RoleName'
```

### 2. Secrets Management

All sensitive data is stored in AWS Secrets Manager:

```bash
# List secrets
aws secretsmanager list-secrets --query 'SecretList[?contains(Name, `AppointmentAI`)].Name'
```

### 3. Encryption

All data is encrypted at rest using KMS:

```bash
# List KMS keys
aws kms list-keys --query 'Keys[?contains(Description, `AppointmentAI`)].KeyId'
```

## Cost Management

### Estimated Monthly Costs

| Component | Cost (Low Usage) | Cost (High Usage) |
|-----------|------------------|-------------------|
| Amazon Connect | $0.018/min | $54 (3000 min) |
| Lex V2 | $0.75/1K requests | $7.50 (10K requests) |
| Lambda | $0.20/1M requests | $2 (10K invocations) |
| DynamoDB | On-demand | $5-20 |
| Bedrock | $0.003/1K tokens | $3 (FAQ queries) |
| **Total** | **~$10-20** | **~$70-100** |

### Cost Optimization Tips

1. **Use VPC Endpoints**: Reduce NAT Gateway costs
2. **Configure DynamoDB TTL**: Auto-cleanup old data
3. **Disable Call Recording**: If not needed
4. **Monitor Usage**: Set up budget alerts

## Troubleshooting

### Common Issues

**1. CDK Bootstrap Fails**
```bash
# Check AWS credentials
aws sts get-caller-identity

# Re-run bootstrap
make bootstrap
```

**2. Lambda Timeout**
```bash
# Check VPC connectivity
aws ec2 describe-nat-gateways --region YOUR_REGION

# Check Lambda logs
aws logs tail /aws/lambda/AppointmentAI-Dev-Compute-CheckAvailability --follow
```

**3. DynamoDB Access Denied**
```bash
# Check IAM role permissions
aws iam get-role --role-name AppointmentAI-Dev-Compute-CheckAvailabilityRole
```

**4. Connect Integration Issues**
```bash
# Check Lex bot status
aws lexv2-models describe-bot --bot-id YOUR_BOT_ID

# Check Connect instance
aws connect describe-instance --instance-id YOUR_INSTANCE_ID
```

### Getting Help

1. Check CloudWatch logs
2. Review AWS Service Health Dashboard
3. Consult the [RUNBOOK.md](RUNBOOK.md)
4. Open a GitHub issue

## Cleanup

### Destroy All Resources

```bash
make destroy
```

**Warning**: This will delete all data and resources. Make sure to backup important data first.

### Destroy Individual Stacks

```bash
cd infra
cdk destroy AppointmentAI-Dev-Monitoring -a "python3 app.py"
cdk destroy AppointmentAI-Dev-Connect -a "python3 app.py"
# ... continue for other stacks
```

### Verify Cleanup

```bash
# Check remaining resources
aws cloudformation list-stacks --query 'StackSummaries[?contains(StackName, `AppointmentAI`)].StackName'
```

## Production Considerations

### 1. Multi-Region Deployment

```bash
# Deploy to secondary region
AWS_REGION=us-west-2 make deploy
```

### 2. High Availability

- Use multiple AZs (already configured)
- Enable DynamoDB point-in-time recovery
- Configure cross-region backups

### 3. Security Hardening

- Enable MFA for all IAM users
- Use AWS Organizations SCPs
- Enable CloudTrail
- Regular security audits

### 4. Monitoring & Alerting

- Set up PagerDuty integration
- Configure budget alerts
- Regular log analysis
- Performance monitoring

## Support

For deployment issues:
- Check [RUNBOOK.md](RUNBOOK.md) for troubleshooting
- Review [SECURITY.md](SECURITY.md) for security best practices
- Open a GitHub issue for bugs
- Contact your AWS support team for AWS-specific issues
