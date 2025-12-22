"""Sync app_properties.yaml to AWS Systems Manager Parameter Store."""

import argparse
import os
import sys

import boto3
import yaml

BASE_PATH = "/SmartLegalEntityExtractor"


def yaml_key_to_ssm_path(key: str) -> str:
    """Convert YAML key to SSM path. Supports task overrides like 'TaskName/Param'."""
    if "/" in key:
        task, param = key.split("/", 1)
        return f"{BASE_PATH}/{task}/{param}"
    return f"{BASE_PATH}/{key}"


def sync_to_ssm(yaml_file: str, preview: bool = False, region: str | None = None) -> bool:
    """Sync YAML config to Parameter Store."""
    if not os.path.exists(yaml_file):
        print(f"ERROR: {yaml_file} not found")
        return False

    with open(yaml_file) as f:
        config = yaml.safe_load(f)

    if not config:
        print(f"ERROR: {yaml_file} is empty or invalid")
        return False

    ssm = boto3.client("ssm", region_name=region) if region else boto3.client("ssm")

    # Get existing parameters
    existing = {}
    try:
        paginator = ssm.get_paginator("get_parameters_by_path")
        for page in paginator.paginate(Path=BASE_PATH, Recursive=True):
            for p in page["Parameters"]:
                existing[p["Name"]] = p["Value"]
    except Exception as e:
        print(f"ERROR getting existing parameters: {e}")
        return False

    expected = {yaml_key_to_ssm_path(k) for k in config}
    updated, deleted = 0, 0

    # Update/create
    for key, value in config.items():
        path = yaml_key_to_ssm_path(key)
        val_str = str(value)
        if existing.get(path) != val_str:
            if preview:
                action = "create" if path not in existing else "update"
                print(f"Would {action}: {path} = {val_str}")
            else:
                ssm.put_parameter(Name=path, Value=val_str, Type="String", Overwrite=True)
                action = "Created" if path not in existing else "Updated"
                print(f"{action}: {path} = {val_str}")
            updated += 1

    # Delete removed
    for path in set(existing) - expected:
        if preview:
            print(f"Would delete: {path}")
        else:
            ssm.delete_parameter(Name=path)
            print(f"Deleted: {path}")
        deleted += 1

    msg = f"{updated} changed, {deleted} deleted" if updated or deleted else "No changes needed"
    print(f"\n{'Preview: ' if preview else ''}{msg}")
    return True


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_file = os.path.join(os.path.dirname(script_dir), "app_properties.yaml")

    parser = argparse.ArgumentParser(description="Sync YAML config to SSM Parameter Store")
    parser.add_argument("--preview", action="store_true", help="Dry-run mode")
    parser.add_argument("--file", default=default_file, help="YAML file path")
    parser.add_argument("--region", help="AWS region")
    args = parser.parse_args()

    region = args.region or boto3.Session().region_name or "us-east-1"
    print(f"Region: {region}")

    if not sync_to_ssm(args.file, preview=args.preview, region=args.region):
        sys.exit(1)


if __name__ == "__main__":
    main()
