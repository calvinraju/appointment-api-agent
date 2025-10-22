# Security Documentation

## Overview

This document outlines security measures, data flows, and best practices for the AI Phone Scheduling Agent.

## Security Architecture

### Data Flow

```
Customer Phone Call
    ↓ (Encrypted TLS)
Amazon Connect
    ↓ (Internal AWS)
Lex V2 Bot
    ↓ (VPC Private Subnet)
Lambda Functions
    ↓ (KMS Encrypted)
DynamoDB / S3 / Secrets Manager
```

### Network Security

#### VPC Configuration

- **Isolation**: Lambda functions run in private subnets
- **Egress Only**: NAT Gateways for outbound traffic
- **VPC Endpoints**: Minimize public internet exposure
- **Security Groups**: Least-privilege network access

#### Endpoints

- DynamoDB: Gateway endpoint (no data transfer charges)
- S3: Gateway endpoint
- Secrets Manager: Interface endpoint
- Lambda: Interface endpoint
- CloudWatch Logs: Interface endpoint

### Encryption

#### At Rest

- **DynamoDB**: Customer-managed KMS keys
- **S3**: KMS encryption enabled
- **Secrets Manager**: KMS encryption
- **CloudWatch Logs**: Encrypted
- **EBS (Lambda temp storage)**: Encrypted

#### In Transit

- **Amazon Connect**: TLS 1.2+
- **API Calls**: HTTPS only
- **Internal AWS**: Encrypted by default

### Identity & Access Management

#### Principle of Least Privilege

Each Lambda function has its own IAM role with minimum required permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:YOUR_REGION:*:table/AppointmentsTable"
    }
  ]
}
```

#### Service-to-Service Authentication

- Amazon Connect → Lex: IAM role-based
- Lex → Lambda: Resource-based policies
- Lambda → DynamoDB: IAM role
- Lambda → Secrets Manager: IAM role + KMS

### Data Privacy

#### PII Handling

**Automatic Redaction**:
- Phone numbers: `(555) 123-4567` → `[REDACTED]`
- Email addresses: `user@example.com` → `[REDACTED]`
- SSN: `123-45-6789` → `[REDACTED]`
- Credit cards: `1234 5678 9012 3456` → `[REDACTED]`

**Implementation**:
```python
from services.common.pii_scrubber import PIIScrubber

# Scrub text
clean_text = PIIScrubber.scrub_text(user_input)

# Scrub structured data
clean_data = PIIScrubber.scrub_dict(event_data)
```

#### Call Recording

**Default**: Disabled (configurable)

If enabled:
- Stored in S3 with KMS encryption
- Automatic expiration via lifecycle policy (30 days)
- Access logged via CloudTrail
- PII scrubbed in transcripts

#### Data Retention

| Data Type | Retention | Policy |
|-----------|-----------|--------|
| Appointments | Indefinite | Point-in-time recovery enabled |
| Call Logs | 30 days | DynamoDB TTL |
| CloudWatch Logs | 30 days | Configurable |
| Call Recordings | 30 days | S3 Lifecycle (if enabled) |
| Metrics | 15 months | CloudWatch default |

### Authentication & Authorization

#### Customer Authentication

- **Phone Number**: Primary identifier
- **Confirmation Code**: 6-character alphanumeric
- **Future**: SMS OTP, voice biometrics

#### Admin Access

- **AWS Console**: IAM users/roles
- **MFA Required**: Yes (enforce via IAM policy)
- **API Access**: IAM roles with temporary credentials
- **Audit**: All actions logged in CloudTrail

### Compliance

#### HIPAA

**Current Status**: Not HIPAA-compliant by default

**To Enable HIPAA Compliance**:
1. Sign AWS BAA
2. Enable encryption everywhere
3. Implement access controls
4. Enable comprehensive audit logging
5. Use HIPAA-eligible services only
6. Implement breach notification procedures

#### GDPR

**Right to Access**: Query DynamoDB for customer data
```bash
aws dynamodb query \
  --table-name CustomersTable \
  --key-condition-expression "pk = :pk" \
  --expression-attribute-values '{":pk": {"S": "CUST#<phone>"}}'
```

**Right to Deletion**: Delete customer data
```bash
python tools/delete_customer_data.py --customer-id CUST#<phone>
```

**Right to Portability**: Export customer data to JSON
```bash
python tools/export_customer_data.py --customer-id CUST#<phone> --output data.json
```

#### PCI DSS

**Note**: Do NOT store credit card information in this system.

If payment processing needed:
- Use PCI-compliant payment gateway (Stripe, Square)
- Store only payment token/reference
- Never log card details

### Secrets Management

#### AWS Secrets Manager

All sensitive credentials stored in Secrets Manager:

- Google Calendar API credentials
- Microsoft 365 API credentials
- SES SMTP credentials
- Third-party API keys

**Access Pattern**:
```python
import boto3

secrets = boto3.client('secretsmanager')
response = secrets.get_secret_value(SecretId='GoogleCalendarSecret')
credentials = json.loads(response['SecretString'])
```

**Rotation**:
- Automatic rotation supported
- Lambda-based rotation functions
- Recommended: Rotate every 90 days

### Vulnerability Management

#### Dependency Scanning

```bash
# Python dependencies
pip install safety
safety check

