# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import boto3
import os
import pytest
from moto import mock_aws

import sys
sys.path.append("containers/extraction_workflow")

from repository import DynamoDBOntologyRepository


@pytest.fixture
def aws_credentials():
  os.environ["AWS_ACCESS_KEY_ID"] = "testing"
  os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
  os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def dynamodb_table(aws_credentials):
  with mock_aws():
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    table = dynamodb.create_table(
      TableName="TestOntologyVersions",
      KeySchema=[
        {"AttributeName": "ontology_name", "KeyType": "HASH"},
        {"AttributeName": "version", "KeyType": "RANGE"},
      ],
      AttributeDefinitions=[
        {"AttributeName": "ontology_name", "AttributeType": "S"},
        {"AttributeName": "version", "AttributeType": "N"},
      ],
      BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    yield table


@pytest.fixture
def repo(dynamodb_table):
  return DynamoDBOntologyRepository(table_name="TestOntologyVersions")


def test_find_latest_returns_none_when_empty(repo):
  result = repo.find_latest("nonexistent")
  assert result is None


def test_save_creates_version_1(repo):
  version = repo.save("test_ontology", "content v1")
  assert version == 1


def test_save_increments_version(repo):
  repo.save("test_ontology", "content v1")
  version = repo.save("test_ontology", "content v2")
  assert version == 2


def test_find_latest_returns_latest_version(repo):
  repo.save("test_ontology", "content v1")
  repo.save("test_ontology", "content v2")

  result = repo.find_latest("test_ontology")

  assert result == (2, "content v2")


def test_find_by_version_returns_content(repo):
  repo.save("test_ontology", "content v1")
  repo.save("test_ontology", "content v2")

  result = repo.find_by_version("test_ontology", 1)

  assert result == "content v1"


def test_find_by_version_returns_none_for_missing(repo):
  result = repo.find_by_version("test_ontology", 99)
  assert result is None


def test_list_versions(repo):
  repo.save("test_ontology", "v1")
  repo.save("test_ontology", "v2")
  repo.save("test_ontology", "v3")

  versions = repo.list_versions("test_ontology")

  assert sorted(versions) == [1, 2, 3]
