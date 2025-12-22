# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import os

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3
from cdk_nag import NagPackSuppression, NagSuppressions
from constructs import Construct

from backend.extraction_task import ExtractionTask
from backend.state_machine import StateMachine
from pace_constructs import PACEApiGateway, PACEBucket, PACECognito, PACEPythonFunction, PACETable


class BackendStack(Stack):
  """
  Smart Legal Entity Extractor Backend Stack
  """

  DOCUMENTS_FOLDER = "documents"  # Re-adding this constant as it's used in S3 methods

  def __init__(
    self,
    scope: Construct,
    construct_id: str,
    **kwargs,
  ) -> None:
    super().__init__(scope, construct_id, **kwargs)

    # Create a VPC with minimal AZs (2) and public/private subnets with NAT
    self.vpc = ec2.Vpc(
      self,
      "Vpc",
      max_azs=2,
      subnet_configuration=[
        ec2.SubnetConfiguration(name="Public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=25),
        ec2.SubnetConfiguration(
          name="Private",
          subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
          cidr_mask=25,
        ),
      ],
      nat_gateways=1,
      flow_logs={
        "FlowLog": {
          "destination": ec2.FlowLogDestination.to_cloud_watch_logs(),
          "traffic_type": ec2.FlowLogTrafficType.ALL,
        }
      },
    )

    # Create S3 VPC endpoint with least privilege policy
    self._setup_vpc_endpoints()

    # S3 Infrastructure using PACE constructs
    self._setup_s3_infrastructure()

    # Step Functions Infrastructure
    self._setup_step_functions_infrastructure()

    # Authentication & API Gateway
    self._setup_api_infrastructure()

    # Lambda Functions for API handlers
    self._setup_lambda_functions()

    # API Endpoints
    self._setup_api_endpoints()

    # Outputs
    self._setup_outputs()

    # CDK-NAG Suppressions
    self._setup_cdk_nag_suppressions()

  def _setup_s3_infrastructure(self):
    """Set up S3 buckets using PACE constructs"""
    # Contract documents bucket with automatic logging
    self.contract_bucket = PACEBucket(
      self,
      "ContractBucket",
      lifecycle_rules=[
        s3.LifecycleRule(enabled=True, expiration=Duration.days(90)),
      ],
    )

    # Ontology versions table
    self.ontology_table = PACETable(
      self,
      "OntologyVersions",
      partition_key=dynamodb.Attribute(name="ontology_name", type=dynamodb.AttributeType.STRING),
      sort_key=dynamodb.Attribute(name="version", type=dynamodb.AttributeType.NUMBER),
    )

  def _setup_step_functions_infrastructure(self):
    """Set up Step Functions workflow using PACE constructs"""
    self.extraction_task = ExtractionTask(
      self, "ExtractionTask", vpc=self.vpc, input_bucket=self.contract_bucket, ontology_table=self.ontology_table
    )

    self.workflow = StateMachine(self, "StateMachine", vpc=self.vpc, extraction_task=self.extraction_task)

    # self.ecr_api_endpoint.connections.allow_from(self.workflow.task_sg,  ec2.Port.tcp(443))
    # self.ecr_dkr_endpoint.connections.allow_from(self.workflow.task_sg,  ec2.Port.tcp(443))

    # if we provide a cross account role context variable when deploying, we shall have the
    if bedrock_x_account_role := self.node.try_get_context("BEDROCK_X_ACCOUNT_ROLE"):
      iam.Role.from_role_arn(self, "BedrockXAccountRole", bedrock_x_account_role).grant_assume_role(
        self.workflow.execution_role
      )
      self.extraction_task.container_definition.add_environment("BEDROCK_X_ACCOUNT_ROLE", bedrock_x_account_role)

  def _setup_api_infrastructure(self):
    """Set up Cognito and API Gateway using PACE constructs"""

    # Cognito User Pool with PACE security configurations
    self.cognito = PACECognito(
      self,
      "Cognito",
      region=self.region,
    )

    # API Gateway with PACE configurations
    self.api_gateway = PACEApiGateway(
      self,
      "ApiGateway",
      region=self.region,
      user_pool=self.cognito.user_pool,
    )

  def _setup_lambda_functions(self):
    """Create Lambda functions for API handlers using PACE constructs"""

    # Common environment variables for all Lambda functions
    common_env = {
      "LOG_LEVEL": "DEBUG",
      "STATE_MACHINE_ARN": self.workflow.state_machine.state_machine_arn,
      "DOCUMENTS_BUCKET": self.contract_bucket.bucket_name,
      "POWERTOOLS_SERVICE_NAME": "jobs_api",
      "POWERTOOLS_LOG_LEVEL": "INFO",
    }

    powertools_layer = lambda_.LayerVersion.from_layer_version_arn(
      self,
      "PowertoolsLayer",
      layer_version_arn=f"arn:aws:lambda:{Stack.of(self).region}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python313-x86_64:18",
    )

    # POST /jobs - Create new job and start Step Functions execution
    self.jobs_fn = PACEPythonFunction(
      self,
      "JobsApiFn",
      entry=os.path.join(os.path.dirname(__file__), "lambda", "jobs_api_fn"),
      index="index.py",
      handler="handler",
      runtime=lambda_.Runtime.PYTHON_3_13,
      timeout=Duration.minutes(1),
      environment=common_env,
      layers=[powertools_layer],
      vpc=self.vpc,
      vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
      security_groups=[
        ec2.SecurityGroup(
          self,
          "JobsApiFnSecurityGroup",
          vpc=self.vpc,
          description="Security group for Jobs API Lambda function",
          allow_all_outbound=True,
        )
      ],
    )

    # Grant permissions to start Step Functions execution
    self.workflow.state_machine.grant_start_execution(self.jobs_fn.role)
    self.workflow.state_machine.grant_read(self.jobs_fn.role)

    # Add VPC-related permissions for the Lambda function
    self.jobs_fn.role.add_to_policy(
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
      )
    )

  def _setup_api_endpoints(self):
    """Configure API Gateway endpoints"""

    # Job Management Endpoints - capture methods for throttling configuration
    jobs_post_method = self.api_gateway.add_lambda_method(
      resource_path="/jobs",
      http_method="POST",
      lambda_function=self.jobs_fn,
      request_validator=self.api_gateway.request_body_params_validator,
    )

    jobs_get_by_id_method = self.api_gateway.add_lambda_method(
      resource_path="/jobs/{executionArn}",
      http_method="GET",
      lambda_function=self.jobs_fn,
      request_validator=self.api_gateway.request_body_params_validator,
    )

    jobs_list_method = self.api_gateway.add_lambda_method(
      resource_path="/jobs",
      http_method="GET",
      lambda_function=self.jobs_fn,
      request_validator=self.api_gateway.request_body_params_validator,
    )

    # Configure per-method throttling for expensive operations
    # Conservative limits to prevent cost overruns during prototype testing
    # Note: Quotas are per usage plan (500/day total), not per method
    self.api_gateway.configure_method_throttling(
      {
        jobs_post_method: {"rate_limit": 1, "burst_limit": 2},  # POST is most expensive - strict limits
        jobs_get_by_id_method: {"rate_limit": 1, "burst_limit": 10},  # GET by ID - moderate limits
        jobs_list_method: {"rate_limit": 1, "burst_limit": 10},  # List jobs - moderate limits
      }
    )

    # Grant specific S3 permissions to Cognito authenticated users for Amplify Storage
    policy_statement = iam.PolicyStatement(
      effect=iam.Effect.ALLOW,
      actions=[
        "s3:GetObject",  # For downloads
        "s3:PutObject",  # For uploads
        "s3:ListBucket",  # For listing objects (required by Amplify Storage)
      ],
      resources=[
        f"{self.contract_bucket.bucket_arn}/*",  # Root bucket folder - no documents/ prefix
        self.contract_bucket.bucket_arn,  # Bucket-level permissions for ListBucket
      ],
    )
    self.cognito.auth_user_role.add_to_policy(policy_statement)

    # Add CDK-NAG suppression for the necessary wildcard in documents path
    # Apply to the role's default policy which gets created automatically
    NagSuppressions.add_resource_suppressions_by_path(
      stack=Stack.of(self),
      path=f"/{Stack.of(self).stack_name}/Cognito/AuthenticatedUserRole/DefaultPolicy/Resource",
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Wildcard required in S3 resource path to allow Cognito authenticated users to access any document file in the root bucket folder via Amplify Storage.",
        ),
      ],
    )

  def _setup_outputs(self):
    """Set up CloudFormation outputs with short export names to avoid 255 char limit"""

    # Use abbreviated stack name for exports to stay under CloudFormation's 255 char limit
    export_prefix = "SLEE"  # Smart Legal Entity Extractor

    CfnOutput(
      self,
      "RegionName",
      value=self.region,
      export_name=f"{export_prefix}-RegionName",
      description="AWS Region where the stack is deployed",
    )

    CfnOutput(
      self,
      "ApiGatewayUrl",
      value=self.api_gateway.rest_api.url,
      export_name=f"{export_prefix}-ApiGatewayUrl",
      description="API Gateway REST API endpoint URL",
    )

    CfnOutput(
      self,
      "CognitoUserPoolId",
      value=self.cognito.user_pool.user_pool_id,
      export_name=f"{export_prefix}-CognitoUserPoolId",
      description="Cognito User Pool ID for authentication",
    )

    CfnOutput(
      self,
      "CognitoUserPoolClientId",
      value=self.cognito.user_pool_client.user_pool_client_id,
      export_name=f"{export_prefix}-CognitoUserPoolClientId",
      description="Cognito User Pool Client ID for authentication",
    )

    CfnOutput(
      self,
      "CognitoIdentityPoolId",
      value=self.cognito.identity_pool.ref,
      export_name=f"{export_prefix}-CognitoIdentityPoolId",
      description="Cognito Identity Pool ID for AWS credentials",
    )

    CfnOutput(
      self,
      "ContractBucketName",
      value=self.contract_bucket.bucket_name,
      export_name=f"{export_prefix}-ContractBucketName",
      description="S3 bucket name for contract documents",
    )

    CfnOutput(
      self,
      "StateMachineArn",
      value=self.workflow.state_machine.state_machine_arn,
      export_name=f"{export_prefix}-StateMachineArn",
      description="Step Functions state machine ARN for extraction workflow",
    )

    CfnOutput(
      self,
      "OntologyVersionsTableName",
      value=self.ontology_table.table_name,
      export_name=f"{export_prefix}-OntologyVersionsTableName",
      description="DynamoDB table name for ontology versions",
    )

    CfnOutput(
      self,
      "ApiKeyId",
      value=self.api_gateway.api_key.key_id,
      export_name=f"{export_prefix}-ApiKeyId",
      description="API Gateway API Key ID (use 'aws apigateway get-api-key --api-key <id> --include-value --no-cli-pager' to get the actual key value)",
    )


    # Legacy outputs for backward compatibility (deprecated, no exports to avoid conflicts)
    CfnOutput(
      self,
      "UserPoolId",
      value=self.cognito.user_pool.user_pool_id,
      description="[DEPRECATED] Use CognitoUserPoolId instead",
    )

    CfnOutput(
      self,
      "UserPoolClientId",
      value=self.cognito.user_pool_client.user_pool_client_id,
      description="[DEPRECATED] Use CognitoUserPoolClientId instead",
    )

  def _setup_cdk_nag_suppressions(self):
    """Configure CDK-NAG suppressions for security compliance"""

    # Stack-level suppressions
    stack_suppressions = [
      # Add stack-level suppressions as needed
    ]
    NagSuppressions.add_stack_suppressions(
      stack=self,
      suppressions=stack_suppressions,
    )

    # Step Functions execution role suppressions
    NagSuppressions.add_resource_suppressions(
      construct=self.workflow.execution_role,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="S3 wildcard permissions required for Step Functions to access contract documents with dynamic naming patterns. Scoped to specific bucket to limit exposure.",
        ),
      ],
      apply_to_children=True,
    )

    # Lambda function suppressions
    # IAM role suppressions
    NagSuppressions.add_resource_suppressions(
      construct=self.jobs_fn.role,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="Wildcard used to support multiple versions of the state machine and dynamic execution ARNs",
        ),
        NagPackSuppression(
          id="AwsSolutions-IAM5",
          reason="EC2 permissions require wildcard resources to manage network interfaces for Lambda in VPC",
        ),
      ],
      apply_to_children=True,
    )

    # # S3 VPC Endpoint policy suppressions
    # NagSuppressions.add_resource_suppressions_by_path(
    #   stack=Stack.of(self),
    #   path=f"{Stack.of(self).stack_name}/S3VpcEndpoint",
    #   suppressions=[
    #     NagPackSuppression(
    #       id="AwsSolutions-VPC3",
    #       reason="S3 VPC Endpoint is properly secured with a restrictive policy allowing only specific actions on specific resources",
    #     ),
    #   ],
    # )

  def _setup_vpc_endpoints(self):
    """Set up VPC endpoints for secure access to AWS services"""

    # Create S3 VPC endpoint
    self.s3_vpc_endpoint = self.vpc.add_gateway_endpoint(
      "S3VpcEndpoint",
      service=ec2.GatewayVpcEndpointAwsService.S3,
      subnets=[ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS)],
    )
