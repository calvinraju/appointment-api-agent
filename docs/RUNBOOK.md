# Operations Runbook

## Overview

This runbook provides operational procedures for the AI Phone Scheduling Agent.

## Emergency Contacts

- **On-Call Engineer**: [Configure in your environment]
- **AWS Account ID**: [Your AWS Account ID]
- **Region**: [Your AWS Region]

## Common Operations

### Deployment

#### Deploy to Dev

```bash
cd infra
cdk deploy --context environment=dev
```

#### Deploy to Production

```bash
# Review changes first
cdk diff --context environment=prod

# Deploy with approval
cdk deploy --context environment=prod
```

#### Rollback

```bash
# List CloudFormation stacks
aws cloudformation list-stacks --region YOUR_REGION

# Delete failed stack
aws cloudformation delete-stack --stack-name AppointmentAI-Prod-Compute

# Re-deploy previous version
git checkout <previous-version-tag>
cdk deploy
```

### Configuration Updates

#### Update Business Hours

```bash
# Edit configuration
python tools/update_config.py --business-id default --type hours --file config/hours.json

# Verify
python tools/verify_config.py
```

#### Add New Service

```bash
python tools/add_service.py \
  --name "Deep Cleaning" \
  --duration 120 \
  --buffer 15 \
  --price 150
```

#### Update FAQ Content

```bash
# Upload new FAQ document
aws s3 cp docs/faq-updates.md s3://<faq-bucket>/faq/

# Verify
aws s3 ls s3://<faq-bucket>/faq/
```

### Secrets Rotation

#### Rotate Google Calendar Credentials

```bash
# Update secret
aws secretsmanager update-secret \
  --secret-id GoogleCalendarSecret \
  --secret-string file://new-credentials.json

# Restart affected Lambdas (optional, will pick up on next invocation)
```

#### Rotate SES Credentials

```bash
aws secretsmanager rotate-secret \
  --secret-id NotificationSecret \
  --rotation-lambda-arn <rotation-lambda-arn>
```

## Monitoring & Alerts

### CloudWatch Dashboard

URL: https://console.aws.amazon.com/cloudwatch/home?region=YOUR_REGION#dashboards:name=AppointmentAI-Dashboard

### Key Metrics to Watch

1. **Lambda Errors**: Should be < 1% of invocations
2. **Lex Missed Utterances**: Should be < 5%
3. **Connect Call Success Rate**: Should be > 90%
4. **DynamoDB Throttles**: Should be 0
5. **Appointment Booking Rate**: Track daily

### Alarm Response

#### Lambda Error Alarm

**Symptom**: Lambda function errors > 5 in 5 minutes

**Investigation**:
1. Check CloudWatch Logs
   ```bash
   aws logs tail /aws/lambda/<function-name> --follow
   ```

2. Identify error pattern
3. Check recent deployments

**Resolution**:
- If code bug: Rollback deployment
- If AWS service issue: Check AWS Health Dashboard
- If timeout: Increase Lambda timeout or optimize code

#### DynamoDB Throttle Alarm

**Symptom**: Read/Write throttles on DynamoDB

**Investigation**:
1. Check table metrics in console
2. Identify hot partition keys
3. Review access patterns

**Resolution**:
- Switch to on-demand billing (if using provisioned)
- Optimize queries to avoid scans
- Add caching layer (ElastiCache)

#### Lex Low Confidence

**Symptom**: Frequent handoffs to human agents

**Investigation**:
1. Review CloudWatch Logs for utterances
2. Check Lex conversation logs
3. Identify patterns in missed intents

**Resolution**:
1. Add sample utterances to Lex
2. Adjust NLU confidence threshold
3. Improve slot elicitation prompts

### Budget Overrun

**Symptom**: Budget alert triggered (>80% of $100/month)

**Investigation**:
1. Check AWS Cost Explorer
2. Identify top cost drivers
3. Look for anomalies

**Common Causes**:
- Increased call volume
- NAT Gateway data transfer
- Bedrock API calls
- Lambda memory/duration

**Resolution**:
- Add VPC endpoints to reduce NAT costs
- Optimize Lambda memory settings
- Review and optimize Bedrock prompts
- Implement caching for FAQ responses

## Incident Response

### Severity Levels

**P1 (Critical)**: System completely unavailable
- Response: Immediate
- Notification: All stakeholders
- Goal: Restore service within 1 hour

**P2 (High)**: Degraded performance or partial outage
- Response: Within 30 minutes
- Goal: Restore within 4 hours

**P3 (Medium)**: Minor issues, workarounds available
- Response: Within 2 hours
- Goal: Fix within 24 hours

**P4 (Low)**: Cosmetic or enhancement requests
- Response: Within 1 business day

### Incident Checklist

1. **Assess Impact**
   - How many users affected?
   - What functionality is impacted?
   - Is there a workaround?

2. **Communicate**
   - Notify stakeholders
   - Post status updates
   - Set expectations

