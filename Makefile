.PHONY: help install bootstrap deploy destroy test test-unit test-integration lint format seed-config seed-faq open-dashboard clean smoke-test diff

# Default AWS settings (override via env vars)
AWS_ACCOUNT ?= YOUR_AWS_ACCOUNT_ID
AWS_REGION ?= us-east-1
ENVIRONMENT ?= dev

help:
	@echo "Appointment AI Agent - Makefile Commands"
	@echo "========================================"
	@echo "install         - Install dependencies"
	@echo "bootstrap       - Bootstrap CDK environment"
	@echo "deploy          - Deploy stack to AWS"
	@echo "diff            - Show CDK diff"
	@echo "destroy         - Destroy stack"
	@echo "test            - Run all tests (unit + integration)"
	@echo "test-unit       - Run unit tests only"
	@echo "test-integration- Run integration tests with LocalStack"
	@echo "lint            - Run linters and type checks"
	@echo "format          - Format code"
	@echo "seed-config     - Seed configuration data"
	@echo "seed-faq        - Upload FAQ content to S3"
	@echo "smoke-test      - Run smoke tests locally"
	@echo "smoke-test-localstack - Run smoke tests against LocalStack"
	@echo "open-dashboard  - Open CloudWatch dashboard"
	@echo "clean           - Clean build artifacts"

install:
	python3 -m pip install -r requirements.txt

bootstrap:
	cd infra && cdk bootstrap aws://$(AWS_ACCOUNT)/$(AWS_REGION) -a "python3 app.py"

deploy:
	cd infra && cdk deploy --require-approval never --context environment=$(ENVIRONMENT) -a "python3 app.py"

diff:
	cd infra && cdk diff --context environment=$(ENVIRONMENT) -a "python3 app.py"

destroy:
	cd infra && cdk destroy --context environment=$(ENVIRONMENT) -a "python3 app.py"

test: test-unit test-integration

test-unit:
	python3 -m pytest tests/ -v --cov=services --cov=infra --cov-report=html --cov-report=term-missing -k "not integration"

test-integration:
	@echo "Running integration tests against LocalStack..."
	@echo "Make sure LocalStack is running on http://localhost:4566"
	@LOCALSTACK_URL=http://localhost:4566 python3 -m pytest tests/integration/ -v --tb=short

lint:
	python3 -m ruff check services/ infra/ tests/
	python3 -m mypy services/ infra/

format:
	python3 -m black services/ infra/ tests/ tools/
	python3 -m ruff check --fix services/ infra/ tests/

seed-config:
	python3 tools/seed_config.py --environment $(ENVIRONMENT)

seed-faq:
	python3 tools/seed_faq.py --environment $(ENVIRONMENT)

smoke-test:
	python3 tools/smoke_test.py --environment $(ENVIRONMENT)

smoke-test-localstack:
	@echo "Running LocalStack smoke tests..."
	@echo "Make sure LocalStack is running on http://localhost:4566"
	@python3 tools/smoke_test_localstack.py --environment $(ENVIRONMENT)

open-dashboard:
	@echo "Opening CloudWatch Dashboard..."
	@python3 tools/open_dashboard.py --environment $(ENVIRONMENT)

clean:
	rm -rf cdk.out/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf dist/
	rm -rf build/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Quick deployment check
check-prerequisites:
	@echo "Checking prerequisites..."
	@command -v aws >/dev/null 2>&1 || { echo "AWS CLI not found"; exit 1; }
	@command -v python3 >/dev/null 2>&1 || { echo "Python3 not found"; exit 1; }
	@command -v node >/dev/null 2>&1 || { echo "Node.js not found"; exit 1; }
	@aws sts get-caller-identity >/dev/null 2>&1 || { echo "AWS credentials not configured"; exit 1; }
	@echo "All prerequisites met!"


