"""Lambda handler for post-call processing and logging."""

import os
from datetime import datetime, timedelta
from typing import Any, Dict
from ..common.logger import get_logger
from ..common.pii_scrubber import PIIScrubber
from ..common.dynamodb_client import DynamoDBClient
from ..common.models import CallLogEntry

logger = get_logger("PostCallProcessor")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Process call after completion: logging, PII scrubbing, outcome tracking.

    Expected event structure (from Amazon Connect):
    {
        "contactId": "...",
        "customerPhone": "...",
        "transcriptS3Uri": "...",
        "intentSequence": ["BookAppointment", "FAQ"],
        "outcome": "success" | "handoff" | "error" | "abandoned",
        "handoff": true | false,
        "latencyMs": 1234,
        "metadata": {...}
    }
    """
    logger.info("Processing post-call", extra={"event": event})

    try:
        # Extract call details
        contact_id = event.get("contactId", "unknown")
        customer_phone = event.get("customerPhone")
        transcript_s3_uri = event.get("transcriptS3Uri")
        intent_sequence = event.get("intentSequence", [])
        outcome = event.get("outcome", "unknown")
        handoff = event.get("handoff", False)
        latency_ms = event.get("latencyMs")
        metadata = event.get("metadata", {})

        # Scrub PII from metadata
        scrubbed_metadata = PIIScrubber.scrub_dict(metadata)

        # Create call log entry
        now = datetime.utcnow()
        ttl = int((now + timedelta(days=30)).timestamp())  # 30-day retention

        call_log = CallLogEntry(
            contact_id=contact_id,
            customer_phone=customer_phone,
            transcript_s3_uri=transcript_s3_uri,
            intent_sequence=intent_sequence,
            outcome=outcome,
            handoff=handoff,
            latency_ms=latency_ms,
            metadata=scrubbed_metadata,
            timestamp=now.isoformat() + "Z",
            ttl=ttl,
        )

        # Save to DynamoDB
        call_log_table = DynamoDBClient(os.environ["CALL_LOG_TABLE"])

        item = {
            "pk": f"CALL#{contact_id}",
            "contactId": contact_id,
            "customer_phone": customer_phone if customer_phone else "unknown",
            "transcriptS3Uri": transcript_s3_uri,
            "intentSequence": intent_sequence,
            "outcome": outcome,
            "handoff": handoff,
            "timestamp": call_log.timestamp,
            "ttl": ttl,
        }

        if latency_ms:
            item["latencyMs"] = latency_ms

        if scrubbed_metadata:
            item["metadata"] = scrubbed_metadata

        call_log_table.put_item(item)

        # Process transcript for PII if exists
        if transcript_s3_uri:
            _process_transcript(transcript_s3_uri, contact_id)

        # Check for error conditions that need alerts
        if outcome == "error" or handoff:
            logger.warning(
                "Call required handoff or encountered error",
                extra={
                    "contact_id": contact_id,
                    "outcome": outcome,
                    "handoff": handoff,
                },
            )
            # In production, publish to SNS topic for ops alerts

        logger.info("Call log saved", extra={"contact_id": contact_id})

        return {
            "statusCode": 200,
            "body": "Call processed successfully",
        }

    except Exception as e:
        logger.error("Error processing call", error=e)
        return {
            "statusCode": 500,
            "body": "Failed to process call",
        }


def _process_transcript(s3_uri: str, contact_id: str) -> None:
    """
    Process transcript: scrub PII and optionally re-upload.

    S3 URI format: s3://bucket/key
    """
    try:
        import boto3

        # Parse S3 URI
        parts = s3_uri.replace("s3://", "").split("/", 1)
        if len(parts) != 2:
            logger.error("Invalid S3 URI", extra={"uri": s3_uri})
            return

        bucket, key = parts

        # Download transcript
        s3 = boto3.client("s3")
        response = s3.get_object(Bucket=bucket, Key=key)
        transcript_text = response["Body"].read().decode("utf-8")

        # Scrub PII
        scrubbed_text = PIIScrubber.scrub_text(transcript_text)

        # Upload scrubbed version
        scrubbed_key = key.replace(".txt", "_scrubbed.txt")
        s3.put_object(
            Bucket=bucket,
            Key=scrubbed_key,
            Body=scrubbed_text.encode("utf-8"),
            ServerSideEncryption="aws:kms",
        )

        logger.info(
            "Transcript scrubbed",
            extra={"contact_id": contact_id, "scrubbed_key": scrubbed_key},
        )

    except Exception as e:
        logger.error("Error processing transcript", error=e)
