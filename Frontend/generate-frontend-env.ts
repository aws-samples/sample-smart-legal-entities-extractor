#!/usr/bin/env tsx

/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

/**
 * Generate Frontend Environment Configuration
 * 
 * This script fetches CloudFormation stack outputs from AWS and generates
 * a .env file for the frontend application.
 * 
 * Usage:
 *   npm run generate:env
 *   
 * Or with custom arguments:
 *   npx tsx generate-frontend-env.ts [stack-name] [output-file] [region]
 * 
 * Arguments:
 *   stack-name: CloudFormation stack name (default: SmartLegalEntityExtractorBackendStack)
 *   output-file: Output file path (default: .env)
 *   region: AWS region (optional, defaults to AWS_REGION env var or us-east-1)
 * 
 * Prerequisites:
 *   - AWS credentials configured (via AWS CLI or environment variables)
 *   - Dependencies installed (npm install)
 * 
 * Examples:
 *   npm run generate:env
 *   npx tsx generate-frontend-env.ts MyStack .env.production us-west-2
 * 
 * Note: TypeScript errors in this file are expected when viewed outside the frontend project.
 *       Copy this file to your frontend project where dependencies will be installed.
 */

import { CloudFormationClient, DescribeStacksCommand } from '@aws-sdk/client-cloudformation';
import { APIGatewayClient, GetApiKeyCommand } from '@aws-sdk/client-api-gateway';
import { writeFileSync } from 'fs';

interface StackOutput {
  OutputKey?: string;
  OutputValue?: string;
}

interface EnvConfig {
  VITE_REGION_NAME: string;
  VITE_COGNITO_USER_POOL_ID: string;
  VITE_COGNITO_USER_POOL_CLIENT_ID: string;
  VITE_COGNITO_IDENTITY_POOL_ID: string;
  VITE_S3_BUCKET_NAME: string;
  VITE_API_GATEWAY_REST_API_ENDPOINT: string;
  VITE_API_GATEWAY_API_KEY: string;
  VITE_API_NAME: string;
  VITE_APP_NAME: string;
}

async function getStackOutputs(stackName: string, region?: string): Promise<Record<string, string>> {
  const client = new CloudFormationClient({ region: region || process.env.AWS_REGION || 'us-east-1' });
  
  try {
    const command = new DescribeStacksCommand({ StackName: stackName });
    const response = await client.send(command);
    
    if (!response.Stacks || response.Stacks.length === 0) {
      throw new Error(`Stack ${stackName} not found`);
    }
    
    const outputs = response.Stacks[0].Outputs || [];
    const outputMap: Record<string, string> = {};
    
    outputs.forEach((output: StackOutput) => {
      if (output.OutputKey && output.OutputValue) {
        outputMap[output.OutputKey] = output.OutputValue;
      }
    });
    
    return outputMap;
  } catch (error) {
    console.error('Error fetching stack outputs:', error);
    throw error;
  }
}

async function getApiKeyValue(apiKeyId: string, region?: string): Promise<string> {
  const client = new APIGatewayClient({ region: region || process.env.AWS_REGION || 'us-east-1' });
  
  try {
    const command = new GetApiKeyCommand({ 
      apiKey: apiKeyId,
      includeValue: true 
    });
    const response = await client.send(command);
    
    return response.value || '';
  } catch (error) {
    console.error('Error fetching API key value:', error);
    throw error;
  }
}

function mapOutputsToEnv(outputs: Record<string, string>, stackName: string, apiKeyValue: string): EnvConfig {
  // Helper to get output value with or without stack prefix
  const getOutput = (key: string): string => {
    return outputs[`${stackName}.${key}`] || outputs[key] || '';
  };
  
  return {
    VITE_REGION_NAME: getOutput('RegionName') || process.env.AWS_REGION || 'us-east-1',
    VITE_COGNITO_USER_POOL_ID: getOutput('CognitoUserPoolId'),
    VITE_COGNITO_USER_POOL_CLIENT_ID: getOutput('CognitoUserPoolClientId'),
    VITE_COGNITO_IDENTITY_POOL_ID: getOutput('CognitoIdentityPoolId'),
    VITE_S3_BUCKET_NAME: getOutput('ContractBucketName'),
    VITE_API_GATEWAY_REST_API_ENDPOINT: getOutput('ApiGatewayUrl'),
    VITE_API_GATEWAY_API_KEY: apiKeyValue,
    VITE_API_NAME: 'RestAPI',
    VITE_APP_NAME: 'Smart Legal Entity Extractor'
  };
}

function generateEnvFile(config: EnvConfig): string {
  return Object.entries(config)
    .map(([key, value]) => `${key}="${value}"`)
    .join('\n') + '\n';
}

async function main() {
  const stackName = process.argv[2] || 'SmartLegalEntityExtractorBackendStack';
  const outputFile = process.argv[3] || '.env';
  const region = process.argv[4];
  
  console.log(`Fetching outputs from stack: ${stackName}`);
  console.log(`Region: ${region || process.env.AWS_REGION || 'us-east-1'}`);
  
  try {
    const outputs = await getStackOutputs(stackName, region);
    
    console.log('\nFound outputs:');
    Object.keys(outputs).forEach(key => {
      console.log(`  - ${key}`);
    });
    
    // Get API key value from API key ID
    const getOutput = (key: string): string => {
      return outputs[`${stackName}.${key}`] || outputs[key] || '';
    };
    
    const apiKeyId = getOutput('ApiKeyId');
    let apiKeyValue = '';
    
    if (apiKeyId) {
      console.log(`\nFetching API key value for ID: ${apiKeyId}`);
      apiKeyValue = await getApiKeyValue(apiKeyId, region);
      console.log(`✓ API key retrieved: ${apiKeyValue.substring(0, 10)}...`);
    } else {
      console.warn('\n⚠️  Warning: ApiKeyId not found in stack outputs');
    }
    
    const envConfig = mapOutputsToEnv(outputs, stackName, apiKeyValue);
    
    // Validate required fields
    const missingFields = Object.entries(envConfig)
      .filter(([key, value]) => !value && key !== 'VITE_API_NAME' && key !== 'VITE_APP_NAME')
      .map(([key]) => key);
    
    if (missingFields.length > 0) {
      console.warn('\n⚠️  Warning: Missing values for:');
      missingFields.forEach(field => console.warn(`  - ${field}`));
    }
    
    const envContent = generateEnvFile(envConfig);
    writeFileSync(outputFile, envContent);
    
    console.log(`\n✅ Successfully generated ${outputFile}`);
    console.log('\nGenerated configuration:');
    console.log(envContent);
    
  } catch (error) {
    console.error('\n❌ Failed to generate .env file');
    process.exit(1);
  }
}

main();
