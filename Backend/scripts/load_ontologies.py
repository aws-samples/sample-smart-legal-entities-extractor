#!/usr/bin/env python3
"""Load ontology files into DynamoDB."""
import argparse
import os
import boto3
from datetime import datetime, timezone
from pathlib import Path

ONTOLOGY_DIR = Path(__file__).parent.parent / "ontologies"
DEFAULT_STACK_NAME = "SmartLegalEntityExtractorBackendStack"


def get_table_name(stack_name: str):
    cfn = boto3.client("cloudformation")
    stacks = cfn.describe_stacks(StackName=stack_name)
    for output in stacks["Stacks"][0]["Outputs"]:
        if "OntologyVersions" in output.get("OutputKey", ""):
            return output["OutputValue"]
    raise ValueError(f"OntologyVersions table not found in stack '{stack_name}' outputs")


def load(stack_name: str):
    table_name = get_table_name(stack_name)
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(table_name)

    for ttl_file in ONTOLOGY_DIR.glob("*.ttl"):
        table.put_item(Item={
            "ontology_name": ttl_file.stem,
            "version": 1,
            "content": ttl_file.read_text(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        print(f"Loaded {ttl_file.stem} v1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load ontology files into DynamoDB")
    parser.add_argument("--stack-name", default=os.environ.get("STACK_NAME", DEFAULT_STACK_NAME), help="Stack name (default: %(default)s)")
    args = parser.parse_args()

    load(args.stack_name)