# CDK/Node dependencies
npm audit
```

#### Lambda Runtime Updates

- Monitor AWS Lambda runtime deprecation notices
- Update to latest supported runtime annually
- Test thoroughly before production deployment

#### Security Patching

- DynamoDB, S3, etc.: Managed by AWS
- Lambda runtime: Responsibility shared
- Application code: Customer responsibility

### Monitoring & Detection

#### Security Alarms

1. **Unusual API Activity**
   - CloudTrail + EventBridge
   - Alert on IAM policy changes
   - Alert on root account usage

2. **Data Access Anomalies**
   - DynamoDB access patterns
   - Large data exports
   - Failed authentication attempts

3. **Configuration Changes**
   - AWS Config rules
   - Alert on security group changes
   - Alert on encryption disabled

#### Audit Logging

**CloudTrail**:
- All API calls logged
- 90-day retention in CloudTrail
- Longer retention in S3

**Application Logs**:
- Structured JSON logging
- No PII in logs (scrubbed automatically)
- 30-day retention in CloudWatch

### Incident Response

#### Security Incident Playbook

1. **Detection**
   - CloudWatch Alarm
   - Security tool alert
   - User report

2. **Containment**
   - Rotate compromised credentials
   - Disable affected IAM roles
   - Isolate affected resources

3. **Investigation**
   - Review CloudTrail logs
   - Analyze application logs
   - Identify scope of breach

4. **Remediation**
   - Patch vulnerability
   - Update security controls
   - Deploy fixes

5. **Recovery**
   - Restore from backups if needed
   - Verify system integrity
   - Resume normal operations

6. **Post-Incident**
   - Root cause analysis
   - Update security procedures
   - Notify affected parties (if required)

### Security Best Practices

#### For Developers

1. **Never Hardcode Secrets**
   - Use Secrets Manager or Parameter Store
   - Never commit credentials to Git

2. **Validate Input**
   - Sanitize user input
   - Use Pydantic for validation
   - Implement rate limiting

3. **Minimize Permissions**
   - Request only needed permissions
   - Use temporary credentials
   - Implement least privilege

4. **Enable MFA**
   - For AWS Console access
   - For production deployments
   - For sensitive operations

5. **Review Dependencies**
   - Regularly update packages
   - Check for known vulnerabilities
   - Use lock files (requirements.txt)

#### For Operators

1. **Regular Security Reviews**
   - Weekly: Review CloudWatch alarms
   - Monthly: Review IAM permissions
   - Quarterly: Security audit

2. **Access Control**
   - Remove unused IAM users/roles
   - Review permissions regularly
   - Implement SCPs for multi-account

3. **Backup & Recovery**
   - Test backups regularly
   - Document recovery procedures
   - Maintain offline backups

4. **Patch Management**
   - Subscribe to AWS security bulletins
   - Patch within 30 days of release
   - Test patches in dev first

### Third-Party Integrations

#### Google Calendar (Future)

**Authentication**: OAuth 2.0
**Scope**: `calendar.readonly`, `calendar.events`
**Storage**: Refresh token in Secrets Manager

#### Microsoft 365 (Future)

**Authentication**: OAuth 2.0 with Azure AD
**Scope**: `Calendars.ReadWrite`
**Storage**: Token in Secrets Manager

### Penetration Testing

**Recommended Frequency**: Annually

**AWS Policy**: Pre-authorization not required for approved services
- Amazon Connect
- AWS Lambda
- Amazon DynamoDB
- Amazon S3

**Report To**: AWS via vulnerability report process

### Threat Model

#### Threats

1. **Unauthorized Data Access**
   - Mitigation: IAM policies, encryption, VPC isolation

2. **PII Exposure**
   - Mitigation: Automatic scrubbing, encrypted storage

3. **Denial of Service**
   - Mitigation: Rate limiting, Auto Scaling, WAF (if web interface added)

4. **Credential Theft**
   - Mitigation: Secrets Manager, rotation, MFA

5. **Malicious Input**
   - Mitigation: Input validation, WAF, Lex intent filtering

### Security Contacts

- **Security Team**: [Your security team contact]
- **AWS Support**: AWS Console → Support
- **Report Vulnerabilities**: [Your vulnerability reporting contact]

### Compliance Certifications

AWS provides certifications for underlying infrastructure:
- SOC 1, 2, 3
- ISO 27001
- PCI DSS Level 1
- FedRAMP

**Customer Responsibility**: Application-level compliance

### Annual Security Checklist

- [ ] Rotate all secrets
- [ ] Review IAM permissions
- [ ] Update Lambda runtimes
- [ ] Scan dependencies for vulnerabilities
- [ ] Review CloudTrail logs
- [ ] Test backup and recovery
- [ ] Conduct security training
- [ ] Penetration test
- [ ] Update documentation
- [ ] Review encryption keys

## Questions?

For security questions or to report vulnerabilities:
- Email: [Your security contact]
- Slack: [Your security channel]


