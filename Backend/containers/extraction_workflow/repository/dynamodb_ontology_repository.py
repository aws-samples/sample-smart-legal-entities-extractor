import os
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

from .ontology_repository import OntologyRepository


class DynamoDBOntologyRepository(OntologyRepository):
  """DynamoDB implementation of OntologyRepository."""

  def __init__(self, table_name: str | None = None):
    self.table_name = table_name or os.environ.get("ONTOLOGY_TABLE_NAME")
    if not self.table_name:
      raise ValueError("ONTOLOGY_TABLE_NAME environment variable not set")
    self.table = boto3.resource("dynamodb").Table(self.table_name)

  def save(self, name: str, content: str) -> int:
    latest = self.find_latest(name)
    next_version = latest[0] + 1 if latest else 1
    self.table.put_item(Item={
      "ontology_name": name,
      "version": next_version,
      "content": content,
      "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return next_version

  def find_latest(self, name: str) -> tuple[int, str] | None:
    response = self.table.query(
      KeyConditionExpression=Key("ontology_name").eq(name),
      ScanIndexForward=False,
      Limit=1,
    )
    if not response["Items"]:
      return None
    item = response["Items"][0]
    return int(item["version"]), item["content"]

  def find_by_version(self, name: str, version: int) -> str | None:
    response = self.table.get_item(Key={"ontology_name": name, "version": version})
    item = response.get("Item")
    return item["content"] if item else None

  def list_versions(self, name: str) -> list[int]:
    response = self.table.query(
      KeyConditionExpression=Key("ontology_name").eq(name),
      ProjectionExpression="version",
    )
    return [int(item["version"]) for item in response["Items"]]
