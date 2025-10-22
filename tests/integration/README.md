# Integration Tests

This directory contains comprehensive integration tests for the Appointment AI Agent Lambda functions using LocalStack.

## Overview

The integration tests exercise the actual Lambda handlers against real AWS services running locally via LocalStack. This provides confidence that the system works end-to-end before deployment.

## Test Structure

### Test Files

- **`test_check_availability.py`** - Tests the availability checking Lambda
- **`test_book_appointment.py`** - Tests the appointment booking Lambda  
- **`test_cancel_reschedule.py`** - Tests the cancellation/rescheduling Lambda
- **`test_faq_rag.py`** - Tests the FAQ RAG Lambda
- **`test_send_reminder.py`** - Tests the reminder sending Lambda
- **`test_workflows.py`** - End-to-end workflow tests

### Test Categories

1. **Unit-style Integration Tests**: Test individual Lambda functions with mocked external services
2. **End-to-End Workflows**: Test complete user journeys across multiple Lambda functions
3. **Error Handling**: Test failure scenarios and error recovery

## Prerequisites

### Required Software

- **Docker**: For running LocalStack
- **Python 3.11+**: For running tests
- **Dependencies**: Install with `make install`

### LocalStack Setup

LocalStack provides local AWS services for testing:

- **DynamoDB**: For appointment and customer data
- **S3**: For FAQ content storage
- **SNS**: For SMS notifications
- **SES**: For email notifications
- **Lambda**: For function invocation (limited support)

## Running Tests

### Quick Start

```bash
# Run all tests (unit + integration)
make test

# Run only integration tests
make test-integration

# Run only unit tests
make test-unit
```

### Manual LocalStack Management

```bash
# Start LocalStack manually
docker run -d -p 4566:4566 -p 4571:4571 --name localstack localstack/localstack

# Check status
docker ps | grep localstack

# Stop LocalStack
docker stop localstack
docker rm localstack
```

### Running Specific Tests

```bash
# Run specific test file
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/test_check_availability.py -v

# Run specific test class
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/test_workflows.py::TestAppointmentWorkflows -v

# Run specific test method
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/test_workflows.py::TestAppointmentWorkflows::test_complete_booking_workflow -v
```

## Test Fixtures

### Core Fixtures (`conftest.py`)

- **`localstack_endpoint`**: LocalStack URL configuration
- **`test_tables`**: DynamoDB tables (Appointments, Customers, Config, CallLog)
- **`test_s3_bucket`**: S3 bucket for FAQ content
- **`seeded_config`**: Pre-populated configuration data
- **`seeded_faq_content`**: Sample FAQ content in S3
- **`test_customer`**: Sample customer record
- **`test_appointment`**: Sample appointment record
- **`lambda_environment_variables`**: Environment variables for Lambda functions
- **`mock_lambda_context`**: Mock Lambda execution context

### Data Seeding

Tests automatically seed test data:

- **Services**: Consultation (30min), Follow-up (15min)
- **Business Hours**: Monday-Friday 9AM-5PM
- **FAQ Content**: Common questions and answers
- **Sample Customer**: John Doe with contact information
- **Sample Appointment**: Confirmed appointment with confirmation code

## Test Patterns

### Lambda Handler Testing

```python
def test_lambda_success(lambda_environment_variables, mock_lambda_context, seeded_config):
    # Set environment variables
    for key, value in lambda_environment_variables.items():
        os.environ[key] = value
    
    # Mock external services
    with patch('module.external_service') as mock_service:
        mock_service.return_value = expected_result
        
        # Create test event
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "IntentName",
                "slots": {...}
            }
        }
        
        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)
        
        # Assertions
        assert response["dialogAction"]["type"] == "Close"
        assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
```

### Workflow Testing

```python
def test_complete_workflow(lambda_environment_variables, mock_lambda_context, seeded_config):
    # Step 1: Check availability
    check_response = check_availability(check_event, mock_lambda_context)
    assert check_response["dialogAction"]["type"] == "ElicitSlot"
    
    # Step 2: Book appointment using session data
    book_event = {
        "sessionAttributes": check_response["sessionAttributes"],
        "currentIntent": {...}
    }
    book_response = book_appointment(book_event, mock_lambda_context)
    assert book_response["dialogAction"]["fulfillmentState"] == "Fulfilled"
```

## Mocking Strategy

### External Services

