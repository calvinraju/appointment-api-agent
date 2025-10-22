"""Lambda handler for FAQ queries using RAG with Bedrock."""

import json
import os
from typing import Any, Dict, List
import boto3
from ..common.logger import get_logger

logger = get_logger("FAQRAG")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle FAQ queries using RAG (Retrieval Augmented Generation) with Bedrock.

    Expected event structure (from Lex):
    {
        "sessionState": {...},
        "inputTranscript": "What are your hours?",
    }
    """
    logger.info("FAQ query", extra={"event": event})

    try:
        # Extract question
        question = event.get("inputTranscript", "")

        if not question:
            return _lex_response(
                "failed",
                "I didn't catch that. What would you like to know?",
            )

        # Retrieve relevant context from S3
        context_chunks = _retrieve_context(question)

        if not context_chunks:
            return _lex_response(
                "fulfilled",
                "I don't have information about that in my knowledge base. Would you like me to connect you with someone who can help?",
            )

        # Generate answer using Bedrock
        answer = _generate_answer(question, context_chunks)

        logger.info("FAQ answer generated", extra={"question": question[:50]})

        return _lex_response("fulfilled", answer)

    except Exception as e:
        logger.error("Error processing FAQ", error=e)
        return _lex_response(
            "failed",
            "I don't know the answer to that. Let me connect you with someone who can help.",
        )


def _retrieve_context(question: str, max_chunks: int = 3) -> List[str]:
    """
    Retrieve relevant context from S3 FAQ content.

    In production, this would use:
    - Amazon Kendra for semantic search
    - OpenSearch with embeddings
    - Vector database

    For now, we do simple keyword matching.
    """
    try:
        s3 = boto3.client("s3")
        bucket_name = os.environ["FAQ_BUCKET"]

        # List FAQ documents
        response = s3.list_objects_v2(Bucket=bucket_name, Prefix="faq/")

        if "Contents" not in response:
            logger.warning("No FAQ content found in S3")
            return []

        # Download and search FAQ content
        context_chunks = []

        for obj in response["Contents"]:
            key = obj["Key"]
            if not key.endswith(".md"):
                continue

            # Download content
            obj_response = s3.get_object(Bucket=bucket_name, Key=key)
            content = obj_response["Body"].read().decode("utf-8")

            # Simple keyword matching (replace with semantic search in production)
            if _is_relevant(question, content):
                # Extract relevant sections
                chunks = _extract_chunks(content, question, max_chunks)
                context_chunks.extend(chunks)

        return context_chunks[:max_chunks]

    except Exception as e:
        logger.error("Error retrieving context", error=e)
        return []


def _is_relevant(question: str, content: str) -> bool:
    """Check if content is relevant to question (simple keyword matching)."""
    question_lower = question.lower()
    content_lower = content.lower()

    # Extract keywords
    keywords = question_lower.split()

    # Check if any keywords are in content
    for keyword in keywords:
        if len(keyword) > 3 and keyword in content_lower:
            return True

    return False


def _extract_chunks(content: str, question: str, max_chunks: int) -> List[str]:
    """Extract relevant chunks from content."""
    # Split content into sections (by headers or paragraphs)
    sections = content.split("\n\n")

    relevant_sections = []
    for section in sections:
        if _is_relevant(question, section):
            relevant_sections.append(section.strip())

    return relevant_sections[:max_chunks]


def _generate_answer(question: str, context_chunks: List[str]) -> str:
    """
    Generate answer using Bedrock Claude model.

    Uses strict RAG prompt to ensure cite-only answers.
    """
    try:
        bedrock = boto3.client("bedrock-runtime")

        # Combine context
        context = "\n\n".join(context_chunks)

        # Strict RAG prompt
        prompt = f"""You are a helpful assistant for a business appointment scheduling system. Answer the customer's question using ONLY the information provided in the context below.

Rules:
1. Answer ONLY from the provided context
2. If the answer is not in the context, say "I don't know. Let me connect you with someone who can help."
3. Keep your answer concise and under 80 words (suitable for phone conversation)
4. Be professional yet warm
5. Do not make up information or use external knowledge

Context:
{context}

Customer Question: {question}

Answer:"""

        # Call Bedrock (Claude 3 Haiku for speed)
        model_id = "anthropic.claude-3-haiku-20240307-v1:0"

        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 200,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            }
        )

        response = bedrock.invoke_model(
            modelId=model_id,
            body=body,
        )

        response_body = json.loads(response["body"].read())
        answer = response_body["content"][0]["text"]

        # Check if model said it doesn't know
        if "don't know" in answer.lower() or "don't have" in answer.lower():
            return "I don't have information about that. Would you like me to connect you with someone who can help?"

        return answer.strip()

    except Exception as e:
        logger.error("Error generating answer", error=e)
        return "I don't know the answer to that. Let me connect you with someone who can help."


def _lex_response(dialog_action: str, message: str) -> Dict[str, Any]:
    """Build Lex response."""
    action_type = (
        "Close" if dialog_action in ["fulfilled", "failed"] else "ElicitIntent"
    )
    state = "Fulfilled" if dialog_action == "fulfilled" else "Failed"

    return {
        "sessionState": {
            "dialogAction": {
                "type": action_type,
            },
            "intent": {
                "name": "FAQ",
                "state": state,
            },
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": message,
            }
        ],
    }
