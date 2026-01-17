# AWS Credentials Setup Guide

## Using AWS Access Keys in .env File

If you have AWS access keys for the application server, you can configure them in the `.env` file.

## Configuration

### 1. Add AWS Credentials to .env

Add these lines to your `.env` file:

```env
# Flask Configuration
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=True

# Database Configuration
DATABASE_URL=mysql+pymysql://username:password@localhost/aws_cost_analysis

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
MAIL_DEFAULT_SENDER=noreply@awscostanalysis.com

# AWS Configuration - APPLICATION CREDENTIALS
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-access-key-here
AWS_DEFAULT_REGION=us-east-1
AWS_REGION=us-east-1
```

### 2. Update config.py to Load AWS Credentials

The application will automatically use these credentials when calling AWS STS to assume user roles.

Add to `config.py`:

```python
import os
from datetime import timedelta

class Config:
    """Application configuration"""
    
    # ... existing config ...
    
    # AWS Configuration
    AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
```

### 3. Update app.py to Load Environment Variables

Add at the top of `app.py`:

```python
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Configure AWS credentials from environment
if os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY'):
    import boto3
    boto3.setup_default_session(
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_REGION', 'us-east-1')
    )
```

## How It Works

### Two Sets of AWS Credentials

**1. Application's AWS Credentials (in .env)**
- Used by the application server to call AWS STS
- Allows the application to assume user roles
- Required permission: `sts:AssumeRole`

**2. User's IAM Role ARN (in database)**
- Provided by each user during signup
- Example: `arn:aws:iam::908027395981:role/AWSCostAnalysisRole`
- Used to access that user's AWS cost data

### The Flow

```
1. Application starts
   ├─ Loads AWS_ACCESS_KEY_ID from .env
   ├─ Loads AWS_SECRET_ACCESS_KEY from .env
   └─ Configures boto3 with these credentials

2. User logs in and visits dashboard
   ├─ Application retrieves user's role ARN from database
   │   Example: arn:aws:iam::908027395981:role/AWSCostAnalysisRole
   │
   ├─ Application calls STS using .env credentials:
   │   sts_client = boto3.client('sts')  # Uses .env credentials
   │   assumed_role = sts_client.assume_role(
   │       RoleArn='arn:aws:iam::908027395981:role/AWSCostAnalysisRole'
   │   )
   │
   ├─ AWS returns temporary credentials for the user's role
   │
   ├─ Application uses temp credentials to call Cost Explorer
   │
   └─ Cost data is displayed to user
```

## Required IAM Permissions

### For Application's AWS Credentials (.env)

The AWS access keys in your .env file need this IAM policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sts:AssumeRole",
      "Resource": "*"
    }
  ]
}
```

**What this allows:**
- The application can assume any IAM role that trusts it
- This is the ONLY permission the application needs
- It cannot access AWS resources directly

### For User's IAM Role

Each user's role (e.g., `arn:aws:iam::908027395981:role/AWSCostAnalysisRole`) needs:

**1. Trust Relationship:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::908027395981:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**2. Permissions Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ce:GetCostAndUsage",
        "ce:GetCostForecast",
        "ce:GetDimensionValues",
        "ce:GetTags"
      ],
      "Resource": "*"
    }
  ]
}
```

## Security Best Practices

### 1. Protect Your .env File

```bash
# Add to .gitignore
echo ".env" >> .gitignore

# Set proper permissions
chmod 600 .env
```

### 2. Use IAM User with Minimal Permissions

Create a dedicated IAM user for the application:

```bash
# Create IAM user
aws iam create-user --user-name aws-cost-analysis-app

# Attach policy
aws iam put-user-policy \
  --user-name aws-cost-analysis-app \
  --policy-name AssumeRoleOnly \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Action": "sts:AssumeRole",
        "Resource": "*"
      }
    ]
  }'

# Create access keys
aws iam create-access-key --user-name aws-cost-analysis-app
```

### 3. Rotate Credentials Regularly

```bash
# Create new access key
aws iam create-access-key --user-name aws-cost-analysis-app

# Update .env with new credentials

# Delete old access key
aws iam delete-access-key \
  --user-name aws-cost-analysis-app \
  --access-key-id OLD_ACCESS_KEY_ID
```

### 4. Monitor Usage

Enable CloudTrail to monitor AssumeRole calls:

```bash
# Check recent AssumeRole calls
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AssumeRole \
  --max-results 10
```

## Testing the Setup

### 1. Test AWS Credentials

```bash
# Test if credentials work
aws sts get-caller-identity

# Should return:
# {
#     "UserId": "AIDAXXXXXXXXXXXXXXXXX",
#     "Account": "908027395981",
#     "Arn": "arn:aws:iam::908027395981:user/aws-cost-analysis-app"
# }
```

