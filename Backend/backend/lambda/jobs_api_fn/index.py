# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import json
import os
import re
from datetime import UTC, datetime, timezone
from typing import TYPE_CHECKING, Any, Dict
from urllib.parse import unquote

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, CORSConfig
from aws_lambda_powertools.logging import correlation_paths
from pydantic import BaseModel, Field, field_validator

if TYPE_CHECKING:
  from mypy_boto3_stepfunctions.client import SFNClient
else:
  SFNClient = object

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]

# Constants for validation
MAX_S3KEY_LENGTH = 1024  # S3 keys can be up to 1024 characters
MAX_METADATA_SIZE = 2048  # Limit metadata size to 2KB
MAX_METADATA_KEY_LENGTH = 128  # Limit metadata key length
MAX_METADATA_VALUE_LENGTH = 256  # Limit metadata value length

logger = Logger()

cors_config = CORSConfig(allow_origin="*", max_age=300)
app = APIGatewayRestResolver(cors=cors_config, enable_validation=True)

sfn: SFNClient = boto3.client("stepfunctions", region_name=AWS_REGION)


class Job(BaseModel):
  id: str
  s3_key: str
  status: str
  start_date: datetime
  end_date: datetime | None = None
  results: str | None = None
  reasoning: str | None = None
  contract_type: str | None = None


class CreateJobRequest(BaseModel):
  s3Key: str = Field(..., max_length=MAX_S3KEY_LENGTH)
  metadata: Dict[str, Any] | None = None
  
  @field_validator('s3Key')
  @classmethod
  def validate_s3key(cls, v):
    if not v or not v.strip():
      raise ValueError('s3Key cannot be empty')
    if len(v) > MAX_S3KEY_LENGTH:
      raise ValueError(f's3Key length exceeds maximum allowed ({MAX_S3KEY_LENGTH})')
    return v
    
  @field_validator('metadata')
  @classmethod
  def validate_metadata(cls, v):
    if v is None:
      return v
      
    # Check overall metadata size
    metadata_str = json.dumps(v)
    if len(metadata_str) > MAX_METADATA_SIZE:
      raise ValueError(f'Metadata size exceeds maximum allowed ({MAX_METADATA_SIZE} bytes)')
      
    # Check individual keys and values
    for key, value in v.items():
      if len(key) > MAX_METADATA_KEY_LENGTH:
        raise ValueError(f'Metadata key length exceeds maximum allowed ({MAX_METADATA_KEY_LENGTH}): {key}')
      
      # For string values, check length
      if isinstance(value, str) and len(value) > MAX_METADATA_VALUE_LENGTH:
        raise ValueError(f'Metadata value length exceeds maximum allowed ({MAX_METADATA_VALUE_LENGTH}) for key: {key}')
        
      # For nested objects, convert to string and check size
      if isinstance(value, (dict, list)):
        value_str = json.dumps(value)
        if len(value_str) > MAX_METADATA_VALUE_LENGTH:
          raise ValueError(f'Nested metadata value size exceeds maximum allowed ({MAX_METADATA_VALUE_LENGTH}) for key: {key}')
          
    return v


def sanitize_string(s: str) -> str:
  """
  Returns a sanitized version of the input string, replacing forbidden characters with underscores.
  """
  # Build a regex character class for forbidden characters
  forbidden = (
    r"\s"  # whitespace
    r"<>[\]{}"  # brackets
    r"\?\*"  # wildcard
    r"\"#%\\\^\|\~\`"  # special characters (note escaping backslash, quotes)
    r"\$&,\;:/"  # more special characters
    r"\x00-\x1F"  # ASCII control characters
    r"\x7F-\x9F"  # more control characters
  )

  pattern = f"[{forbidden}]"

  # Replace all matches with underscore
  sanitized = re.sub(pattern, "_", s)

  return sanitized


def build_execution_arn(state_machine_arn: str, execution_name: str) -> str:
  return state_machine_arn.replace(":stateMachine:", ":execution:") + ":" + execution_name


@app.get("/jobs/<job_id>")
def get_job(job_id: str) -> Job:
  escaped_job_id = unquote(job_id)
  execution_arn = build_execution_arn(STATE_MACHINE_ARN, escaped_job_id)
  describe_execution = sfn.describe_execution(executionArn=execution_arn, includedData="ALL_DATA")

  logger.info(f"DESC RES: {describe_execution}")

  input_payload = json.loads(describe_execution["input"])
  result = json.loads(describe_execution["output"]) if describe_execution.get("output") else {}

  logger.info(result)

  return Job(
    id=describe_execution["executionArn"].split(":")[-1],
    s3_key=input_payload["s3key"],
    start_date=describe_execution["startDate"],
    end_date=describe_execution.get("stopDate"),
    results=json.dumps(result["results"]) if result.get("results") else None,
    reasoning=result.get("reasoning"),
    status=describe_execution["status"],
    contract_type=result.get("contract_type"),
  )


@app.get("/jobs")
def get_jobs() -> list[Job]:
  list_executions = sfn.list_executions(stateMachineArn=STATE_MACHINE_ARN, maxResults=100)
  logger.info(f"JOBS: {list_executions}")

  jobs = [
    Job(
      id=execution["executionArn"].split(":")[-1],
      s3_key=execution["name"][:-16],  # Remove timestamp suffix to get original s3_key
      start_date=execution["startDate"],
      end_date=execution.get("stopDate"),
      status=execution["status"],
    )
    for execution in list_executions["executions"]
  ]

  return jobs


@app.post("/jobs")
def create_job(create_job_request: CreateJobRequest):
  input_payload = json.dumps({
    "s3key": create_job_request.s3Key,
  })

  timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")

  response = sfn.start_execution(
    stateMachineArn=STATE_MACHINE_ARN,
    name=f"{sanitize_string(create_job_request.s3Key)}-{timestamp}",
    input=input_payload,
  )

  return Job(
    id=response["executionArn"].split(":")[-1],
    s3_key=create_job_request.s3Key,
    start_date=response["startDate"],
    status="RUNNING",  # this is an optimistic default, since the start_execution does not inform of the status
  )


@logger.inject_lambda_context(log_event=True, correlation_id_path=correlation_paths.API_GATEWAY_REST)
def handler(event, context):
  """
  GET /jobs/{executionArn} endpoint handler

  Retrieves job status and results using Step Functions execution ARN.
  Execution ARN serves as the job identifier.
  """
  return app.resolve(event, context)
