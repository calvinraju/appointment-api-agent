# AI Phone Scheduling Agent

Production-ready AI phone agent for appointment scheduling using Amazon Connect, Lex V2, and Bedrock.

## Overview

This system provides a complete AI-powered phone scheduling solution with:

- **Natural Voice Interface**: Amazon Connect + Lex V2 with Polly voice
- **Intelligent Scheduling**: Multi-service, multi-staff appointment management
- **Smart FAQ**: RAG-based knowledge retrieval with Bedrock
- **Automated Reminders**: SMS and Email notifications via SNS/SES
- **Human Handoff**: Seamless transfer to live agents on low confidence
- **Enterprise Security**: KMS encryption, PII scrubbing, audit logs

## Architecture

```
Phone Call → Amazon Connect → Lex V2 Bot → Lambda Functions → DynamoDB
                                         ↓
                                    Bedrock (FAQ)
                                         ↓
                           SNS/SES (Reminders) + EventBridge
```

### Key Components

1. **Amazon Connect**: Phone system with contact flows
2. **Lex V2**: Natural language understanding and dialog management
3. **Lambda Functions**: Business logic for scheduling, FAQ, reminders
4. **DynamoDB**: Appointment, customer, and configuration storage
5. **Bedrock**: AI-powered FAQ with strict RAG
6. **SNS/SES**: SMS and email notifications
7. **CloudWatch**: Monitoring, alarms, and dashboards

## Quick Start

### Prerequisites

- AWS Account
- AWS CLI configured
- Python 3.11+
- Node.js 18+ (for CDK)
- Git

### Installation

```bash
# Clone repository
git clone <repo-url>
cd appointment-ai-agent

# Install dependencies
make install

# Bootstrap CDK (first time only)
make bootstrap

# Deploy infrastructure
make deploy
```

### Post-Deployment Steps

1. **Claim Phone Number**
   - Navigate to Amazon Connect console
   - Claim a phone number (DID)
   - Assign to contact flow

2. **Verify SES Email**
   ```bash
   aws ses verify-email-identity --email-address noreply@yourdomain.com
   ```

3. **Seed Configuration**
   ```bash
   make seed-config
   make seed-faq
   ```

4. **Test the System**
   - Call your Connect phone number
   - Try booking an appointment
   - Check CloudWatch logs

## Configuration

### Business Services

Edit services in DynamoDB `Config` table:

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#services",
  "services": [
    {
      "service_id": "consultation",
      "name": "Consultation",
      "duration_minutes": 30,
      "buffer_minutes": 10,
      "active": true,
      "staff_ids": ["staff-1", "staff-2"]
    }
  ]
}
```

See [CONFIG_GUIDE.md](CONFIG_GUIDE.md) for detailed configuration options.

### Business Hours

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#hours",
  "hours": [
    {
      "day_of_week": 1,
      "open_time": "09:00",
      "close_time": "17:00",
      "breaks": [{"start": "12:00", "end": "13:00"}]
    }
  ]
}
```

### FAQ Content

Upload markdown files to S3:

```bash
aws s3 cp faq-content.md s3://<faq-bucket>/faq/
```

## Usage Examples

### Book an Appointment

**Customer**: "I'd like to schedule an appointment"

**Bot**: "What type of service would you like?"

**Customer**: "Consultation"

**Bot**: "What date works for you?"

**Customer**: "Tomorrow"

**Bot**: "I have availability tomorrow. Would 10:00 AM, 2:00 PM, or 4:00 PM work?"

### Cancel an Appointment

**Customer**: "I need to cancel my appointment"

**Bot**: "What phone number is the appointment under?"

**Customer**: "555-1234"

**Bot**: "I found your appointment on Tuesday at 2 PM. Would you like to cancel or reschedule?"

## Testing

### Unit Tests

```bash
make test
```

### Smoke Test

```bash
make smoke-test
```

### Local Lambda Testing

```bash
# Set environment variables
export APPOINTMENTS_TABLE=AppointmentAI-Dev-Data-AppointmentsTable
export CUSTOMERS_TABLE=AppointmentAI-Dev-Data-CustomersTable

# Test check availability
python -c "from services.check_availability.handler import lambda_handler; print(lambda_handler({...}, None))"
```