3. **Investigate**
   - Check recent deployments
   - Review CloudWatch logs
   - Check AWS Service Health

4. **Mitigate**
   - Implement quick fix or rollback
   - Monitor for stability

5. **Document**
   - Record timeline
   - Root cause analysis
   - Action items for prevention

### Common Incidents

#### "Lex Bot Not Responding"

**Symptoms**: Calls not reaching Lex bot, timeout errors

**Checks**:
1. Verify Lex bot status
   ```bash
   aws lexv2-models describe-bot --bot-id <bot-id>
   ```

2. Check Lambda function logs
3. Verify Connect-Lex integration

**Resolution**:
- Re-deploy Lex bot if needed
- Verify IAM permissions
- Check Connect contact flow configuration

#### "No Appointments Available"

**Symptoms**: System reports no available slots despite open hours

**Checks**:
1. Verify business hours configuration
2. Check for calendar sync issues
3. Review appointment data in DynamoDB

**Resolution**:
```bash
# Check config
aws dynamodb get-item \
  --table-name <config-table> \
  --key '{"pk": {"S": "BUS#default"}, "sk": {"S": "TYPE#hours"}}'

# Verify service definitions
python tools/verify_config.py --verbose
```

#### "Reminders Not Sending"

**Symptoms**: Customers not receiving SMS/email reminders

**Checks**:
1. Check EventBridge Scheduler rules
2. Verify SNS/SES permissions
3. Review send_reminder Lambda logs

**Resolution**:
```bash
# Check scheduled reminders
aws scheduler list-schedules --group-name appointment-reminders

# Test reminder Lambda directly
aws lambda invoke \
  --function-name SendReminder \
  --payload file://test-event.json \
  response.json
```

## Maintenance Tasks

### Daily

- Review CloudWatch dashboard
- Check alarm status
- Monitor call volume and success rate

### Weekly

- Review Lambda error logs
- Analyze Lex missed utterances
- Check cost trends

### Monthly

- Update FAQ content
- Review and optimize costs
- Update dependencies
- Review security patches

### Quarterly

- Rotate secrets
- Review and update documentation
- Disaster recovery drill
- Capacity planning review

### Annually

- Lambda runtime updates
- Architecture review
- Security audit
- Business continuity test

## Backup & Restore

### DynamoDB Backup

```bash
# On-demand backup
aws dynamodb create-backup \
  --table-name AppointmentsTable \
  --backup-name appointments-$(date +%Y%m%d)

# Restore from backup
aws dynamodb restore-table-from-backup \
  --target-table-name AppointmentsTable-Restored \
  --backup-arn <backup-arn>
```

### S3 Backup (FAQ Content)

```bash
# Versioning is enabled, restore previous version
aws s3api list-object-versions \
  --bucket <faq-bucket> \
  --prefix faq/

aws s3api get-object \
  --bucket <faq-bucket> \
  --key faq/content.md \
  --version-id <version-id> \
  restored-content.md
```

## Disaster Recovery

### RTO (Recovery Time Objective): 4 hours
### RPO (Recovery Point Objective): 1 hour

### DR Procedure

1. **Assess Scope**
   - Identify affected regions/services
   - Determine if full rebuild needed

2. **Deploy to Secondary Region**
   ```bash
   cd infra
   cdk deploy --context region=YOUR_SECONDARY_REGION
   ```

3. **Restore Data**
   - Use point-in-time recovery for DynamoDB
   - Restore S3 content from versioning

4. **Update DNS/Phone Numbers**
   - Update Amazon Connect phone routing
   - Update any external integrations

5. **Verify Functionality**
   - Run smoke tests
   - Make test calls
   - Verify data integrity

## Performance Tuning

### Lambda Optimization

```bash
# Analyze Lambda performance
aws lambda get-function-concurrency --function-name <name>

# Increase provisioned concurrency if needed
aws lambda put-provisioned-concurrency-config \
  --function-name <name> \
  --qualified-arn <version-arn> \
  --provisioned-concurrent-executions 10
```

### DynamoDB Optimization

- Monitor hot partitions
- Use composite sort keys for better distribution
- Implement caching for frequently accessed data
- Consider DynamoDB Accelerator (DAX) for high-traffic scenarios

## Security Operations

### Access Review

```bash
# List IAM roles
aws iam list-roles --query 'Roles[?contains(RoleName, `AppointmentAI`)].RoleName'

# Review role policies
aws iam list-attached-role-policies --role-name <role-name>
```

### Audit Log Review

```bash
# Query CloudTrail
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceType,AttributeValue=AWS::Lambda::Function \
  --max-results 50
```

### PII Leak Detection

- Review CloudWatch Logs Insights queries
- Check call transcripts for unredacted PII
- Verify PII scrubbing is working

## Contact Information

### AWS Support

- Support Plan: [Business/Enterprise]
- Support Case URL: https://console.aws.amazon.com/support/home

### Escalation Path

1. On-call engineer
2. Engineering manager
3. Director of Engineering
4. AWS TAM (for AWS-specific issues)


