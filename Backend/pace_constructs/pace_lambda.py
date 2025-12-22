# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from aws_cdk import Stack
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_lambda_python_alpha as lambda_python
from cdk_nag import NagPackSuppression, NagSuppressions
from constructs import Construct


class PACEPythonFunction(lambda_python.PythonFunction):
  def __init__(
    self,
    scope: Construct,
    construct_id: str,
    **kwargs,
  ):
    role = iam.Role(
      scope,
      f"{construct_id}ServiceRole",
      assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
    )
    super().__init__(
      scope,
      construct_id,
      role=role,
      **kwargs,
    )

    function_name = self.function_name
    role.attach_inline_policy(_lambda_basic_policy(scope, construct_id, function_name))
    role.attach_inline_policy(_lambda_vpc_policy(scope, construct_id))


class PACEDockerImageFunction(lambda_.DockerImageFunction):
  def __init__(
    self,
    scope: Construct,
    construct_id: str,
    **kwargs,
  ):
    role = iam.Role(
      scope,
      f"{construct_id}ServiceRole",
      assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
    )
    super().__init__(
      scope,
      construct_id,
      role=role,
      **kwargs,
    )

    function_name = self.function_name
    role.attach_inline_policy(_lambda_basic_policy(scope, construct_id, function_name))
    role.attach_inline_policy(_lambda_vpc_policy(scope, construct_id))


def _lambda_basic_policy(scope: Construct, construct_id: str, function_name: str):
  region = Stack.of(scope).region
  account = Stack.of(scope).account

  policy = iam.Policy(
    scope,
    f"{construct_id}LambdaBasicExecPolicy",
    statements=[
      iam.PolicyStatement(
        effect=iam.Effect.ALLOW,
        actions=[
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
        ],
        resources=[
          f"arn:aws:logs:{region}:{account}:log-group:/aws/lambda/{function_name}",
          f"arn:aws:logs:{region}:{account}:log-group:/aws/lambda/{function_name}:*",
        ],
      ),
    ],
  )
  NagSuppressions.add_resource_suppressions(
    construct=policy,
    suppressions=[NagPackSuppression(id="AwsSolutions-IAM5", reason="AWSLambdaBasicExecutionRole")],
  )
  return policy


def _lambda_vpc_policy(
  scope: Construct,
  construct_id: str,
):
  policy = iam.Policy(
    scope,
    f"{construct_id}LambdaVPCExecPolicy",
    statements=[
      iam.PolicyStatement(
        effect=iam.Effect.ALLOW,
        actions=[
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DeleteNetworkInterface",
          "ec2:AssignPrivateIpAddresses",
          "ec2:UnassignPrivateIpAddresses",
        ],
        resources=["*"],
      ),
    ],
  )
  NagSuppressions.add_resource_suppressions(
    construct=policy,
    suppressions=[NagPackSuppression(id="AwsSolutions-IAM5", reason="AWSLambdaVPCAccessExecutionRole")],
  )
  return policy
