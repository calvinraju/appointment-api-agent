"""Integration tests for send_reminder Lambda function."""

import os
from unittest.mock import patch
from services.send_reminder.handler import lambda_handler


class TestSendReminderIntegration:
    """Integration tests for send_reminder Lambda."""

    def test_send_reminder_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test successful reminder sending."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SNS and SES clients
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_sns = mock_boto_client.return_value
            mock_ses = mock_boto_client.return_value

            # Mock successful SNS publish
            mock_sns.publish.return_value = {"MessageId": "test-sms-id"}
            mock_ses.send_email.return_value = {"MessageId": "test-email-id"}

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["sms", "email"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 200
            assert response["body"]["success"] is True
            assert "sms" in response["body"]["sent_channels"]
            assert "email" in response["body"]["sent_channels"]

            # Verify SNS and SES were called
            mock_sns.publish.assert_called_once()
            mock_ses.send_email.assert_called_once()

    def test_send_reminder_sms_only(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test sending SMS reminder only."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SNS client
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_sns = mock_boto_client.return_value
            mock_sns.publish.return_value = {"MessageId": "test-sms-id"}

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "2h_before",
                "channels": ["sms"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 200
            assert response["body"]["success"] is True
            assert response["body"]["sent_channels"] == ["sms"]

            # Verify only SNS was called
            mock_sns.publish.assert_called_once()

    def test_send_reminder_email_only(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test sending email reminder only."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SES client
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_ses = mock_boto_client.return_value
            mock_ses.send_email.return_value = {"MessageId": "test-email-id"}

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["email"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 200
            assert response["body"]["success"] is True
            assert response["body"]["sent_channels"] == ["email"]

            # Verify only SES was called
            mock_ses.send_email.assert_called_once()

    def test_send_reminder_appointment_not_found(
        self, lambda_environment_variables, mock_lambda_context, test_tables
    ):
        """Test reminder sending when appointment is not found."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with non-existent appointment
        event = {
            "appointment_id": "non-existent-appointment",
            "reminder_type": "24h_before",
            "channels": ["sms"],
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["statusCode"] == 404
        assert response["body"]["success"] is False
        assert "not found" in response["body"]["error"].lower()

    def test_send_reminder_customer_not_found(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
    ):
        """Test reminder sending when customer is not found."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Create appointment with non-existent customer
        appointments_table = test_tables["appointments"]
        appointment_with_bad_customer = test_appointment.copy()
        appointment_with_bad_customer["customer_id"] = "non-existent-customer"
        appointment_with_bad_customer["appointment_id"] = (
            "test-appointment-bad-customer"
        )

        appointments_table.put_item(Item=appointment_with_bad_customer)

        # Test event
        event = {
            "appointment_id": "test-appointment-bad-customer",
            "reminder_type": "24h_before",
            "channels": ["sms"],
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["statusCode"] == 404
        assert response["body"]["success"] is False
        assert "customer not found" in response["body"]["error"].lower()

    def test_send_reminder_sns_error(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test reminder sending when SNS fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SNS client to raise an exception
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_sns = mock_boto_client.return_value
            mock_sns.publish.side_effect = Exception("SNS service unavailable")

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["sms"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 500
            assert response["body"]["success"] is False
            assert "error" in response["body"]["error"].lower()

    def test_send_reminder_ses_error(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test reminder sending when SES fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SES client to raise an exception
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_ses = mock_boto_client.return_value
            mock_ses.send_email.side_effect = Exception("SES service unavailable")

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["email"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 500
            assert response["body"]["success"] is False
            assert "error" in response["body"]["error"].lower()

    def test_send_reminder_mixed_channels_partial_failure(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        test_tables,
        test_appointment,
        test_customer,
    ):
        """Test reminder sending with mixed channels where one fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock SNS success and SES failure
        with patch("services.send_reminder.handler.boto3.client") as mock_boto_client:
            mock_sns = mock_boto_client.return_value
            mock_ses = mock_boto_client.return_value

            mock_sns.publish.return_value = {"MessageId": "test-sms-id"}
            mock_ses.send_email.side_effect = Exception("SES service unavailable")

            # Test event
            event = {
                "appointment_id": test_appointment["appointment_id"],
                "reminder_type": "24h_before",
                "channels": ["sms", "email"],
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["statusCode"] == 207  # Multi-status
            assert response["body"]["success"] is True
            assert response["body"]["sent_channels"] == ["sms"]
            assert "email" in response["body"]["failed_channels"]
