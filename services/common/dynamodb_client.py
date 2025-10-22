"""DynamoDB client wrapper with common operations."""

from typing import Any, Dict, List, Optional
import boto3
from botocore.exceptions import ClientError


class DynamoDBClient:
    """Wrapper for DynamoDB operations."""

    def __init__(self, table_name: str):
        self.dynamodb = boto3.resource("dynamodb")
        self.table = self.dynamodb.Table(table_name)
        self.table_name = table_name

    def put_item(self, item: Dict[str, Any]) -> None:
        """Put an item into the table."""
        try:
            self.table.put_item(Item=item)
        except ClientError as e:
            raise RuntimeError(f"Failed to put item: {e.response['Error']['Message']}")

    def get_item(self, key: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get an item from the table."""
        try:
            response = self.table.get_item(Key=key)
            return response.get("Item")
        except ClientError as e:
            raise RuntimeError(f"Failed to get item: {e.response['Error']['Message']}")

    def query(
        self,
        key_condition_expression: Any,
        filter_expression: Any = None,
        index_name: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Query the table."""
        try:
            kwargs: Dict[str, Any] = {
                "KeyConditionExpression": key_condition_expression,
            }

            if filter_expression:
                kwargs["FilterExpression"] = filter_expression

            if index_name:
                kwargs["IndexName"] = index_name

            if limit:
                kwargs["Limit"] = limit

            response = self.table.query(**kwargs)
            return response.get("Items", [])
        except ClientError as e:
            raise RuntimeError(f"Failed to query: {e.response['Error']['Message']}")

    def update_item(
        self,
        key: Dict[str, Any],
        update_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Update an item in the table."""
        try:
            kwargs: Dict[str, Any] = {
                "Key": key,
                "UpdateExpression": update_expression,
                "ExpressionAttributeValues": expression_attribute_values,
                "ReturnValues": "ALL_NEW",
            }

            if expression_attribute_names:
                kwargs["ExpressionAttributeNames"] = expression_attribute_names

            response = self.table.update_item(**kwargs)
            return response.get("Attributes", {})
        except ClientError as e:
            raise RuntimeError(
                f"Failed to update item: {e.response['Error']['Message']}"
            )

    def delete_item(self, key: Dict[str, Any]) -> None:
        """Delete an item from the table."""
        try:
            self.table.delete_item(Key=key)
        except ClientError as e:
            raise RuntimeError(
                f"Failed to delete item: {e.response['Error']['Message']}"
            )

    def scan(
        self,
        filter_expression: Any = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Scan the table (use sparingly)."""
        try:
            kwargs: Dict[str, Any] = {}

            if filter_expression:
                kwargs["FilterExpression"] = filter_expression

            if limit:
                kwargs["Limit"] = limit

            response = self.table.scan(**kwargs)
            return response.get("Items", [])
        except ClientError as e:
            raise RuntimeError(f"Failed to scan: {e.response['Error']['Message']}")
