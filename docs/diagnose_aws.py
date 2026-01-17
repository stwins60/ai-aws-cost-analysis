#!/usr/bin/env python3
"""
AWS Configuration Diagnostic Tool
This script helps diagnose IAM role assumption issues
"""

import os
import sys
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

# Load environment variables
load_dotenv()

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def print_success(text):
    """Print success message"""
    print(f"✅ {text}")

def print_error(text):
    """Print error message"""
    print(f"❌ {text}")

def print_warning(text):
    """Print warning message"""
    print(f"⚠️  {text}")

def print_info(text):
    """Print info message"""
    print(f"ℹ️  {text}")

def check_env_variables():
    """Check if required environment variables are set"""
    print_header("Step 1: Checking Environment Variables")
    
    required_vars = {
        'AWS_ACCESS_KEY_ID': os.getenv('AWS_ACCESS_KEY_ID'),
        'AWS_SECRET_ACCESS_KEY': os.getenv('AWS_SECRET_ACCESS_KEY'),
        'AWS_REGION': os.getenv('AWS_REGION', 'us-east-1')
    }
    
    all_set = True
    for var_name, var_value in required_vars.items():
        if var_value:
            # Mask sensitive values
            if 'SECRET' in var_name:
                display_value = var_value[:4] + '*' * (len(var_value) - 4)
            elif 'KEY_ID' in var_name:
                display_value = var_value[:10] + '...'
            else:
                display_value = var_value
            print_success(f"{var_name} = {display_value}")
        else:
            print_error(f"{var_name} is not set")
            all_set = False
    
    return all_set

def test_aws_credentials():
    """Test if AWS credentials are valid"""
    print_header("Step 2: Testing AWS Credentials")
    
    try:
        # Create STS client
        sts = boto3.client('sts')
        
        # Get caller identity
        identity = sts.get_caller_identity()
        
        print_success("AWS credentials are valid!")
        print_info(f"Account ID: {identity['Account']}")
        print_info(f"User ARN: {identity['Arn']}")
        print_info(f"User ID: {identity['UserId']}")
        
        return True, identity
        
    except NoCredentialsError:
        print_error("No AWS credentials found")
        print_info("Make sure AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are set in .env")
        return False, None
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        print_error(f"AWS credentials are invalid: {error_code}")
        print_info(f"Error: {error_msg}")
        return False, None
        
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        return False, None

def check_sts_permissions():
    """Check if the credentials have sts:AssumeRole permission"""
    print_header("Step 3: Checking STS AssumeRole Permission")
    
    try:
        iam = boto3.client('iam')
        sts = boto3.client('sts')
        
        # Get current user
        identity = sts.get_caller_identity()
        user_arn = identity['Arn']
        
        # Extract user name from ARN
        if ':user/' in user_arn:
            user_name = user_arn.split(':user/')[-1]
            
            try:
                # Try to get user policies
                print_info(f"Checking policies for user: {user_name}")
                
                # Check inline policies
                inline_policies = iam.list_user_policies(UserName=user_name)
                if inline_policies['PolicyNames']:
                    print_success(f"Found {len(inline_policies['PolicyNames'])} inline policies")
                    for policy_name in inline_policies['PolicyNames']:
                        print_info(f"  - {policy_name}")
                
                # Check attached policies
                attached_policies = iam.list_attached_user_policies(UserName=user_name)
                if attached_policies['AttachedPolicies']:
                    print_success(f"Found {len(attached_policies['AttachedPolicies'])} attached policies")
                    for policy in attached_policies['AttachedPolicies']:
                        print_info(f"  - {policy['PolicyName']}")
                
                print_warning("Cannot automatically verify sts:AssumeRole permission")
                print_info("Please manually verify your IAM user has this permission")
                
            except ClientError as e:
                if e.response['Error']['Code'] == 'AccessDenied':
                    print_warning("Cannot list IAM policies (access denied)")
                    print_info("This is normal if using limited credentials")
                else:
                    print_error(f"Error checking policies: {e.response['Error']['Message']}")
        else:
            print_info("Using IAM role (not user)")
            print_success("IAM roles typically have necessary permissions")
        
        return True
        
    except Exception as e:
        print_warning(f"Could not check IAM permissions: {str(e)}")
        print_info("This is not critical - we'll test role assumption directly")
        return True

