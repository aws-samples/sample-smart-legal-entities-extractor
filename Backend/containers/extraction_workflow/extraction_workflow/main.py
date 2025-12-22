# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import json
import os
from tempfile import NamedTemporaryFile
from typing import Any

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.parser import event_parser
from aws_xray_sdk.core import patch, xray_recorder
from providers.workflow.kg import knowledge_graph_provider
from pydantic import BaseModel

logger = Logger()

# Detect environment
is_ecs = os.getenv('AWS_EXECUTION_ENV') is not None
is_fargate = os.getenv('AWS_FARGATE_VERSION') is not None
xray_context_missing_behavior = os.getenv('XRAY_CONTEXT_MISSING_BEHAVIOR', 'LOG_ERROR')
xray_sampling = os.getenv('XRAY_SAMPLING', 'false').lower() in ['true', 'y', 'yes', '1']

if is_ecs or is_fargate:
  # Running in ECS/Fargate
  logger.info("Configuring X-Ray for ECS on Fargate...")
  plugins = ('ECSPlugin',)
  service = 'extraction-workflow'
  daemon_address = None
else:
  # Running locally (Docker Compose)
  logger.info("Configuring X-Ray for local development...")
  plugins = ()  # No plugins needed for local development
  service = 'extraction-workflow-local'
  daemon_address = os.environ.get('AWS_XRAY_DAEMON_ADDRESS', 'xray-daemon:2000')

xray_recorder.configure(
  # Control behavior when no segment is active
  context_missing=xray_context_missing_behavior,

  # Use ECSPlugin when on ECS, or no plugin when running locally
  plugins=plugins,
  sampling=xray_sampling,
  service=service,

  # X-Ray daemon address - in Fargate with awsvpc networking,
  # the daemon is accessible via localhost:2000
  # This is set via environment variable AWS_XRAY_DAEMON_ADDRESS
  # or defaults to 127.0.0.1:2000
  daemon_address=daemon_address,
)

patch(['requests'])

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
INPUT_BUCKET = os.environ["INPUT_BUCKET"]

boto_session = boto3.session.Session(region_name=AWS_REGION)

s3 = boto_session.client("s3")
stepfunctions = boto_session.client("stepfunctions")


class ExtractionInput(BaseModel):
  s3key: str


@xray_recorder.capture("s3_download")
def download_s3_object(s3key: str) -> str:
  """
  Downloads a s3 file into a named temporary file, and returns the path to the file
  """
  with NamedTemporaryFile(delete=False) as tmp:
    s3.download_fileobj(INPUT_BUCKET, s3key, tmp)
    tmp.flush()  # Ensure all data is written to disk before returning the filename

    logger.info(f"S3 download completed to: {tmp.name}")
    return tmp.name


@event_parser(model=ExtractionInput)  # type: ignore
def run(extraction_input: ExtractionInput, _context: Any | None) -> str:
  logger.info("Starting extraction workflow")
  logger.info(f"Downloading s3 key {extraction_input.s3key}")

  tmp_file = download_s3_object(extraction_input.s3key)
  logger.info("S3 download completed, starting knowledge graph extraction")

  json_extraction = knowledge_graph_provider.run_task(tmp_file)
  logger.info("Knowledge graph extraction completed")

  return json_extraction


def main() -> None:
  task_token = os.environ["TASK_TOKEN"]
  raw_job = os.environ["TASK_INPUT"]

  try:
    xray_recorder.begin_segment("extraction_workflow")
    result = run(json.loads(raw_job), None)

    # Send result back
    stepfunctions.send_task_success(taskToken=task_token, output=result.model_dump_json())
    logger.info("Completed successfully")
  except Exception as e:
    logger.exception(e)
    stepfunctions.send_task_failure(taskToken=task_token, error=str(type(e)), cause=str(e))
  finally:
    xray_recorder.end_segment()


if __name__ == "__main__":
  main()