### 2. Test Role Assumption

```bash
# Test assuming a user's role
aws sts assume-role \
  --role-arn arn:aws:iam::908027395981:role/AWSCostAnalysisRole \
  --role-session-name test

# Should return temporary credentials
```

### 3. Test Application

```python
# Run this in Python to test
from dotenv import load_dotenv
import os
import boto3

load_dotenv()

# Test credentials are loaded
print(f"Access Key: {os.getenv('AWS_ACCESS_KEY_ID')[:10]}...")
print(f"Region: {os.getenv('AWS_REGION')}")

# Test STS client
sts = boto3.client('sts')
identity = sts.get_caller_identity()
print(f"Account: {identity['Account']}")

# Test assuming role
role_arn = "arn:aws:iam::908027395981:role/AWSCostAnalysisRole"
assumed = sts.assume_role(
    RoleArn=role_arn,
    RoleSessionName='test'
)
print("✅ Role assumption successful!")
```

## Troubleshooting

### Error: "Unable to locate credentials"

**Cause:** .env file not loaded or credentials not set

**Solution:**
```bash
# Check .env file exists
ls -la .env

# Check python-dotenv is installed
pip install python-dotenv

# Verify credentials in .env
grep AWS_ACCESS_KEY_ID .env
```

### Error: "Access Denied" when assuming role

**Cause:** Application's IAM user doesn't have sts:AssumeRole permission

**Solution:**
```bash
# Check user's policies
aws iam list-user-policies --user-name aws-cost-analysis-app
aws iam list-attached-user-policies --user-name aws-cost-analysis-app

# Attach correct policy
aws iam put-user-policy \
  --user-name aws-cost-analysis-app \
  --policy-name AssumeRolePolicy \
  --policy-document file://assume-role-policy.json
```

### Error: "Invalid security token"

**Cause:** Credentials expired or invalid

**Solution:**
```bash
# Rotate access keys
aws iam create-access-key --user-name aws-cost-analysis-app

# Update .env with new credentials
```

## Production Deployment

### Option 1: EC2 Instance Role (Recommended)

Instead of using access keys, attach an IAM role to your EC2 instance:

```bash
# Create instance role
aws iam create-role \
  --role-name AWSCostAnalysisAppRole \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Principal": {"Service": "ec2.amazonaws.com"},
        "Action": "sts:AssumeRole"
      }
    ]
  }'

# Attach policy
aws iam put-role-policy \
  --role-name AWSCostAnalysisAppRole \
  --policy-name AssumeRolePolicy \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Action": "sts:AssumeRole",
        "Resource": "*"
      }
    ]
  }'

# Attach role to EC2 instance
aws ec2 associate-iam-instance-profile \
  --instance-id i-1234567890abcdef0 \
  --iam-instance-profile Name=AWSCostAnalysisAppRole
```

Then remove AWS credentials from .env:
```env
# Remove these lines in production:
# AWS_ACCESS_KEY_ID=...
# AWS_SECRET_ACCESS_KEY=...
```

### Option 2: AWS Secrets Manager

Store credentials in AWS Secrets Manager:

```bash
# Store credentials
aws secretsmanager create-secret \
  --name aws-cost-analysis/credentials \
  --secret-string '{
    "AWS_ACCESS_KEY_ID": "AKIAXXXXXXXXXXXXXXXX",
    "AWS_SECRET_ACCESS_KEY": "your-secret-key"
  }'

# Retrieve in application
import boto3
import json

secrets = boto3.client('secretsmanager')
response = secrets.get_secret_value(SecretId='aws-cost-analysis/credentials')
creds = json.loads(response['SecretString'])

os.environ['AWS_ACCESS_KEY_ID'] = creds['AWS_ACCESS_KEY_ID']
os.environ['AWS_SECRET_ACCESS_KEY'] = creds['AWS_SECRET_ACCESS_KEY']
```

## Summary

**Your .env file should contain:**
```env
# Application's AWS credentials (for STS calls)
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-access-key
AWS_REGION=us-east-1

# Other configuration
SECRET_KEY=your-secret-key
DATABASE_URL=mysql+pymysql://user:pass@localhost/aws_cost_analysis
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
```

**These credentials are used to:**
1. Call AWS STS to assume user roles
2. NOT to access AWS resources directly
3. Only need `sts:AssumeRole` permission

**User's role ARN (stored in database):**
- Example: `arn:aws:iam::908027395981:role/AWSCostAnalysisRole`
- Used to access that specific user's cost data
- Assumed using the application's credentials

**Security:**
- ✅ Application credentials in .env (server-side only)
- ✅ User role ARNs in database (just identifiers)
- ❌ No user AWS credentials stored anywhere
- ✅ Temporary credentials obtained on-demand
