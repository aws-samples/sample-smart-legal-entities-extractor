# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from cdk_nag import NagPackSuppression, NagSuppressions
from constructs import Construct


class ExtractionTask(Construct):
  def __init__(
    self, scope: Construct, construct_id: str, vpc: ec2.IVpc, input_bucket: s3.IBucket, ontology_table: dynamodb.ITable
  ):
    super().__init__(scope, construct_id)

    aws_region_name = Stack.of(self).region
    account_id = Stack.of(self).account

    # Create ECS Cluster with Container Insights enabled
    cluster = ecs.Cluster(
      self, "ContractDataExtractor", vpc=vpc, container_insights=True, enable_fargate_capacity_providers=True
    )

    # Define default capacity provider strategy to use FARGATE_SPOT for cost savings
    cluster.add_default_capacity_provider_strategy([
      ecs.CapacityProviderStrategy(
        capacity_provider="FARGATE",
        weight=1
      )
    ])

    # Configure the cluster to use PRIVATE_ISOLATED subnets
    cluster.vpc_subnets = ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS)

    task_execution_role = iam.Role(
      self,
      "TaskExecutionRole",
      assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
    )

    # Add specific permissions instead of using managed policy
    task_execution_role.add_to_policy(
      iam.PolicyStatement(
        actions=[
          "ecr:GetAuthorizationToken",
          "ecr:BatchCheckLayerAvailability",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
        ],
        resources=["*"],  # ECR GetAuthorizationToken doesn't support resource-level permissions
      )
    )

    task_execution_role.add_to_policy(
      iam.PolicyStatement(
        actions=["logs:CreateLogStream", "logs:PutLogEvents"],
        resources=[f"arn:aws:logs:{aws_region_name}:{account_id}:log-group:/aws/ecs/*"],
      )
    )

    task_role = iam.Role(self, "TaskRole", assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"))

    # Allow access to system inference profiles (cross-region) for Nova and Claude models
    task_role.add_to_policy(
      iam.PolicyStatement(
        actions=[
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream",
          "bedrock:GetInferenceProfile",
        ],
        resources=[
          f"arn:aws:bedrock:us-east-1:{account_id}:inference-profile/us.amazon.nova-*",
          f"arn:aws:bedrock:us-east-1:{account_id}:inference-profile/us.anthropic.claude-*",
        ],
      )
    )

    task_role.add_to_policy(
      iam.PolicyStatement(
        actions=[
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream",
        ],
        resources=[
          "arn:aws:bedrock:*::foundation-model/amazon.nova-*",
          "arn:aws:bedrock:*::foundation-model/anthropic.claude-*",
        ],
      )
    )

    # ADD: X-Ray permissions to task role
    task_role.add_to_policy(
      iam.PolicyStatement(
        actions=[
          "xray:PutTraceSegments",
          "xray:PutTelemetryRecords",
          "xray:GetSamplingRules",
          "xray:GetSamplingTargets",
        ],
        resources=["*"],
      ),
    )

    # Allow reading app properties from SSM Parameter Store
    task_role.add_to_policy(
      iam.PolicyStatement(
        actions=["ssm:GetParameter"],
        resources=[f"arn:aws:ssm:{Stack.of(self).region}:{Stack.of(self).account}:parameter/SmartLegalEntityExtractor/*"],
      ),
    )

    input_bucket.grant_read(task_role)

    log_group = logs.LogGroup(
      self,
      "ExtractionWorkflowLogGroup",
      retention=logs.RetentionDays.FIVE_DAYS,  # TODO: in prod you should consider your needs for retention
      removal_policy=RemovalPolicy.DESTROY,  # TODO: in prod it might be better to retain, for auditing purposes
    )

    task_definition = ecs.FargateTaskDefinition(
      self,
      "TaskDefinition",
      execution_role=task_execution_role,
      task_role=task_role,
      memory_limit_mib=2048,
      cpu=1024,
    )

    # ADD: X-Ray sidecar container first
    xray_container = task_definition.add_container(
      "XRayDaemon",
      image=ecs.ContainerImage.from_registry("public.ecr.aws/xray/aws-xray-daemon:latest"),
      cpu=32,
      memory_limit_mib=128,
      essential=True,
      port_mappings=[
        ecs.PortMapping(
          container_port=2000,
          protocol=ecs.Protocol.UDP,
        )
      ],
      environment={
        "AWS_REGION": aws_region_name,
      },
      logging=ecs.LogDrivers.aws_logs(
        stream_prefix="xray_daemon",
        log_group=log_group
      ),
    )

    # MODIFY: Update main container with X-Ray configuration and inference profile
    container_definition = task_definition.add_container(
      "Container",
      image=ecs.ContainerImage.from_asset("containers/extraction_workflow"),
      memory_limit_mib=1920,
      logging=ecs.LogDrivers.aws_logs(stream_prefix="extraction_workflow", log_group=log_group),
      essential=True,
      environment={
        "AWS_REGION": aws_region_name,
        "POWERTOOLS_SERVICE_NAME": "extraction_task",
        "POWERTOOLS_LOG_LEVEL": "INFO",
        "INPUT_BUCKET": input_bucket.bucket_name,
        "AWS_XRAY_DAEMON_ADDRESS": "127.0.0.1:2000",
        "AWS_XRAY_TRACING_NAME": "extraction_workflow",
        "AWS_XRAY_CONTEXT_MISSING": "LOG_ERROR",
        "AWS_XRAY_SDK_ENABLED": "true",
        "ONTOLOGY_NAME": "articles_incorporation_ontology_pt_br",
        "SHAPES_NAME": "articles_incorporation_shapes_pt_br",
        "ONTOLOGY_TABLE_NAME": ontology_table.table_name,
        "ENABLE_EXTENDED_THINKING": "false",  # Set to "true" to enable extended thinking mode
      },
    )

    # Grant read access to ontology table
    ontology_table.grant_read_data(task_role)

    container_definition.add_container_dependencies(
      ecs.ContainerDependency(
        container=xray_container,
        condition=ecs.ContainerDependencyCondition.START
      )
    )

    self.cluster = cluster
    self.task_role = task_role
    self.task_definition = task_definition
    self.container_definition = container_definition
    self.xray_container = xray_container

    # Nag Suppressions

    NagSuppressions.add_resource_suppressions(
      task_execution_role,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Wildcard permissions are needed to access ECR and CloudWatch logs",
          applies_to=[
            "Resource::*",
            "Resource::arn:aws:logs:<AWS::Region>:<AWS::AccountId>:log-group:/aws/ecs/*",
          ],
        ),
      ],
      apply_to_children=True,
    )

    NagSuppressions.add_resource_suppressions(
      task_role,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Wildcard permissions are needed for X-Ray",
          applies_to=[
            "Resource::*",
          ],
        ),
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="This task can read from arbitrary files within the contract bucket",
          applies_to=[
            "Action::s3:GetBucket*",
            "Action::s3:GetObject*",
            "Action::s3:List*",
            "Resource::<ContractBucketFE738A79.Arn>/*",
          ],
        ),
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Allow invoking any Nova or Claude model via system inference profiles for flexibility in model selection",
          applies_to=[
            "Resource::arn:aws:bedrock:us-east-1:<AWS::AccountId>:inference-profile/us.amazon.nova-*",
            "Resource::arn:aws:bedrock:us-east-1:<AWS::AccountId>:inference-profile/us.anthropic.claude-*",
            "Resource::arn:aws:bedrock:*::foundation-model/amazon.nova-*",
            "Resource::arn:aws:bedrock:*::foundation-model/anthropic.claude-*",
          ],
        ),
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Allow reading any app property parameter under the application namespace",
          applies_to=[
            "Resource::arn:aws:ssm:<AWS::Region>:<AWS::AccountId>:parameter/SmartLegalEntityExtractor/*",
          ],
        ),
      ],
      apply_to_children=True,
    )

    NagSuppressions.add_resource_suppressions(
      task_definition,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-ECS2",
          reason="No secrets are needed to be passed to the container",
        ),
      ],
    )