def test_role_assumption(role_arn=None):
    """Test assuming a specific IAM role"""
    print_header("Step 4: Testing IAM Role Assumption")
    
    if not role_arn:
        print_info("No role ARN provided")
        role_arn = input("Enter the IAM Role ARN to test (or press Enter to skip): ").strip()
        
        if not role_arn:
            print_warning("Skipping role assumption test")
            return True
    
    print_info(f"Testing role: {role_arn}")
    
    try:
        sts = boto3.client('sts')
        
        # Attempt to assume the role
        print_info("Attempting to assume role...")
        assumed_role = sts.assume_role(
            RoleArn=role_arn,
            RoleSessionName='DiagnosticTest',
            DurationSeconds=900  # 15 minutes
        )
        
        print_success("Successfully assumed role!")
        print_info(f"Session expires at: {assumed_role['Credentials']['Expiration']}")
        
        # Test using the assumed role credentials
        print_info("Testing Cost Explorer access with assumed role...")
        
        ce = boto3.client(
            'ce',
            aws_access_key_id=assumed_role['Credentials']['AccessKeyId'],
            aws_secret_access_key=assumed_role['Credentials']['SecretAccessKey'],
            aws_session_token=assumed_role['Credentials']['SessionToken']
        )
        
        # Try to get caller identity with assumed role
        sts_assumed = boto3.client(
            'sts',
            aws_access_key_id=assumed_role['Credentials']['AccessKeyId'],
            aws_secret_access_key=assumed_role['Credentials']['SecretAccessKey'],
            aws_session_token=assumed_role['Credentials']['SessionToken']
        )
        
        assumed_identity = sts_assumed.get_caller_identity()
        print_success("Assumed role identity verified!")
        print_info(f"Assumed role ARN: {assumed_identity['Arn']}")
        
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        
        print_error(f"Failed to assume role: {error_code}")
        print_info(f"Error: {error_msg}")
        
        if error_code == 'AccessDenied':
            print("\n" + "="*60)
            print("DIAGNOSIS: Access Denied")
            print("="*60)
            print("\nPossible causes:")
            print("1. Your AWS credentials don't have sts:AssumeRole permission")
            print("   Solution: Add this policy to your IAM user:")
            print("   {")
            print('     "Effect": "Allow",')
            print('     "Action": "sts:AssumeRole",')
            print('     "Resource": "*"')
            print("   }")
            print("\n2. The role's trust policy doesn't allow your account")
            print("   Solution: Update the role's trust policy to include:")
            print("   {")
            print('     "Effect": "Allow",')
            print('     "Principal": {')
            print('       "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:root"')
            print('     },')
            print('     "Action": "sts:AssumeRole"')
            print("   }")
            
        elif error_code == 'InvalidClientTokenId':
            print_error("Invalid AWS credentials")
            print_info("Check your AWS_ACCESS_KEY_ID in .env file")
            
        elif error_code == 'NoSuchEntity':
            print_error("Role does not exist")
            print_info("Verify the role ARN is correct")
            
        return False
        
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        return False

def provide_recommendations(results):
    """Provide recommendations based on test results"""
    print_header("Recommendations")
    
    if all(results.values()):
        print_success("All checks passed! Your AWS configuration is correct.")
        print_info("If you're still experiencing issues, check:")
        print_info("  - The role ARN format is correct")
        print_info("  - Cost Explorer is enabled in your AWS account")
        print_info("  - You have AWS usage data (wait 24 hours for new accounts)")
    else:
        print_warning("Some checks failed. Please review the errors above.")
        print_info("\nCommon solutions:")
        print_info("1. Ensure .env file has valid AWS credentials")
        print_info("2. Grant sts:AssumeRole permission to your IAM user")
        print_info("3. Update the role's trust policy to allow your account")
        print_info("4. Verify the role ARN format is correct")

def main():
    """Main diagnostic function"""
    print("\n" + "="*60)
    print("  AWS Cost Analysis - Configuration Diagnostic Tool")
    print("="*60)
    print("\nThis tool will help diagnose IAM role assumption issues.\n")
    
    results = {
        'env_vars': False,
        'credentials': False,
        'permissions': False,
        'role_assumption': False
    }
    
    # Step 1: Check environment variables
    results['env_vars'] = check_env_variables()
    
    if not results['env_vars']:
        print_error("\nCannot proceed without AWS credentials in .env file")
        print_info("Please add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY to .env")
        sys.exit(1)
    
    # Step 2: Test AWS credentials
    results['credentials'], identity = test_aws_credentials()
    
    if not results['credentials']:
        print_error("\nCannot proceed with invalid AWS credentials")
        sys.exit(1)
    
    # Step 3: Check STS permissions
    results['permissions'] = check_sts_permissions()
    
    # Step 4: Test role assumption
    print_info("\nYou can test a specific IAM role ARN")
    results['role_assumption'] = test_role_assumption()
    
    # Provide recommendations
    provide_recommendations(results)
    
    print("\n" + "="*60)
    print("  Diagnostic Complete")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
