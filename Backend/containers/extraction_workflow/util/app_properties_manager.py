"""Application Properties Manager - reads config from SSM Parameter Store."""

import os

import boto3
from aws_lambda_powertools import Logger

logger = Logger(child=True)


class AppPropertiesManager:
    """Manages application properties from AWS Systems Manager Parameter Store."""

    def __init__(self, region: str | None = None):
        self.region = region or os.environ.get("AWS_REGION", "us-east-1")
        self.ssm = boto3.client("ssm", region_name=self.region)
        self.base_path = "/SmartLegalEntityExtractor"

    def get_parameter(self, name: str, task_name: str | None = None, default: str | None = None) -> str:
        """
        Get parameter with hierarchical lookup.

        Args:
            name: Parameter name (e.g., 'LanguageModelId')
            task_name: Optional task name for task-specific override
            default: Default value if not found

        Returns:
            Parameter value or default

        Raises:
            ValueError: If parameter not found and no default provided
        """
        logger.info(f"Getting parameter: {name}, task_name: {task_name}")
        
        # Try task-specific first
        if task_name:
            try:
                path = f"{self.base_path}/{task_name}/{name}"
                value = self.ssm.get_parameter(Name=path)["Parameter"]["Value"]
                logger.info(f"Found task-specific parameter at {path}")
                return value
            except self.ssm.exceptions.ParameterNotFound:
                logger.debug(f"Task-specific parameter not found at {path}")

        # Try global
        try:
            path = f"{self.base_path}/{name}"
            value = self.ssm.get_parameter(Name=path)["Parameter"]["Value"]
            logger.info(f"Found global parameter at {path}")
            return value
        except self.ssm.exceptions.ParameterNotFound:
            if default is not None:
                logger.info(f"Parameter {name} not found, using default: {default}")
                return default
            logger.error(f"Parameter {name} not found and no default provided")
            raise ValueError(f"Parameter {name} not found and no default provided")
