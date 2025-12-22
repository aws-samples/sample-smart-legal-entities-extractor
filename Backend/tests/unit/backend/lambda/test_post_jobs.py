# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import sys
import json

import pytest

sys.path.append(
  "backend/lambda/get_job_fn"
)


def test_it_can_create_jobs(monkeypatch, lambda_context, sfn, state_machine, filename):
  # given
  monkeypatch.setenv("STATE_MACHINE_ARN", state_machine["stateMachineArn"])

  import index

  event = {
    "path": "/jobs",
    "httpMethod": "POST",
    "body": json.dumps({"s3Key": filename}),
    "requestContext": {"requestId": "test-create-new-execution"}
  }

  # when
  ret = index.handler(event, lambda_context)

  # then
  assert ret["statusCode"] == 200

  job = json.loads(ret["body"])

  assert "id" in job
  assert job["s3_key"] == filename
  assert job["status"] == "RUNNING"
  assert job["start_date"] is not None

  executions = sfn.list_executions(stateMachineArn=state_machine["stateMachineArn"])["executions"]

  assert len(executions) == 1
  assert executions[0]["name"][:-16] == index.sanitize_string(filename)
