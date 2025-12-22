# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import boto3
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from moto import mock_aws
import os
import pytest
import re
import sys

sys.path.append(
  "backend/lambda/jobs_api_fn"
)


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


@dataclass
class LambdaContext:
  function_name: str = "test"
  memory_limit_in_mb: int = 128
  invoked_function_arn: str = "arn:aws:lambda:eu-west-1:123456789012:function:test"
  aws_request_id: str = "test-request-id"


@pytest.fixture
def lambda_context() -> LambdaContext:
  return LambdaContext()


@pytest.fixture(scope="function")
def aws_credentials():
  """Mocked AWS Credentials for moto."""
  os.environ["AWS_ACCESS_KEY_ID"] = "testing"
  os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
  os.environ["AWS_SECURITY_TOKEN"] = "testing"
  os.environ["AWS_SESSION_TOKEN"] = "testing"
  os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def reasoning(faker):
  return faker.text()


@pytest.fixture
def extracted_info(faker):
  return faker.text()


@pytest.fixture
def timed_definition(reasoning, extracted_info):
  return json.dumps({
    "Comment": "A state machine with a Wait followed by a Pass that outputs a result.",
    "StartAt": "WaitState",
    "States": {
      "WaitState": {
        "Type": "Wait",
        "Seconds": 1,
        "Next": "OutputState"
      },
      "OutputState": {
        "Type": "Pass",
        "Result": {
          "reasoning": reasoning,
          "results": extracted_info
        },
        "End": True
      }
    }
  })


@pytest.fixture
def filename():
  return "2 - contrato social nome com Ácêntös.pdf"


@pytest.fixture
def role_arn():
  return "arn:aws:iam::241803840483:role/unknown_sf_role"


@pytest.fixture(scope="function")
def sfn(aws_credentials):
  """
  Return a mocked S3 client
  """
  with mock_aws(config={"stepfunctions": {"execute_state_machine": True}}):
    yield boto3.client("stepfunctions", region_name="us-east-1")


@pytest.fixture
def state_machine(sfn, role_arn, timed_definition):
  return sfn.create_state_machine(
    name="test",
    definition=timed_definition,
    roleArn=role_arn,
  )


@pytest.fixture
def execution(sfn, state_machine, filename):
  input_payload = json.dumps({"s3key": filename})
  timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

  exe = sfn.start_execution(stateMachineArn=state_machine["stateMachineArn"], input=input_payload, name=f"{sanitize_string(filename)}-{timestamp}")

  yield exe
