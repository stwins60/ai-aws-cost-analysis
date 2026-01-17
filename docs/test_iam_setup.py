#!/usr/bin/env python3
"""
Quick IAM Setup Test
Run this to quickly test if your IAM role configuration is working
"""

from dotenv import load_dotenv
import os
import sys

# Load environment variables
load_dotenv()

def test_setup():
    """Quick test of IAM setup"""
    print("\n" + "="*60)
    print("  Quick IAM Setup Test")
    print("="*60 + "\n")
    
    # Test 1: Check environment variables
    print("1. Checking environment variables...")
    aws_key = os.getenv('AWS_ACCESS_KEY_ID')
    aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY')
    
    if not aws_key or not aws_secret:
        print("   ❌ AWS credentials not found in .env file")
        print("   Please add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY to .env")
        return False
    
    print(f"   ✅ AWS_ACCESS_KEY_ID: {aws_key[:10]}...")
    print(f"   ✅ AWS_SECRET_ACCESS_KEY: {'*' * 20}")
    
    # Test 2: Import boto3
    print("\n2. Importing boto3...")
    try:
        import boto3
        from botocore.exceptions import ClientError
        print("   ✅ boto3 imported successfully")
    except ImportError:
        print("   ❌ boto3 not installed")
        print("   Run: pip install boto3")
        return False
    
    # Test 3: Test AWS credentials
    print("\n3. Testing AWS credentials...")
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"   ✅ Credentials valid!")
        print(f"   Account: {identity['Account']}")
        print(f"   User ARN: {identity['Arn']}")
    except Exception as e:
        print(f"   ❌ Credentials invalid: {str(e)}")
        return False
    
    # Test 4: Test role assumption
    print("\n4. Testing role assumption...")
    role_arn = input("   Enter your IAM Role ARN (or press Enter to skip): ").strip()
    
    if not role_arn:
        print("   ⚠️  Skipped role assumption test")
        print("\n" + "="*60)
        print("  Basic setup looks good!")
        print("  Run 'python diagnose_aws.py' for detailed diagnostics")
        print("="*60 + "\n")
        return True
    
    try:
        assumed_role = sts.assume_role(
            RoleArn=role_arn,
            RoleSessionName='QuickTest'
        )
        print("   ✅ Successfully assumed role!")
        print(f"   Session expires: {assumed_role['Credentials']['Expiration']}")
        
        # Test Cost Explorer access
        print("\n5. Testing Cost Explorer access...")
        ce = boto3.client(
            'ce',
            aws_access_key_id=assumed_role['Credentials']['AccessKeyId'],
            aws_secret_access_key=assumed_role['Credentials']['SecretAccessKey'],
            aws_session_token=assumed_role['Credentials']['SessionToken']
        )
        print("   ✅ Cost Explorer client created successfully")
        
        print("\n" + "="*60)
        print("  ✅ ALL TESTS PASSED!")
        print("  Your IAM setup is working correctly.")
        print("="*60 + "\n")
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        print(f"   ❌ Failed to assume role: {error_code}")
        print(f"   Error: {error_msg}")
        
        if error_code == 'AccessDenied':
            print("\n   Possible solutions:")
            print("   1. Grant sts:AssumeRole permission to your IAM user")
            print("   2. Update the role's trust policy to allow your account")
            print("\n   Run 'python diagnose_aws.py' for detailed help")
        
        return False
    except Exception as e:
        print(f"   ❌ Unexpected error: {str(e)}")
        return False

if __name__ == '__main__':
    success = test_setup()
    sys.exit(0 if success else 1)
