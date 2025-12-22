# Contract Data Extractor - Backend

This is the backend REST API for the Contract Data Extractor project, built using AWS CDK and following AWS best practices for security, monitoring, and scalability.

The backend leverages proven PACE (Prototyping and Cloud Engineering) constructs and provides REST API endpoints for contract processing jobs, file management, and job status tracking.

## ⚠️ Important Security Notice

**This is sample code, for non-production usage. You should work with your security and legal teams to meet your organizational security, regulatory and compliance requirements before deployment.**

This sample code is provided for educational and demonstration purposes only. It should not be deployed in production environments without additional security testing, compliance validation, and organizational review.

**GenAI Use Case Classification**: This application performs legal entity extraction from contracts, which is classified as data extraction and analysis. It does not make health, financial, or legal decisions, recommendations, or provide advice. The AI system only extracts and structures existing information from documents provided by users.

## ⚠️ Known Limitations

This initial release has the following acknowledged limitations that should be addressed before production use:

- **AI Confidence Indicators**: Extraction results do not include confidence scores or uncertainty indicators. Users should manually validate all AI-generated outputs.
- **Advanced File Validation**: Basic file validation is implemented, but comprehensive content security scanning and malicious file detection are not included.
- **Enhanced Monitoring and Alerting**: Basic CloudWatch logging is implemented. Organizations should implement security-specific monitoring, alerting, and anomaly detection based on their operational requirements before production deployment.
- **Automated Threat Detection**: The system does not include automated detection of unusual API usage patterns, geographic anomalies, or behavioral analysis for security threats.
- **User Feedback System**: No mechanism for users to provide feedback on extraction quality or report accuracy issues.

For production deployment, evaluate these limitations against your security and operational requirements.

## 🔒 Shared Responsibility Model and Security Recommendations

Please refer to [SECURITY](./SECURITY.md)

**Important**: This sample demonstrates secure configurations, but organizations must implement additional security controls, monitoring, and operational procedures appropriate for their production requirements and compliance obligations. This includes establishing regular IAM policy reviews, access audits, and role cleanup procedures according to your organization's security governance framework.

---

## Prerequisites

In order to deploy this project, you need to have installed:

