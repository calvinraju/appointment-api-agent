"""Integration tests for faq_rag Lambda function."""

import os
from unittest.mock import patch
from services.faq_rag.handler import lambda_handler


class TestFaqRagIntegration:
    """Integration tests for faq_rag Lambda."""

    def test_faq_rag_success(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_faq_content,
        test_s3_bucket,
    ):
        """Test successful FAQ RAG response."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock Bedrock client
        with patch("services.faq_rag.handler.boto3.client") as mock_boto_client:
            mock_bedrock = mock_boto_client.return_value
            mock_bedrock.invoke_model.return_value = {
                "body": {
                    "read": lambda: '{"content": [{"text": "We are open Monday through Friday from 9 AM to 5 PM."}]}'
                }
            }

            # Test event
            event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "FAQ",
                    "slots": {
                        "Question": {
                            "value": {
                                "interpretedValue": "What are your business hours?"
                            }
                        }
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert "9 AM to 5 PM" in response["dialogAction"]["message"]["content"]

            # Verify Bedrock was called
            mock_bedrock.invoke_model.assert_called_once()

    def test_faq_rag_no_relevant_content(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_faq_content,
        test_s3_bucket,
    ):
        """Test FAQ RAG when no relevant content is found."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock Bedrock client to return no relevant content
        with patch("services.faq_rag.handler.boto3.client") as mock_boto_client:
            mock_bedrock = mock_boto_client.return_value
            mock_bedrock.invoke_model.return_value = {
                "body": {"read": lambda: '{"content": []}'}
            }

            # Test event with unrelated question
            event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "FAQ",
                    "slots": {
                        "Question": {
                            "value": {
                                "interpretedValue": "How do I build a rocket ship?"
                            }
                        }
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
            assert (
                "don't know" in response["dialogAction"]["message"]["content"].lower()
            )

    def test_faq_rag_missing_question(
        self, lambda_environment_variables, mock_lambda_context, seeded_faq_content
    ):
        """Test FAQ RAG with missing question slot."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Test event with missing question
        event = {
            "sessionAttributes": {},
            "currentIntent": {"name": "FAQ", "slots": {"Question": {"value": None}}},
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "ElicitSlot"
        assert response["dialogAction"]["slotToElicit"] == "Question"
        assert "question" in response["dialogAction"]["message"]["content"].lower()

    def test_faq_rag_bedrock_error(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_faq_content,
        test_s3_bucket,
    ):
        """Test FAQ RAG when Bedrock fails."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock Bedrock client to raise an exception
        with patch("services.faq_rag.handler.boto3.client") as mock_boto_client:
            mock_bedrock = mock_boto_client.return_value
            mock_bedrock.invoke_model.side_effect = Exception(
                "Bedrock service unavailable"
            )

            # Test event
            event = {
                "sessionAttributes": {},
                "currentIntent": {
                    "name": "FAQ",
                    "slots": {
                        "Question": {
                            "value": {
                                "interpretedValue": "What are your business hours?"
                            }
                        }
                    },
                },
            }

            # Call Lambda handler
            response = lambda_handler(event, mock_lambda_context)

            # Assertions
            assert response["dialogAction"]["type"] == "Close"
            assert response["dialogAction"]["fulfillmentState"] == "Failed"
            assert "error" in response["dialogAction"]["message"]["content"].lower()

    def test_faq_rag_s3_error(self, lambda_environment_variables, mock_lambda_context):
        """Test FAQ RAG when S3 fails to load content."""
        # Set environment variables with invalid bucket
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value
        os.environ["FAQ_BUCKET"] = "non-existent-bucket"

        # Test event
        event = {
            "sessionAttributes": {},
            "currentIntent": {
                "name": "FAQ",
                "slots": {
                    "Question": {
                        "value": {"interpretedValue": "What are your business hours?"}
                    }
                },
            },
        }

        # Call Lambda handler
        response = lambda_handler(event, mock_lambda_context)

        # Assertions
        assert response["dialogAction"]["type"] == "Close"
        assert response["dialogAction"]["fulfillmentState"] == "Failed"
        assert "error" in response["dialogAction"]["message"]["content"].lower()

    def test_faq_rag_multiple_questions(
        self,
        lambda_environment_variables,
        mock_lambda_context,
        seeded_faq_content,
        test_s3_bucket,
    ):
        """Test FAQ RAG with different types of questions."""
        # Set environment variables
        for key, value in lambda_environment_variables.items():
            os.environ[key] = value

        # Mock Bedrock client
        with patch("services.faq_rag.handler.boto3.client") as mock_boto_client:
            mock_bedrock = mock_boto_client.return_value

            # Test different questions
            test_cases = [
                {
                    "question": "How do I cancel an appointment?",
                    "expected_response": "cancel",
                },
                {
                    "question": "What services do you offer?",
                    "expected_response": "services",
                },
            ]

            for test_case in test_cases:
                mock_bedrock.invoke_model.return_value = {
                    "body": {
                        "read": lambda: f'{{"content": [{{"text": "Answer about {test_case["expected_response"]}"}}]}}'
                    }
                }

                # Test event
                event = {
                    "sessionAttributes": {},
                    "currentIntent": {
                        "name": "FAQ",
                        "slots": {
                            "Question": {
                                "value": {"interpretedValue": test_case["question"]}
                            }
                        },
                    },
                }

                # Call Lambda handler
                response = lambda_handler(event, mock_lambda_context)

                # Assertions
                assert response["dialogAction"]["type"] == "Close"
                assert response["dialogAction"]["fulfillmentState"] == "Fulfilled"
                assert (
                    test_case["expected_response"]
                    in response["dialogAction"]["message"]["content"].lower()
                )
