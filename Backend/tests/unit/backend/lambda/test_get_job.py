# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import json
from time import sleep

import pytest


@pytest.fixture
def completed_execution(sfn, execution):
  # wait until the workflow is completed -- needed a better way to do this, but it seems moto does not expose advancing manually
  sleep(2)
  yield execution


def test_it_gets_a_running_job(monkeypatch, lambda_context, execution, filename):
  monkeypatch.setenv("STATE_MACHINE_ARN", "arn:aws:states:us-east-1:123456789012:stateMachine:test")

  import index

  execution_name = execution["executionArn"].split(":")[-1]

  minimal_event = {
    "path": f"/jobs/{execution_name}",
    "httpMethod": "GET",
    "requestContext": {"requestId": "227b78aa-779d-47d4-a48e-ce62120393b8"},  # correlation ID
  }
  # Example of API Gateway REST API request event:
  # https://docs.aws.amazon.com/lambda/latest/dg/services-apigateway.html#apigateway-example-event
  ret = index.handler(minimal_event, lambda_context)

  assert ret["statusCode"] == 200

  response = json.loads(ret["body"])

  assert response["id"] == execution_name
  assert response["status"] == "RUNNING"
  assert response["s3_key"] == filename
  assert response["start_date"] == execution["startDate"].isoformat().replace('+00:00', 'Z')
  assert response["end_date"] == None
  assert response["results"] == None
  assert response["reasoning"] == None


def test_it_gets_a_succeeded_job(monkeypatch, lambda_context, completed_execution, filename, reasoning, extracted_info):
  monkeypatch.setenv("STATE_MACHINE_ARN", "arn:aws:states:us-east-1:123456789012:stateMachine:test")

  import index

  execution_name = completed_execution["executionArn"].split(":")[-1]

  minimal_event = {
    "path": f"/jobs/{execution_name}",
    "httpMethod": "GET",
    "requestContext": {"requestId": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"},
  }

  ret = index.handler(minimal_event, lambda_context)

  assert ret["statusCode"] == 200

  response = json.loads(ret["body"])

  assert response["status"] == "SUCCEEDED"
  assert response["s3_key"] == filename
  assert response["start_date"] == completed_execution["startDate"].isoformat().replace('+00:00', 'Z')
  assert response["end_date"] is not None
  assert response["results"] == json.dumps(extracted_info)
  assert response["reasoning"] == reasoning