- [Python](https://www.python.org/downloads/) 3.13 or higher
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html)
- [AWS CDK Toolkit](https://docs.aws.amazon.com/cdk/v2/guide/cli.html)
- [Docker](https://docs.docker.com/engine/install/)

You need to have AWS CLI properly configured with the credentials for your AWS account.

With all installed, run this command to verify your setup:

```shell
$ python3 -V && cdk --version && docker info -f "{{.OperatingSystem}}"
```

An output similar to the following indicates that all is ok to proceed:

```shell
Python 3.13.3
2.1007.0 (build d3f6c3c)
Docker Desktop
```

If any of these commands fails, you can revisit the documentation and check for possible steps you have forgotten to complete. Ensure that your CDK version is using CDK V2, by checking if the second line of the output follows the pattern 2.*.*.

---

## Setup

### 1. Create a virtual environment

```shell
python3 -m venv .venv
```

### 2. Activate your virtual environment

```shell
source .venv/bin/activate
```

If you are on Windows, you would activate the virtualenv like this:

```shell
.venv\Scripts\activate.bat
```

### 3. Install the required dependencies

This project uses `uv` for dependency management:

```shell
uv sync
```

This will install all dependencies and dev dependencies defined in `pyproject.toml`.

### 4. Bootstrap CDK

Run the following command to bootstrap CDK in your AWS account:

```shell
cdk bootstrap
```

### 5. Enable access to Bedrock models

The default model is Anthropic Claude Haiku 4.5, being used in [global cross-region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html) mode. Before deploying, ensure you have access to Claude models.

**Option 1 - Using the provided script (recommended)**:

The script uses dependencies from the main project. Ensure you've run `uv sync` first, then run the script:
```bash
python scripts/enable_anthropic_models.py \
  --company-name "Your Company" \
  --company-website "https://yourcompany.com" \
  --use-cases "Legal entity extraction using AI" \
  --intended-users "0" \
  --industry "Technology"
```
(Or run without arguments for interactive mode)

**Option 2 - Via AWS Console**:
- Go to Amazon Bedrock → Model access
- Click **Enable specific models** and select Anthropic Claude models
- Submit the use case form

By using Claude models, you agree to the [Anthropic EULA](https://aws.amazon.com/legal/bedrock/third-party-models/).

---

## Deployment

### Local Build and Deployment

1. **Important**: If you are deploying in a region other than `us-east-1`, you need to authenticate Docker with AWS Public ECR first:

    ```shell
    aws ecr-public get-login-password --region us-east-1 | docker login --username AWS --password-stdin public.ecr.aws
    ```

    This is required because CDK uses AWS SAM build images from the public ECR registry, which requires authentication via `us-east-1` regardless of your deployment region.

2. Run AWS CDK Toolkit to deploy the Backend stack with the runtime resources.

    ```shell
    uv run cdk deploy --require-approval=never
    ```

3. Any modifications made to the code can be applied to the deployed stack by running the same command again.

    ```shell
    uv run cdk deploy --require-approval=never
    ```

### Expected CDK Deploy Output

After successful deployment, you should see output similar to this:

```shell
✅  SmartLegalEntityExtractorBackendStack

✨  Deployment time: 180.45s

Outputs:
SmartLegalEntityExtractorBackendStack.ApiGatewayUrl = https://xxxxxxxxxx.execute-api.us-west-2.amazonaws.com/api/
SmartLegalEntityExtractorBackendStack.ContractBucketName = smartlegalentityextractorbackendstack-contractbucket12345678-abcdefghijk
SmartLegalEntityExtractorBackendStack.RegionName = us-west-2
SmartLegalEntityExtractorBackendStack.StateMachineArn = arn:aws:states:us-west-2:123456789012:stateMachine:StateMachine703B4B93-ABCDEFGHIJK
SmartLegalEntityExtractorBackendStack.UserPoolClientId = <client id>
SmartLegalEntityExtractorBackendStack.UserPoolId = <user pool id>

Stack ARN:
arn:aws:cloudformation:us-west-2:123456789012:stack/SmartLegalEntityExtractorBackendStack/12345678-1234-1234-1234-123456789012
```

### Load Ontologies

After the first deployment, load the initial ontology files into DynamoDB:

```shell
uv run python scripts/load_ontologies.py
```

If you deployed with a custom stack name:

```shell
python scripts/load_ontologies.py --stack-name MyCustomStackName
# or
STACK_NAME=MyCustomStackName python scripts/load_ontologies.py
```

The ontology files in the `ontologies/` folder will be loaded as version 1. This step is only required on initial setup.

### Cost Tracking

The application uses an **Application Inference Profile** (`SmartLegalEntityExtractorProfile`) to track Bedrock model usage costs. This allows you to:

- View costs specific to this application in AWS Cost Explorer
- Filter billing by the inference profile ARN
- Track usage separately from other Bedrock workloads

To view costs, go to AWS Cost Explorer and filter by the inference profile resource.

## Managing Application Properties

The application uses AWS Systems Manager Parameter Store for configuration, allowing you to change settings without redeploying.

### Using Configuration Scripts

```shell
# Create a new YAML configuration template (first time only)
python scripts/init_app_properties.py

# Preview changes before applying
python scripts/apply_app_properties.py --preview

# Sync YAML configuration to Parameter Store
python scripts/apply_app_properties.py
```

The next extraction job will use the new configuration. No redeployment required.

---

## Sample Contracts

The `samples/` directory contains synthetic contract documents generated for testing and demonstration purposes only. These documents:
- Are entirely fictional and have no legal validity
- Do not represent real entities, agreements, or legal relationships
- Should be used only for testing the extraction functionality
- Must not be used for any production or legal purposes

## Language Detection and Contract Types

The system automatically detects the language of uploaded contract documents and selects the appropriate extraction model and ontology. No manual language specification is required.

### Supported Languages and Contract Types

| Language | Contract Type | Extraction Model |
|----------|---------------|------------------|
| **English** | US Incorporation | `CorporationExtraction` |
| **Portuguese** | BR Sociedade Limitada | `AnalisePoderRepresentante` |

### How It Works

1. **Automatic Detection**: When you submit a document via `POST /jobs`, the system:
   - Analyzes the first page of the PDF using vision-capable LLM
   - Detects whether the document is in English or Portuguese
   - Selects the appropriate ontology and extraction model

2. **Contract Type in Response**: The `GET /jobs/{id}` response includes a `contract_type` field indicating which contract type was detected:
   ```json
   {
     "id": "job-123",
     "status": "SUCCEEDED",
     "contract_type": "us_incorporation",
     "results": { ... }
   }
   ```

3. **Fallback Behavior**: If language detection fails or returns an unexpected result, the system defaults to English (US Incorporation).

### Configuration

Language detection uses a separate LLM configuration that can be tuned independently from entity extraction:

```yaml
# In app_properties.yaml
LanguageDetection/LanguageModelId: "us.amazon.nova-2-lite-v1:0"
LanguageDetection/MaxTokens: 500
```

This allows you to use a faster, cheaper model for language detection while using a more capable model for entity extraction.

---

## User Management

### Setting Up Cognito Authentication

After deploying the backend stack, you'll need to create a user in the Cognito User Pool:

1. **Get your Cognito User Pool ID from the CloudFormation stack outputs:**
   ```shell
   USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name SmartLegalEntityExtractorBackendStack --query "Stacks[0].Outputs[?OutputKey=='UserPoolId'].OutputValue" --output text)
   echo $USER_POOL_ID
   ```

2. **Create a new user:**
   ```shell
   aws cognito-idp admin-create-user \
     --user-pool-id $USER_POOL_ID \
     --username your-username \
     --temporary-password Temp@123456 \
     --message-action SUPPRESS
   ```

3. **Set a permanent password:**
   ```shell
   aws cognito-idp admin-set-user-password \
     --user-pool-id $USER_POOL_ID \
     --username your-username \
     --password YourStrongPassword123! \
     --permanent
   ```

---

## Development

### Install Git Hooks (Recommended)

This project uses modular pre-commit hooks to ensure code quality:

```shell
./install-git-hooks.sh
```

The pre-commit hooks will:
- **License Headers**: Check and add license headers to all files (requires Docker)
- **Ruff Formatting**: Format and lint staged Python files (requires uv)

Each hook runs independently and will auto-fix issues when possible. If changes are made, you'll need to stage them and commit again.

**Note:** The license header check requires Docker to be running. See `hooks/README.md` for details on adding or disabling individual hooks.

### Making Changes

1. **Edit the `backend/backend_stack.py` file** to add new resources to your infrastructure. You can reuse the PACE Constructs defined in `pace_constructs`, or create new custom resources as `.py` files inside the `backend` directory.

2. **Add the code for your AWS Lambda functions** under the `backend/lambda` directory. Use a separate subdirectory for each AWS Lambda function.

3. **Docker container definitions** and other application logic code should be under the `containers` directory.

### Running Tests

The project uses pytest for testing. To run the test suite:

1. Ensure dependencies are installed:
```shell
uv sync
```

2. Run all tests:
```shell
uv run pytest
```

3. Run with verbose output:
```shell
uv run pytest -v
```

5. Run with coverage:
```shell
pytest --cov=backend --cov-report=html
```

---

## Useful CDK Commands

 * `cdk ls`          list all stacks in the app
 * `cdk synth`       emits the synthesized CloudFormation template
 * `cdk deploy`      deploy this stack to your default AWS account/region
 * `cdk diff`        compare deployed stack with current state
 * `cdk destroy`     delete the stack and all resources
 * `cdk docs`        open CDK documentation
