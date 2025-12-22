#!/usr/bin/env python3
"""
Script to create a new extraction job via the POST /jobs API.

Usage:
  python scripts/create_extraction_job.py document.pdf
  python scripts/create_extraction_job.py document.pdf --verbose
"""

import argparse
import json
import logging
import os
import sys
import getpass
from urllib.parse import urljoin
from datetime import datetime, timedelta

import boto3
import requests

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def save_token(token):
    """Save token to cache with 1-hour expiry."""
    expiry = datetime.now() + timedelta(hours=1)
    try:
        with open(os.path.join(os.path.dirname(__file__), '.token_cache'), 'w') as f:
            json.dump({'token': token, 'expires_at': expiry.isoformat()}, f)
    except Exception as e:
        logger.debug(f"Could not save token: {e}")


def load_token():
    """Load token from cache if not expired."""
    try:
        cache_file = os.path.join(os.path.dirname(__file__), '.token_cache')
        if os.path.exists(cache_file):
            with open(cache_file, 'r') as f:
                data = json.load(f)
                if datetime.now() < datetime.fromisoformat(data['expires_at']):
                    return data['token']
    except Exception:
        pass
    return None


def get_stack_exports(stack_name, region):
    """Get CloudFormation stack outputs."""
    logger.info(f"Retrieving stack exports: {stack_name}")
    cfn = boto3.client('cloudformation', region_name=region) if region else boto3.client('cloudformation')
    
    try:
        response = cfn.describe_stacks(StackName=stack_name)
        outputs = {}
        for output in response['Stacks'][0].get('Outputs', []):
            outputs[output['OutputKey']] = output['OutputValue']
        return outputs
    except Exception as e:
        logger.error(f"Failed to retrieve stack outputs: {e}")
        sys.exit(1)


def get_api_key_value(api_key_id, region):
    """Get API key value from API Gateway."""
    client = boto3.client('apigateway', region_name=region) if region else boto3.client('apigateway')
    response = client.get_api_key(apiKey=api_key_id, includeValue=True)
    return response['value']


def get_cognito_token(user_pool_id, client_id, username, password, region):
    """Get Cognito ID token."""
    logger.info(f"Authenticating user: {username}")
    client = boto3.client('cognito-idp', region_name=region) if region else boto3.client('cognito-idp')
    
    try:
        response = client.initiate_auth(
            AuthFlow='USER_PASSWORD_AUTH',
            AuthParameters={'USERNAME': username, 'PASSWORD': password},
            ClientId=client_id
        )
        
        if response.get('ChallengeName') == 'NEW_PASSWORD_REQUIRED':
            logger.info("Password change required")
            new_password = getpass.getpass("New password: ")
            confirm = getpass.getpass("Confirm password: ")
            
            if new_password != confirm:
                logger.error("Passwords do not match")
                sys.exit(1)
            
            response = client.respond_to_auth_challenge(
                ClientId=client_id,
                ChallengeName='NEW_PASSWORD_REQUIRED',
                Session=response['Session'],
                ChallengeResponses={'USERNAME': username, 'NEW_PASSWORD': new_password}
            )
        
        return response['AuthenticationResult']['IdToken']
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        sys.exit(1)


def create_job(api_endpoint, token, api_key, s3_key):
    """Create extraction job via POST /jobs."""
    logger.info(f"Creating job for: {s3_key}")

    try:
        response = requests.post(
            urljoin(api_endpoint, "jobs"),
            json={"s3Key": s3_key},
            headers={"Authorization": f"Bearer {token}", "x-api-key": api_key},
            timeout=30
        )
        
        if response.status_code == 200:
            job = response.json()
            logger.info(f"✓ Job created: {job.get('id')}")
            logger.info(f"  Status: {job.get('status')}")
            logger.info(f"  Started: {job.get('start_date')}")
            return True
        else:
            logger.error(f"✗ Failed to create job (HTTP {response.status_code})")
            try:
                logger.error(f"  Response: {response.json()}")
            except:
                logger.error(f"  Response: {response.text}")
            return False
    except Exception as e:
        logger.error(f"Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Create extraction job via API')
    parser.add_argument('document_s3_key', help='S3 key of document to process')
    parser.add_argument('--stack-name', default=os.environ.get('STACK_NAME', 'SmartLegalEntityExtractorBackendStack'), help='Stack name (default: %(default)s)')
    parser.add_argument('--region', default=os.environ.get('AWS_REGION'), help='AWS region (default: %(default)s)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    # Get stack exports
    exports = get_stack_exports(args.stack_name, args.region)
    
    api_endpoint = exports.get('ApiGatewayUrl')
    if not api_endpoint:
        logger.error("API endpoint not found in stack exports")
        sys.exit(1)
    
    # Get API key
    api_key_id = exports.get('ApiKeyId')
    if not api_key_id:
        logger.error("API key not found in stack exports")
        sys.exit(1)
    api_key = get_api_key_value(api_key_id, args.region)
    
    # Get or request token
    token = load_token()
    
    if not token:
        user_pool_id = exports.get('UserPoolId')
        client_id = exports.get('UserPoolClientId')
        
        if not user_pool_id or not client_id:
            logger.error("Cognito configuration not found in stack exports")
            sys.exit(1)
        
        username = input("Username: ")
        password = getpass.getpass("Password: ")
        
        token = get_cognito_token(user_pool_id, client_id, username, password, args.region)
        save_token(token)
    
    # Create job
    success = create_job(api_endpoint, token, api_key, args.document_s3_key)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
