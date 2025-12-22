# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import sys
import json

import pytest

sys.path.append(
  "backend/lambda/get_job_fn"
)


# Moto with python 3.12+ has a limitation when using multiple executions for the same statemachine...
#  so this test is basically checking that it lists a single execution


def test_it_lists_jobs(monkeypatch, lambda_context, sfn, state_machine, filename, execution):
  # given
  monkeypatch.setenv("STATE_MACHINE_ARN", state_machine["stateMachineArn"])

  import index

  event = {
    "path": "/jobs",
    "httpMethod": "GET",
    "requestContext": {"requestId": "test-list-variable-waits"}
  }

  # when
  ret = index.handler(event, lambda_context)

  # then
  assert ret["statusCode"] == 200

  jobs = json.loads(ret["body"])
  assert isinstance(jobs, list)
  assert len(jobs) == 1

  for job in jobs:
    assert "id" in job
    assert job["s3_key"] == index.sanitize_string(filename)
    assert job["status"] in ["SUCCEEDED", "RUNNING"]
    assert job["start_date"] is not None
    if job["status"] == "SUCCEEDED":
      assert job["end_date"] is not None
    else:
      assert job["end_date"] is None
