# AI Phone Scheduling Agent

Production-ready AI phone agent for appointment scheduling using Amazon Connect, Lex V2, and Bedrock.

**See full documentation in [`docs/README.md`](docs/README.md)**

## Quick Start

```bash
# Install dependencies
make install

# Bootstrap CDK
make bootstrap

# Deploy infrastructure
make deploy

# Seed configuration
make seed-config
make seed-faq

# Run tests
make test
```

## Architecture

- **Phone**: Amazon Connect
- **NLU**: Lex V2
- **AI**: Bedrock Claude
- **Compute**: Lambda (Python 3.11)
- **Data**: DynamoDB
- **Notifications**: SNS + SES
- **Monitoring**: CloudWatch

## Features

✅ Natural voice booking  
✅ Multi-service scheduling  
✅ Smart availability checking  
✅ Automated reminders (SMS + Email)  
✅ RAG-based FAQ  
✅ Human handoff  
✅ PII scrubbing  
✅ Full observability  

## Documentation

- **[Quick Start Guide](docs/README.md)**: Complete setup and usage
- **[Operations Runbook](docs/RUNBOOK.md)**: Deployment and troubleshooting
- **[Configuration Guide](docs/CONFIG_GUIDE.md)**: Customize services and hours
- **[Security](docs/SECURITY.md)**: Security architecture and best practices

## Project Structure

```
appointment-ai-agent/
├── infra/              # CDK infrastructure (Python)
├── services/           # Lambda functions (Python 3.12)
├── agent/              # Lex bot config and prompts
├── docs/               # Documentation
├── tests/              # Unit & integration tests
├── tools/              # Developer scripts
└── config/             # Example configurations
```

## Requirements

- AWS Account
- Python 3.11+
- Node.js 18+ (for CDK)
- AWS CLI configured

## Support

For issues, see [RUNBOOK.md](docs/RUNBOOK.md) or open a GitHub issue.

## License

Copyright 2024. All rights reserved.


