#!/usr/bin/env python3
"""
Script to test API Gateway throttling limits by sending requests at a specified rate.

Usage:
  python scripts/test_throttling.py --tps 2 --username user@example.com --password mypass
  python scripts/test_throttling.py --tps 5 --requests 20 --verbose
"""

import argparse
import getpass
import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from urllib.parse import urljoin

import boto3
import requests

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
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
            with open(cache_file) as f:
                data = json.load(f)
                if datetime.now() < datetime.fromisoformat(data['expires_at']):
                    return data['token']
    except Exception:
        pass
    return None


def get_stack_exports(stack_name, region):
    """Get CloudFormation stack exports."""
    logger.info(f"Retrieving stack exports for: {stack_name}")
    cfn = boto3.client('cloudformation', region_name=region) if region else boto3.client('cloudformation')

    try:
        response = cfn.list_exports()
        exports = {}

        # Try multiple prefixes (full stack name, SLEE-, etc.)
        prefixes = [stack_name, 'SLEE-', 'SmartLegalEntityExtractorBackendStack']

        for export in response.get('Exports', []):
            for prefix in prefixes:
                if export['Name'].startswith(prefix):
                    key = export['Name'].replace(prefix, '')
                    exports[key] = export['Value']
                    break

        if not exports:
            logger.error(f"No exports found with prefixes: {prefixes}")
            logger.info("Available exports:")
            for export in response.get('Exports', [])[:10]:
                logger.info(f"  - {export['Name']}")

        return exports
    except Exception as e:
        logger.error(f"Failed to retrieve stack exports: {e}")
        sys.exit(1)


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


def make_request(api_endpoint, token, request_num, api_key=None):
    """Make a single GET /jobs request."""
    start_time = time.time()

    try:
        headers = {"Authorization": f"Bearer {token}"}
        if api_key:
            headers["x-api-key"] = api_key

        response = requests.get(
            urljoin(api_endpoint, "jobs"),
            headers=headers,
            timeout=10
        )

        elapsed = time.time() - start_time

        return {
            'request_num': request_num,
            'status_code': response.status_code,
            'elapsed': elapsed,
            'throttled': response.status_code == 429,
            'success': response.status_code == 200,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        elapsed = time.time() - start_time
        return {
            'request_num': request_num,
            'status_code': 0,
            'elapsed': elapsed,
            'throttled': False,
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


def run_throttle_test(api_endpoint, token, tps, total_requests, api_key=None):
    """Run throttling test by sending requests at specified TPS."""
    logger.info(f"Starting throttle test: {tps} TPS, {total_requests} total requests")
    logger.info("Expected throttling after burst limit (10 requests)")
    logger.info("Note: Sending requests as fast as possible to test burst limit")
    if api_key:
        logger.info(f"Using API key: {api_key[:10]}...")
    logger.info("-" * 80)

    results = []

    # Use ThreadPoolExecutor for concurrent requests
    # Send all requests simultaneously to test burst limit
    with ThreadPoolExecutor(max_workers=min(total_requests, 30)) as executor:
        futures = []

        # Submit all requests at once
        for i in range(total_requests):
            future = executor.submit(make_request, api_endpoint, token, i + 1, api_key)
            futures.append(future)

        # Collect results
        for future in as_completed(futures):
            result = future.result()
            results.append(result)

            # Log result
            status_icon = "✓" if result['success'] else ("⚠" if result['throttled'] else "✗")
            status_msg = f"HTTP {result['status_code']}" if result['status_code'] else "ERROR"

            if result['throttled']:
                logger.warning(f"{status_icon} Request {result['request_num']:3d}: {status_msg} - THROTTLED ({result['elapsed']:.3f}s)")
            elif result['success']:
                logger.info(f"{status_icon} Request {result['request_num']:3d}: {status_msg} ({result['elapsed']:.3f}s)")
            else:
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"{status_icon} Request {result['request_num']:3d}: {status_msg} - {error_msg}")

    return results


def print_summary(results):
    """Print test summary statistics."""
    logger.info("-" * 80)
    logger.info("Test Summary:")

    total = len(results)
    successful = sum(1 for r in results if r['success'])
    throttled = sum(1 for r in results if r['throttled'])
    errors = sum(1 for r in results if not r['success'] and not r['throttled'])

    avg_elapsed = sum(r['elapsed'] for r in results) / total if total > 0 else 0

    logger.info(f"  Total requests:     {total}")
    logger.info(f"  Successful (200):   {successful} ({successful/total*100:.1f}%)")
    logger.info(f"  Throttled (429):    {throttled} ({throttled/total*100:.1f}%)")
    logger.info(f"  Errors:             {errors} ({errors/total*100:.1f}%)")
    logger.info(f"  Avg response time:  {avg_elapsed:.3f}s")

    if throttled > 0:
        first_throttled = next((r['request_num'] for r in sorted(results, key=lambda x: x['request_num']) if r['throttled']), None)
        logger.info(f"  First throttled at: Request #{first_throttled}")

    logger.info("-" * 80)

    # Throttling analysis
    if throttled > 0:
        logger.info("✓ Throttling is working as expected!")
    else:
        logger.warning("⚠ No throttling detected - limits may not be configured correctly")


def main():
    parser = argparse.ArgumentParser(description='Test API Gateway throttling limits')
    parser.add_argument('--tps', type=float, required=True, help='Transactions per second to test')
    parser.add_argument('--requests', type=int, default=20, help='Total number of requests (default: 20)')
    parser.add_argument('--username', help='Cognito username (will prompt if not provided)')
    parser.add_argument('--password', help='Cognito password (will prompt if not provided)')
    parser.add_argument('--stack-name', default='SmartLegalEntityExtractorBackendStack', help='Stack name')
    parser.add_argument('--region', default=os.environ.get('AWS_REGION'), help='AWS region')
    parser.add_argument('--api-key', help='API Gateway API key (optional)')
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

    logger.info(f"API Endpoint: {api_endpoint}")

    # Get or request token
    token = load_token()

    if not token:
        user_pool_id = exports.get('UserPoolId') or exports.get('CognitoUserPoolId')
        client_id = exports.get('UserPoolClientId') or exports.get('CognitoUserPoolClientId')

        if not user_pool_id or not client_id:
            logger.error("Cognito configuration not found in stack exports")
            sys.exit(1)

        username = args.username or input("Username: ")
        password = args.password or getpass.getpass("Password: ")

        token = get_cognito_token(user_pool_id, client_id, username, password, args.region)
        save_token(token)
    else:
        logger.info("Using cached authentication token")

    # Run throttle test
    results = run_throttle_test(api_endpoint, token, args.tps, args.requests, args.api_key)

    # Print summary
    print_summary(results)

    # Exit with error if no throttling detected
    throttled_count = sum(1 for r in results if r['throttled'])
    sys.exit(0 if throttled_count > 0 else 1)


if __name__ == "__main__":
    main()
