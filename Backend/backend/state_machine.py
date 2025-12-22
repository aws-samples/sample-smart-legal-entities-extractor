# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from aws_cdk import Duration, RemovalPolicy
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_stepfunctions as sfn
from aws_cdk import aws_stepfunctions_tasks as tasks
from cdk_nag import NagPackSuppression, NagSuppressions
from constructs import Construct

from backend.extraction_task import ExtractionTask


class StateMachine(Construct):
  def __init__(self, scope: Construct, id: str, vpc: ec2.IVpc, extraction_task: ExtractionTask, **kwargs):
    super().__init__(scope, id)

    self.task_sg = ec2.SecurityGroup(self, "ExtractionTaskSecurityGroup", vpc=vpc, description="sg for ecs tasks")

    sfn_extraction_task = tasks.EcsRunTask(
      self,
      "RunFargate",
      integration_pattern=sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
      task_timeout=sfn.Timeout.duration(Duration.hours(1)),
      cluster=extraction_task.cluster,
      task_definition=extraction_task.task_definition,
      assign_public_ip=False,
      security_groups=[self.task_sg],
      subnets=ec2.SubnetSelection(
        subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
      ),
      container_overrides=[
        tasks.ContainerOverride(
          container_definition=extraction_task.container_definition,
          environment=[
            tasks.TaskEnvironmentVariable(name="TASK_TOKEN", value=sfn.JsonPath.task_token),
            tasks.TaskEnvironmentVariable(
              name="TASK_INPUT", value=sfn.JsonPath.json_to_string(sfn.JsonPath.entire_payload)
            ),
          ],
        )
      ],
      launch_target=tasks.EcsFargateLaunchTarget(platform_version=ecs.FargatePlatformVersion.LATEST),
      propagated_tag_source=ecs.PropagatedTagSource.TASK_DEFINITION,
    )

    sfn_extraction_task.add_retry(
      backoff_rate=1.5,
      interval=Duration.minutes(1),
      max_delay=Duration.minutes(5),
      max_attempts=10,
      errors=["States.TaskFailed"],
    )

    state_machine_role = iam.Role(
      self,
      "StateMachineRole",
      assumed_by=iam.ServicePrincipal("states.amazonaws.com"),
      inline_policies={
        "AllowECS": iam.PolicyDocument(
          statements=[
            iam.PolicyStatement(
              actions=[
                "ecs:RunTask",
                "ecs:StopTask",
              ],
              resources=[
                extraction_task.task_definition.task_definition_arn,
              ],
            ),
            iam.PolicyStatement(
              actions=[
                "iam:PassRole",
              ],
              resources=[
                extraction_task.task_role.role_arn,
              ],
            ),
          ],
        ),
      },
    )

    # TODO: we recommend keeping logs in production for auditing purposes, for prototyping we will destroy
    state_machine_logs = logs.LogGroup(
      self,
      "ExtractionStateMachineLogs",
      log_group_name="extraction_state_machine",
      retention=logs.RetentionDays.ONE_MONTH,
      removal_policy=RemovalPolicy.DESTROY,
    )

    state_machine = sfn.StateMachine(
      self,
      "StateMachine",
      definition_body=sfn.DefinitionBody.from_chainable(sfn_extraction_task),
      tracing_enabled=True,
      role=state_machine_role,
      logs=sfn.LogOptions(
        destination=state_machine_logs,
        level=sfn.LogLevel.ALL,
      ),
    )

    state_machine.grant_task_response(extraction_task.task_role)

    self.state_machine = state_machine
    self.execution_role = state_machine_role

    NagSuppressions.add_resource_suppressions(
      state_machine_role,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Wildcard permissions are needed to access ECR and CloudWatch logs",
          applies_to=["Resource::*"],
        ),
      ],
      apply_to_children=True,
    )
