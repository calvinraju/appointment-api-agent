# Deployment Guide

## Pre-Deployment Checklist

✅ AWS Account: 665815315918  
✅ Region: us-east-1  
✅ AWS CLI configured  
✅ Python 3.12+ installed  
✅ Node.js 18+ installed  

## Step-by-Step Deployment

### 1. Install Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install CDK globally (if not already installed)
npm install -g aws-cdk
```

### 2. Bootstrap CDK (First Time Only)

```bash
make bootstrap
```

This creates the necessary CDK resources in your AWS account.

### 3. Deploy Infrastructure

```bash
make deploy
```

This will deploy all stacks:
- **Networking**: VPC, subnets, NAT gateways, VPC endpoints
- **Data**: DynamoDB tables, S3 buckets, KMS keys, Secrets Manager
- **Compute**: Lambda functions for all business logic
- **Notification**: SNS, SES, EventBridge Scheduler
- **Lex**: Lex V2 bot with intents and slots
- **Connect**: Amazon Connect instance
- **Monitoring**: CloudWatch dashboards, alarms, budgets

**Expected Duration**: 15-20 minutes

### 4. Post-Deployment Configuration

#### A. Claim Phone Number in Amazon Connect

1. Open AWS Console → Amazon Connect
2. Navigate to your instance (look for "appointment-ai-dev")
3. Go to **Channels** → **Phone Numbers**
4. Click **Claim a number**
5. Select country and number type (DID/Toll-free)
6. Claim the number
7. Assign it to the contact flow

#### B. Verify SES Email

```bash
aws ses verify-email-identity \
  --email-address noreply@yourdomain.com \
  --region us-east-1
```

Check your email and click the verification link.

#### C. Seed Configuration

```bash
# Upload example services and hours
make seed-config

# Upload FAQ content
make seed-faq
```

#### D. Configure Lex Bot Integration

1. Open Amazon Connect Console
2. Go to **Contact Flows**
3. Create or update contact flow to use Lex bot
4. Test the integration

### 5. Verify Deployment

```bash
make smoke-test
```

This runs smoke tests to verify:
- DynamoDB access ✓
- S3 bucket access ✓
- Lambda invocations ✓
- Lex bot status ✓
- Connect instance ✓

### 6. Test the System

#### Option A: Test Call

1. Call your Amazon Connect phone number
2. Say: "I'd like to schedule an appointment"
3. Follow the voice prompts
4. Verify booking is created in DynamoDB

#### Option B: Test Lambda Directly

```bash
# Set environment variables
export APPOINTMENTS_TABLE=AppointmentAI-Dev-Data-AppointmentsTable...
export CONFIG_TABLE=AppointmentAI-Dev-Data-ConfigTable...

# Invoke check_availability
aws lambda invoke \
  --function-name AppointmentAI-Dev-Compute-CheckAvailability \
  --payload '{"sessionState":{"intent":{"slots":{}}}}' \
  response.json

cat response.json
```

### 7. Customize Configuration

Edit services in DynamoDB or use tools:

```bash
# Add a new service
python tools/add_service.py \
  --service-id "new-service" \
  --name "New Service" \
  --duration 45

# Update business hours
python tools/update_hours.py --file config/example-hours.json
```

See [docs/CONFIG_GUIDE.md](docs/CONFIG_GUIDE.md) for full configuration options.

### 8. Set Up Monitoring

```bash
# Open CloudWatch Dashboard
make open-dashboard
```

Configure SNS subscriptions for alarms:

```bash
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:665815315918:AppointmentAI-Dev-Monitoring-AlarmTopic \
  --protocol email \
  --notification-endpoint ops@yourdomain.com
```

## Production Deployment

### 1. Update Environment

```bash
# Deploy to production
cdk deploy --context environment=prod
```

### 2. Additional Production Steps

- [ ] Configure custom domain for Connect
- [ ] Set up multi-region failover (optional)
- [ ] Configure advanced monitoring and alerting
- [ ] Set up log aggregation
- [ ] Configure backup schedules
- [ ] Perform load testing
- [ ] Create disaster recovery plan
- [ ] Security audit and penetration testing

### 3. Production Checklist

- [ ] All secrets rotated
- [ ] MFA enabled on all AWS accounts
- [ ] Budget alerts configured
- [ ] Incident response plan documented
- [ ] On-call rotation established
- [ ] Runbook reviewed and tested

## Troubleshooting

### Lambda Deployment Fails

**Issue**: Lambda functions exceed size limits

**Solution**: CDK packages all code together. Consider:
- Using Lambda layers for common dependencies
- Excluding unnecessary files from packaging
- Using Docker-based Lambda functions

### Lex Bot Not Responding

**Issue**: Lex bot doesn't understand utterances

**Solution**:
- Check CloudWatch Logs for Lex
- Review sample utterances
- Lower confidence threshold (default: 0.4)
- Add more training phrases

### No Available Slots

**Issue**: System reports no availability despite open hours

**Solution**:
- Verify business hours in DynamoDB Config table
- Check timezone configuration
- Ensure services are marked as `active: true`
- Review appointment data for conflicts

### Reminders Not Sending

**Issue**: Customers don't receive SMS/email reminders

**Solution**:
- Verify SES email is verified
- Check SNS SMS spending limits in AWS Console
- Review Lambda logs for send_reminder function
- Ensure EventBridge Scheduler rules are created

## Cost Optimization

### Current Estimated Costs (Monthly)

- Amazon Connect: ~$54 (3000 minutes)
- Lex V2: ~$7.50 (10K requests)
- Lambda: ~$2 (10K invocations)
- DynamoDB: ~$5 (on-demand, light traffic)
- Bedrock: ~$3 (FAQ queries)
- Other (NAT, VPC endpoints): ~$30

**Total**: ~$100/month for moderate usage

### Optimization Tips

1. **Use VPC Endpoints**: Reduces NAT gateway costs
2. **DynamoDB TTL**: Auto-delete old logs
3. **S3 Lifecycle**: Archive old call recordings
4. **Lambda Memory**: Right-size memory settings
5. **Reserved Capacity**: For predictable workloads

## Rollback Procedure

If deployment fails or issues occur:

```bash
# Rollback to previous version
cd infra
cdk destroy --context environment=dev

# Re-deploy previous version
git checkout <previous-version-tag>
cdk deploy --context environment=dev
```

## Next Steps

1. **Customize Content**: Update FAQ content with your business info
2. **Test Thoroughly**: Make test calls and verify all flows
3. **Configure Monitoring**: Set up alerts for your team
4. **Train Staff**: Ensure team knows how to handle handoffs
5. **Monitor Metrics**: Watch CloudWatch dashboard for patterns
6. **Iterate**: Improve based on customer feedback

## Support

- **Documentation**: [docs/README.md](docs/README.md)
- **Troubleshooting**: [docs/RUNBOOK.md](docs/RUNBOOK.md)
- **Configuration**: [docs/CONFIG_GUIDE.md](docs/CONFIG_GUIDE.md)
- **Security**: [docs/SECURITY.md](docs/SECURITY.md)

## Additional Resources

- [AWS Connect Documentation](https://docs.aws.amazon.com/connect/)
- [Lex V2 Developer Guide](https://docs.aws.amazon.com/lexv2/)
- [Bedrock User Guide](https://docs.aws.amazon.com/bedrock/)
- [CDK Python Reference](https://docs.aws.amazon.com/cdk/api/v2/python/)

---

**Deployment Complete!** 🎉

Your AI phone scheduling agent is now ready to take calls and book appointments.


