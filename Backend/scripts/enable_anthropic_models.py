#!/usr/bin/env python3
"""
Enable Anthropic Claude models by submitting use case information.

This is a one-time setup required per AWS account before using any Claude models.
"""

import argparse
import sys
import boto3
from botocore.exceptions import ClientError


def submit_anthropic_use_case(
    company_name: str,
    company_website: str,
    use_cases: str,
    intended_users: str,
    industry: str,
    region: str = None,
    dry_run: bool = False
) -> bool:
    """Submit Anthropic use case information to enable Claude models."""
    
    if intended_users not in ["0", "1", "2"]:
        print(f"Error: intended_users must be '0', '1', or '2', got '{intended_users}'")
        return False
    
    print("\n=== Anthropic Use Case Submission ===")
    print(f"Company Name: {company_name}")
    print(f"Company Website: {company_website}")
    print(f"Industry: {industry}")
    print(f"Intended Users: {intended_users} ({'Internal' if intended_users == '0' else 'External' if intended_users == '1' else 'Both'})")
    print(f"Use Cases: {use_cases[:100]}{'...' if len(use_cases) > 100 else ''}")
    
    if dry_run:
        print("\n[DRY RUN] Would submit use case information (no actual API call)")
        return True
    
    try:
        bedrock = boto3.client("bedrock", region_name=region)
        
        import json
        import base64
        
        form_data = {
            "companyName": company_name,
            "companyWebsite": company_website,
            "intendedUsers": intended_users,
            "industryOption": industry,
            "useCases": use_cases
        }
        
        form_data_json = json.dumps(form_data)
        form_data_blob = base64.b64encode(form_data_json.encode('utf-8'))
        
        print("\nSubmitting use case information...")
        bedrock.put_use_case_for_model_access(formData=form_data_blob)
        
        print("\n✓ Successfully submitted Anthropic use case!")
        print("  All Claude models are now enabled for this account.")
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        print(f"\n✗ Error submitting use case: {error_code}")
        print(f"  {error_msg}")
        
        if error_code == "AccessDeniedException":
            print("\n  Required IAM permissions:")
            print("    - bedrock:PutUseCaseForModelAccess")
            print("    - bedrock:GetUseCaseForModelAccess")
        
        return False
    
    except Exception as e:
        print(f"\n✗ Unexpected error: {str(e)}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Enable Anthropic Claude models by submitting use case information",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  python scripts/enable_anthropic_models.py
  
  # With arguments
  python scripts/enable_anthropic_models.py \\
    --company-name "AnyCompany" \\
    --company-website "https://example.com" \\
    --use-cases "Legal entity extraction using AI" \\
    --intended-users "0" \\
    --industry "Technology"
        """
    )
    
    parser.add_argument("--company-name", help="Your company name")
    parser.add_argument("--company-website", help="Your company website URL")
    parser.add_argument("--use-cases", help="Description of how you'll use Claude models")
    parser.add_argument("--intended-users", choices=["0", "1", "2"], help="0=Internal, 1=External, 2=Both")
    parser.add_argument("--industry", help="Your industry sector")
    parser.add_argument("--region", help="AWS region (uses default if not specified)")
    parser.add_argument("--dry-run", action="store_true", help="Validate without submitting")
    parser.add_argument("--force", action="store_true", help="Resubmit even if already submitted")
    
    args = parser.parse_args()
    
    # Check if already submitted
    if not args.dry_run and not args.force:
        try:
            bedrock = boto3.client("bedrock", region_name=args.region)
            bedrock.get_use_case_for_model_access()
            print("✓ Anthropic use case already submitted for this account")
            print("  All Claude models are already enabled.")
            sys.exit(0)
        except ClientError as e:
            if e.response['Error']['Code'] != 'ResourceNotFoundException':
                print(f"✗ Error checking existing submission: {e.response['Error']['Message']}")
                sys.exit(1)
        except Exception as e:
            print(f"✗ Error connecting to AWS: {str(e)}")
            sys.exit(1)
    
    # EULA agreement
    if not args.dry_run:
        print("="*70)
        print("⚠️  IMPORTANT: By using Claude models, you agree to:")
        print("   - AWS Service Terms: https://aws.amazon.com/service-terms/")
        print("   - Anthropic EULA: https://aws.amazon.com/legal/bedrock/third-party-models/")
        print("="*70)
        
        while True:
            agreement = input("\nDo you agree to these terms? (yes/no): ").strip().lower()
            if agreement in ["yes", "y"]:
                print()
                break
            elif agreement in ["no", "n"]:
                print("\n✗ You must agree to the terms to use Claude models.")
                sys.exit(1)
            else:
                print("Please enter 'yes' or 'no'")
    
    # Interactive mode for missing fields
    company_name = args.company_name or input("Company Name: ").strip()
    company_website = args.company_website or input("Company Website: ").strip()
    use_cases = args.use_cases or input("Use Cases: ").strip()
    
    if not args.intended_users:
        print("Intended Users: 0=Internal, 1=External, 2=Both")
        intended_users = input("Enter choice (0/1/2): ").strip()
    else:
        intended_users = args.intended_users
    
    industry = args.industry or input("Industry: ").strip()
    
    if not all([company_name, company_website, use_cases, intended_users, industry]):
        print("Error: All fields are required")
        sys.exit(1)
    
    success = submit_anthropic_use_case(
        company_name=company_name,
        company_website=company_website,
        use_cases=use_cases,
        intended_users=intended_users,
        industry=industry,
        region=args.region,
        dry_run=args.dry_run
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
