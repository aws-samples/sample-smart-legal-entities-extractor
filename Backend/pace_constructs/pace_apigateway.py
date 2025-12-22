# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

import builtins
import typing

from aws_cdk import aws_apigateway as apigateway
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_lambda
from aws_cdk import aws_logs as logs
from aws_cdk import aws_wafv2 as waf
from aws_cdk.aws_apigateway import Integration, MethodResponse
from cdk_nag import NagPackSuppression, NagSuppressions
from constructs import Construct


class PACEApiGateway(Construct):
  def __init__(
    self,
    scope: Construct,
    construct_id: str,
    region: str,
    user_pool: cognito.UserPool,
    **kwargs,
  ):
    super().__init__(scope, construct_id, **kwargs)

    self.cognito_authorizer = apigateway.CognitoUserPoolsAuthorizer(
      self,
      "CognitoUserPoolAuthorizer",
      cognito_user_pools=[user_pool],
    )

    self.log_group = logs.LogGroup(self, "LogGroup")

    self.rest_api = apigateway.RestApi(
      self,
      "RestApi",
      cloud_watch_role=True,
      default_cors_preflight_options=apigateway.CorsOptions(
        allow_origins=apigateway.Cors.ALL_ORIGINS,
        allow_methods=apigateway.Cors.ALL_METHODS,
        allow_headers=[*apigateway.Cors.DEFAULT_HEADERS, "Access-Control-Allow-Origin"],
      ),
      deploy_options=apigateway.StageOptions(
        logging_level=apigateway.MethodLoggingLevel.INFO,
        access_log_destination=apigateway.LogGroupLogDestination(self.log_group),
        access_log_format=apigateway.AccessLogFormat.clf(),
        tracing_enabled=True,
        data_trace_enabled=False,
        stage_name="api",
      ),
      # endpoint_export_name removed - managed at stack level for cleaner output names
      # endpoint_export_name=f"{Stack.of(self).stack_name}{construct_id}RestApiEndpoint",
    )

    self.request_body_validator = apigateway.RequestValidator(
      self,
      "RequestBodyValidator",
      rest_api=self.rest_api,
      request_validator_name="Validate body",
      validate_request_body=True,
      validate_request_parameters=False,
    )

    # Choose a validator based on your needs

    self.request_params_validator = apigateway.RequestValidator(
      self,
      "RequestParametersValidator",
      rest_api=self.rest_api,
      request_validator_name="Validate query string parameters",
      validate_request_body=False,
      validate_request_parameters=True,
    )

    self.request_body_params_validator = apigateway.RequestValidator(
      self,
      "RequestBodyParametersValidator",
      rest_api=self.rest_api,
      request_validator_name="Validate body and query string parameters",
      validate_request_body=True,
      validate_request_parameters=True,
    )

    self.web_acl = waf.CfnWebACL(
      self,
      "WebACL",
      scope="REGIONAL",
      default_action=waf.CfnWebACL.DefaultActionProperty(
        allow=waf.CfnWebACL.AllowActionProperty(),
      ),
      visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
        cloud_watch_metrics_enabled=True,
        sampled_requests_enabled=True,
        metric_name=construct_id + "-WebACL",
      ),
      rules=[
        waf.CfnWebACL.RuleProperty(
          name="AWSManagedRules",
          priority=0,
          statement=waf.CfnWebACL.StatementProperty(
            managed_rule_group_statement=waf.CfnWebACL.ManagedRuleGroupStatementProperty(
              vendor_name="AWS",
              name="AWSManagedRulesCommonRuleSet",
              excluded_rules=[],
            )
          ),
          override_action=waf.CfnWebACL.OverrideActionProperty(
            none={},
          ),
          visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
            cloud_watch_metrics_enabled=True,
            sampled_requests_enabled=True,
            metric_name=construct_id + "-WebACL-AWSManagedRules",
          ),
        )
      ],
    )

    self.web_acl_assoc = waf.CfnWebACLAssociation(
      self,
      "WebACLAssociation",
      web_acl_arn=self.web_acl.attr_arn,
      resource_arn=f"arn:aws:apigateway:{region}::/restapis/{self.rest_api.rest_api_id}/stages/{self.rest_api.deployment_stage.stage_name}",
    )

    NagSuppressions.add_resource_suppressions(
      construct=self.rest_api,
      suppressions=[
        NagPackSuppression(
          id="AwsSolutions-IAM4",
          reason="AmazonAPIGatewayPushToCloudWatchLogs",
          applies_to=["Policy::arn:<AWS::Partition>:iam::aws:policy/service-role/AmazonAPIGatewayPushToCloudWatchLogs"],
        ),
      ],
      apply_to_children=True,
    )

    # Create Usage Plan for throttling (no API key required)
    # Conservative limits for prototype to prevent cost overruns
    self.usage_plan = apigateway.UsagePlan(
      self,
      "UsagePlan",
      name=f"{construct_id}-usage-plan",
      description="Usage plan with throttling and quota limits",
      throttle=apigateway.ThrottleSettings(
        rate_limit=1,  # 1 request per second overall (conservative for expensive operations)
        burst_limit=10,  # burst capacity of 10
      ),
      quota=apigateway.QuotaSettings(
        limit=500,  # 500 requests per day (combined across all methods)
        period=apigateway.Period.DAY,
      ),
      api_stages=[apigateway.UsagePlanPerApiStage(api=self.rest_api, stage=self.rest_api.deployment_stage)],
    )

    # Create a single API key for the application
    self.api_key = self.rest_api.add_api_key(
      "ApiKey",
      api_key_name=f"{construct_id}-api-key",
      description="API key for frontend application",
    )

    # Associate API key with usage plan
    self.usage_plan.add_api_key(self.api_key)

  def add_method(
    self,
    resource_path: str,
    http_method: str,
    request_validator: apigateway.RequestValidator,
    request_parameters: typing.Mapping[str, bool] | None = None,
    integration: Integration | None = None,
    method_responses: typing.Sequence[typing.Union["MethodResponse", dict[builtins.str, typing.Any]]] | None = None,
  ) -> apigateway.Method:
    path_parts = list(filter(bool, resource_path.split("/")))
    resource = self.rest_api.root
    for path_part in path_parts:
      child_resource = resource.get_resource(path_part)
      if not child_resource:
        child_resource = resource.add_resource(path_part)
      resource = child_resource

    method = resource.add_method(
      http_method=http_method,
      integration=integration,
      authorizer=self.cognito_authorizer,
      authorization_type=apigateway.AuthorizationType.COGNITO,
      api_key_required=True,  # Require API key for quota enforcement
      request_parameters=request_parameters,
      request_validator=request_validator,
      method_responses=method_responses,
    )

    return method

    # Add Cognito auth to all methods except OPTIONS to allow for CORS header lookups
    for method in self.rest_api.methods:
      resource = method.node.find_child("Resource")
      if method.http_method == "OPTIONS":
        resource.add_property_override("AuthorizationType", apigateway.AuthorizationType.NONE)
        NagSuppressions.add_resource_suppressions(
          construct=resource,
          suppressions=[
            NagPackSuppression(
              id="AwsSolutions-COG4",
              reason="OPTIONS method for CORS pre-flight should not use authorization",
            ),
            NagPackSuppression(
              id="AwsSolutions-APIG4",
              reason="OPTIONS method for CORS pre-flight should not use authorization",
            ),
          ],
        )
      else:
        resource.add_property_override("AuthorizationType", apigateway.AuthorizationType.COGNITO)
        resource.add_property_override("AuthorizerId", self.cognito_authorizer.authorizer_id)

  def configure_method_throttling(self, throttle_config: typing.Mapping[apigateway.Method, typing.Mapping[str, int]]):
    """
    Configure per-method throttling using stage-level method settings.

    Note: Per-method throttling in usage plans requires API keys. Since this API uses
    Cognito authentication, we use stage-level method settings instead, which apply
    to all requests regardless of authentication method.

    Args:
        throttle_config: Dictionary mapping Method objects to throttle settings
                        Example: {
                            method: {"rate_limit": 1, "burst_limit": 10}
                        }
    """
    # Get the underlying CFN stage resource
    cfn_stage = self.rest_api.deployment_stage.node.default_child

    # Build method settings for each method
    method_settings = []
    for method, limits in throttle_config.items():
      # Get resource path and HTTP method
      resource_path = method.resource.path
      http_method = method.http_method

      method_settings.append(
        {
          "ResourcePath": resource_path,
          "HttpMethod": http_method,
          "ThrottlingBurstLimit": limits["burst_limit"],
          "ThrottlingRateLimit": limits["rate_limit"],
        }
      )

    # Apply method settings to the stage
    if method_settings:
      cfn_stage.add_property_override("MethodSettings", method_settings)

  def add_lambda_method(
    self,
    resource_path: str,
    http_method: str,
    lambda_function: aws_lambda.Function,
    request_validator: apigateway.RequestValidator,
  ) -> apigateway.Method:
    return self.add_method(
      resource_path=resource_path,
      http_method=http_method,
      request_validator=request_validator,
      integration=apigateway.LambdaIntegration(lambda_function),
    )

  def add_s3_method(
    self,
    resource_path: str,
    http_method: str,
    request_validator: apigateway.RequestValidator,
    execution_role: any,
    bucket_name: str,
    bucket_folder: str,
  ) -> apigateway.Method:
    s3_apigw_integration = apigateway.AwsIntegration(
      service="s3",
      integration_http_method=http_method,
      path=f"{bucket_name}/{bucket_folder}/{{key}}",
      options={
        "credentials_role": execution_role,
        "integration_responses": [
          apigateway.IntegrationResponse(
            status_code="200",
            response_parameters={
              "method.response.header.Content-Type": "integration.response.header.Content-Type",
              "method.response.header.Access-Control-Allow-Origin": "'*'",
            },
          )
        ],
        "request_parameters": {
          "integration.request.path.key": "method.request.path.key",
        },
      },
    )

    return self.add_method(
      resource_path=resource_path,
      http_method=http_method,
      request_validator=request_validator,
      integration=s3_apigw_integration,
      request_parameters={
        "method.request.path.key": True,
        "method.request.header.Content-Type": True,
      },
      method_responses=[
        apigateway.MethodResponse(
          status_code="200",
          response_parameters={
            "method.response.header.Content-Type": True,
            "method.response.header.Access-Control-Allow-Origin": True,
          },
        )
      ],
    )