## Monitoring

### CloudWatch Dashboard

```bash
make open-dashboard
```

Or visit: https://console.aws.amazon.com/cloudwatch/home?region=YOUR_REGION#dashboards:

### Key Metrics

- Lambda Invocations & Errors
- DynamoDB Read/Write Capacity
- Connect Call Volume
- Lex Missed Utterances
- Appointment Booking Success Rate

### Alarms

- Lambda errors > 5 in 5 minutes
- Lambda throttles > 1
- DynamoDB throttles > 10 in 5 minutes
- Budget threshold > 80%

## Troubleshooting

### Common Issues

**Lex not understanding utterances**
- Check NLU confidence threshold (default: 0.4)
- Add more sample utterances
- Review CloudWatch logs for missed utterances

**Lambda timeouts**
- Check VPC NAT gateway connectivity
- Verify VPC endpoints are configured
- Increase Lambda timeout if needed

**No available slots returned**
- Verify business hours configuration
- Check for conflicting appointments
- Review service buffer settings

**Reminders not sending**
- Verify SES email is verified
- Check SNS SMS spending limits
- Review EventBridge Scheduler rules

See [RUNBOOK.md](RUNBOOK.md) for detailed troubleshooting.

## Development

### Project Structure

```
appointment-ai-agent/
├── infra/              # CDK infrastructure code
│   ├── app.py         # CDK app entry point
│   └── stacks/        # CDK stacks
├── services/          # Lambda functions
│   ├── common/        # Shared utilities
│   ├── calendar_providers/  # Calendar abstraction
│   ├── check_availability/
│   ├── book_appointment/
│   ├── cancel_reschedule/
│   ├── faq_rag/
│   ├── send_reminder/
│   └── post_call_processor/
├── agent/             # Lex bot configuration
├── docs/              # Documentation
├── tests/             # Unit & integration tests
└── tools/             # Scripts and utilities
```

### Adding a New Service

1. Edit config in DynamoDB:
   ```bash
   python tools/add_service.py --name "New Service" --duration 45
   ```

2. Update Lex slot values if needed

3. Test availability checking

### Extending Calendar Providers

Implement `CalendarProvider` interface:

```python
from services.calendar_providers.base import CalendarProvider

class MyCalendarProvider(CalendarProvider):
    def get_available_slots(self, ...):
        # Your implementation
        pass
```

## Security

- All data encrypted at rest (KMS)
- PII automatically scrubbed from logs
- Secrets managed via Secrets Manager
- Least-privilege IAM roles
- VPC isolation for Lambda functions
- CloudWatch audit logs

See [SECURITY.md](SECURITY.md) for security best practices.

## Cost Optimization

### Estimated Monthly Costs

- Amazon Connect: $0.018/min (~$54 for 3000 mins)
- Lex V2: $0.75/1000 requests (~$7.50 for 10K requests)
- Lambda: $0.20/1M requests (~$2 for 10K invocations)
- DynamoDB: On-demand (minimal for low traffic)
- Bedrock: $0.003/1K tokens (~$3 for FAQ queries)
- **Total**: ~$70-100/month for moderate usage

### Tips

- Use VPC endpoints to reduce NAT costs
- Configure DynamoDB TTL for log cleanup
- Disable call recording if not needed
- Use reserved capacity for predictable workloads

## Maintenance

### Regular Tasks

- Review CloudWatch logs weekly
- Update FAQ content monthly
- Rotate secrets quarterly
- Update Lambda runtimes annually
- Review and optimize costs monthly

### Backups

- DynamoDB: Point-in-time recovery enabled
- S3: Versioning enabled for FAQ content
- Secrets: Automatic rotation supported

## Support & Contributing

### Getting Help

1. Check [RUNBOOK.md](RUNBOOK.md)
2. Review CloudWatch logs
3. Open an issue in GitHub

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## License

Copyright Calvin Poruthur Raju 2025. All rights reserved.

## Changelog

### v1.0.0 (2024-10)
- Initial release
- Amazon Connect + Lex V2 + Bedrock integration
- Multi-service appointment scheduling
- SMS/Email reminders
- RAG-based FAQ
- Human handoff support