- **Bedrock**: Mocked for FAQ RAG responses
- **SNS/SES**: Mocked for reminder sending
- **Calendar Providers**: Mocked for availability and booking operations

### LocalStack Services

- **DynamoDB**: Real tables with test data
- **S3**: Real buckets with FAQ content
- **Lambda**: Limited support, functions tested directly

## Test Data Management

### Isolation

- Each test function gets fresh fixtures
- Tables are created per test session
- Data is seeded per test function
- No test data persists between runs

### Deterministic Results

- Fixed test data (dates, times, IDs)
- Consistent mock responses
- Predictable error scenarios
- Reproducible test outcomes

## Debugging Tests

### Verbose Output

```bash
# Run with verbose output
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/ -v -s

# Run with full traceback
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/ --tb=long
```

### LocalStack Logs

```bash
# View LocalStack logs
docker logs localstack-integration

# Follow logs in real-time
docker logs -f localstack-integration
```

### Test Data Inspection

```python
# Add debug prints in tests
print(f"Response: {response}")
print(f"Session attributes: {response['sessionAttributes']}")

# Inspect DynamoDB data
response = appointments_table.scan()
print(f"Appointments: {response['Items']}")
```

## Performance Considerations

### Test Speed

- **Fast**: Unit tests (< 1 second each)
- **Medium**: Integration tests (1-5 seconds each)
- **Slow**: End-to-end workflows (5-10 seconds each)

### Resource Usage

- **Memory**: ~200MB for LocalStack container
- **CPU**: Minimal during test execution
- **Storage**: ~100MB for test data and logs

## Troubleshooting

### Common Issues

1. **LocalStack not starting**
   ```bash
   # Check Docker is running
   docker ps
   
   # Check port availability
   lsof -i :4566
   ```

2. **Tests timing out**
   ```bash
   # Increase timeout in pytest.ini
   timeout = 300
   ```

3. **DynamoDB table not found**
   ```bash
   # Check table creation
   aws dynamodb list-tables --endpoint-url http://localhost:4566
   ```

4. **S3 bucket not found**
   ```bash
   # Check bucket creation
   aws s3 ls --endpoint-url http://localhost:4566
   ```

### Environment Issues

- **AWS credentials**: Not needed for LocalStack
- **Region**: Must be `us-east-1` for consistency
- **Python path**: Ensure `services/` is in Python path

## Best Practices

### Test Design

1. **Single Responsibility**: Each test focuses on one scenario
2. **Clear Naming**: Test names describe the expected behavior
3. **Minimal Setup**: Only create necessary test data
4. **Clean Teardown**: Tests don't leave side effects

### Mocking

1. **Mock External Services**: Don't call real AWS services
2. **Use Real LocalStack**: Test actual DynamoDB/S3 operations
3. **Consistent Mocks**: Use same mock data across tests
4. **Error Scenarios**: Test both success and failure cases

### Data Management

1. **Isolated Data**: Each test gets fresh data
2. **Realistic Data**: Use realistic test values
3. **Edge Cases**: Test boundary conditions
4. **Clean State**: Reset state between tests

## Continuous Integration

### GitHub Actions

Integration tests run in CI with:

```yaml
- name: Start LocalStack
  run: |
    docker run -d -p 4566:4566 --name localstack localstack/localstack
    sleep 10

- name: Run Integration Tests
  run: |
    make test-integration
  env:
    LOCALSTACK_URL: http://localhost:4566
```

### Local Development

```bash
# Run tests before committing
make test

# Run specific test during development
LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/test_check_availability.py::TestCheckAvailabilityIntegration::test_check_availability_success -v -s
```

## Contributing

### Adding New Tests

1. **Follow naming convention**: `test_<functionality>_<scenario>`
2. **Use existing fixtures**: Leverage `conftest.py` fixtures
3. **Mock external services**: Don't call real AWS services
4. **Test error cases**: Include failure scenarios
5. **Document complex tests**: Add docstrings for workflow tests

### Test Data

1. **Use realistic values**: Real phone numbers, email addresses
2. **Consistent IDs**: Use predictable test IDs
3. **Valid dates**: Use future dates for appointments
4. **Complete records**: Include all required fields

### Performance

1. **Fast execution**: Keep individual tests under 10 seconds
2. **Minimal resources**: Don't create unnecessary test data
3. **Parallel execution**: Tests should be able to run in parallel
4. **Clean teardown**: Remove test data after completion
