# Troubleshooting Guide - IAM Role Validation Issues

## Quick Diagnosis

If you're seeing "IAM Role validation failed: Access denied", run the diagnostic tool:

```bash
python diagnose_aws.py
```

This will automatically check:
- ✅ Environment variables are set
- ✅ AWS credentials are valid
- ✅ IAM permissions are correct
- ✅ Role assumption works

## Common Issues and Solutions

### Issue 1: Access Denied Error

**Error Message:**
```
Access denied when assuming IAM role. Possible causes:
1. Your application AWS credentials lack sts:AssumeRole permission
2. The IAM role trust policy does not allow your AWS account
3. The role exists but has restrictive conditions
```

**Root Cause:** The application's AWS credentials cannot assume the user's IAM role.

**Solutions:**

#### Solution A: Grant sts:AssumeRole Permission to Application Credentials

1. **Identify your IAM user:**
   ```bash
   aws sts get-caller-identity
   ```
   This shows the user/role your credentials belong to.

2. **Add the required policy:**
   
   **Via AWS Console:**
   - Go to IAM → Users → [Your User]
   - Click "Add permissions" → "Create inline policy"
   - Use JSON editor:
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
   - Name it: `AssumeRolePolicy`
   - Click "Create policy"

   **Via AWS CLI:**
   ```bash
   # Create policy file
   cat > assume-role-policy.json << 'EOF'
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
   EOF

   # Attach to your IAM user (replace YOUR_USERNAME)
   aws iam put-user-policy \
     --user-name YOUR_USERNAME \
     --policy-name AssumeRolePolicy \
     --policy-document file://assume-role-policy.json
   ```

3. **Verify the permission:**
   ```bash
   # Test assuming a role
   aws sts assume-role \
     --role-arn arn:aws:iam::YOUR_ACCOUNT_ID:role/AWSCostAnalysisRole \
     --role-session-name test
   ```

#### Solution B: Update Role Trust Policy

The user's IAM role must trust your AWS account.

1. **Get your AWS account ID:**
   ```bash
   aws sts get-caller-identity --query Account --output text
   ```

2. **Update the role's trust policy:**
   
   **Via AWS Console:**
   - Go to IAM → Roles → [Your Role]
   - Click "Trust relationships" tab
   - Click "Edit trust policy"
   - Ensure it includes:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": {
           "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:root"
         },
         "Action": "sts:AssumeRole"
       }
     ]
   }
   ```
   - Replace `YOUR_ACCOUNT_ID` with your actual account ID
   - Click "Update policy"

   **Via AWS CLI:**
   ```bash
   # Create trust policy file
   cat > trust-policy.json << 'EOF'
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": {
           "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:root"
         },
         "Action": "sts:AssumeRole"
       }
     ]
   }
   EOF

   # Update the role (replace YOUR_ROLE_NAME)
   aws iam update-assume-role-policy \
     --role-name YOUR_ROLE_NAME \
     --policy-document file://trust-policy.json
   ```

### Issue 2: Invalid AWS Credentials

**Error Message:**
```
Invalid AWS credentials. Please check your .env file has valid AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY.
```

**Root Cause:** The AWS credentials in your .env file are invalid or expired.

**Solutions:**

1. **Verify credentials exist in .env:**
   ```bash
   grep AWS_ACCESS_KEY_ID .env
   grep AWS_SECRET_ACCESS_KEY .env
   ```

2. **Test credentials:**
   ```bash
   # Set credentials temporarily
   export AWS_ACCESS_KEY_ID=your-key-id
   export AWS_SECRET_ACCESS_KEY=your-secret-key
   
   # Test
   aws sts get-caller-identity
   ```

3. **Generate new credentials:**
   ```bash
   # Create new access key for your user
   aws iam create-access-key --user-name YOUR_USERNAME
   ```

4. **Update .env file:**
   ```env
   AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
   AWS_SECRET_ACCESS_KEY=your-new-secret-key
   AWS_REGION=us-east-1
   ```

5. **Restart the application:**
   ```bash
   # Stop the app (Ctrl+C)
   # Start again
   python app.py
   ```

### Issue 3: AWS Credentials Not Configured

**Error Message:**
```
AWS credentials not configured. Please ensure AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are set in your .env file.
```

**Root Cause:** No .env file or missing AWS credentials.

**Solutions:**

1. **Create .env file:**
   ```bash
   touch .env
   ```

2. **Add AWS credentials:**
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
   AWS_REGION=us-east-1
   ```

3. **Verify .env is loaded:**
   ```bash
   python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('AWS Key:', os.getenv('AWS_ACCESS_KEY_ID')[:10] if os.getenv('AWS_ACCESS_KEY_ID') else 'NOT SET')"
   ```

### Issue 4: IAM Role Not Found

**Error Message:**
```
IAM role not found. Please verify the role ARN is correct: arn:aws:iam::...
```

**Root Cause:** The role doesn't exist or the ARN is incorrect.

**Solutions:**

1. **Verify role exists:**
   ```bash
   aws iam get-role --role-name AWSCostAnalysisRole
   ```

2. **Check ARN format:**
   - Correct: `arn:aws:iam::123456789012:role/AWSCostAnalysisRole`
   - Wrong: `arn:aws:iam::role/AWSCostAnalysisRole` (missing account ID)
   - Wrong: `AWSCostAnalysisRole` (not an ARN)

3. **List all roles:**
   ```bash
   aws iam list-roles --query 'Roles[?contains(RoleName, `Cost`)].RoleName'
   ```

4. **Create the role if missing:**
   ```bash
   # Create trust policy
   cat > trust-policy.json << 'EOF'
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": {
           "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:root"
         },
         "Action": "sts:AssumeRole"
       }
     ]
   }
   EOF

   # Create role
   aws iam create-role \
     --role-name AWSCostAnalysisRole \
     --assume-role-policy-document file://trust-policy.json

   # Attach Cost Explorer permissions
   aws iam attach-role-policy \
     --role-name AWSCostAnalysisRole \
     --policy-arn arn:aws:iam::aws:policy/AWSCostExplorerReadOnlyAccess
   ```

### Issue 5: Application Startup Errors

**Error in logs:**
```
AWS credentials validation failed: ...
IAM role assumption will not work. Please check your AWS credentials in .env file.
```

**Root Cause:** AWS credentials are invalid when the application starts.

**Solutions:**

1. **Check application logs:**
   ```bash
   python app.py
   # Look for AWS-related log messages
   ```

2. **Run diagnostic tool:**
   ```bash
   python diagnose_aws.py
   ```

3. **Verify boto3 configuration:**
   ```python
   # Test in Python
   import boto3
   from dotenv import load_dotenv
   import os
   
   load_dotenv()
   
   print("Access Key:", os.getenv('AWS_ACCESS_KEY_ID')[:10] if os.getenv('AWS_ACCESS_KEY_ID') else 'NOT SET')
   
   sts = boto3.client('sts')
   identity = sts.get_caller_identity()
   print("Account:", identity['Account'])
   print("User ARN:", identity['Arn'])
   ```

## Step-by-Step Debugging Process

### Step 1: Verify Environment Setup

```bash
# Check .env file exists
ls -la .env

# Check AWS credentials are set
grep AWS_ACCESS_KEY_ID .env
grep AWS_SECRET_ACCESS_KEY .env

# Verify python-dotenv is installed
pip show python-dotenv
```

### Step 2: Test AWS Credentials

```bash
# Run diagnostic tool
python diagnose_aws.py

# Or manually test
aws sts get-caller-identity
```

### Step 3: Check IAM Permissions

```bash
# List user policies
aws iam list-user-policies --user-name YOUR_USERNAME

# List attached policies
aws iam list-attached-user-policies --user-name YOUR_USERNAME

# Get specific policy
aws iam get-user-policy \
  --user-name YOUR_USERNAME \
  --policy-name AssumeRolePolicy
```

### Step 4: Verify Role Configuration

```bash
# Get role details
aws iam get-role --role-name AWSCostAnalysisRole

# Check trust policy
aws iam get-role --role-name AWSCostAnalysisRole \
  --query 'Role.AssumeRolePolicyDocument'

# List role policies
aws iam list-role-policies --role-name AWSCostAnalysisRole
aws iam list-attached-role-policies --role-name AWSCostAnalysisRole
```

### Step 5: Test Role Assumption

```bash
# Try to assume the role
aws sts assume-role \
  --role-arn arn:aws:iam::YOUR_ACCOUNT_ID:role/AWSCostAnalysisRole \
  --role-session-name test-session

# If successful, you'll see temporary credentials
```

### Step 6: Test in Application

```python
# Create test script: test_role.py
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError

load_dotenv()

role_arn = "arn:aws:iam::YOUR_ACCOUNT_ID:role/AWSCostAnalysisRole"

try:
    sts = boto3.client('sts')
    
    print("Testing role assumption...")
    assumed_role = sts.assume_role(
        RoleArn=role_arn,
        RoleSessionName='TestSession'
    )
    
    print("✅ Success! Role assumed successfully.")
    print(f"Expires: {assumed_role['Credentials']['Expiration']}")
    
except ClientError as e:
    print(f"❌ Error: {e.response['Error']['Code']}")
    print(f"Message: {e.response['Error']['Message']}")
```

Run it:
```bash
python test_role.py
```

## Quick Fixes Checklist

Before asking for help, verify:

- [ ] .env file exists and has AWS credentials
- [ ] AWS_ACCESS_KEY_ID is set and valid
- [ ] AWS_SECRET_ACCESS_KEY is set and valid
- [ ] AWS credentials work: `aws sts get-caller-identity`
- [ ] IAM user has `sts:AssumeRole` permission
- [ ] IAM role exists: `aws iam get-role --role-name AWSCostAnalysisRole`
- [ ] Role trust policy allows your account
- [ ] Role has Cost Explorer permissions
- [ ] Application can start without errors
- [ ] Diagnostic tool passes all checks: `python diagnose_aws.py`

## Getting Help

If you're still stuck after trying these solutions:

1. **Run the diagnostic tool and save output:**
   ```bash
   python diagnose_aws.py > diagnostic_output.txt
   ```

2. **Check application logs:**
   ```bash
   python app.py 2>&1 | tee app_logs.txt
   ```

3. **Gather information:**
   - AWS account ID (from `aws sts get-caller-identity`)
   - IAM user ARN
   - Role ARN you're trying to use
   - Exact error message
   - Output from diagnostic tool

4. **Common support resources:**
   - AWS IAM Documentation: https://docs.aws.amazon.com/iam/
   - AWS STS Documentation: https://docs.aws.amazon.com/STS/
   - Boto3 Documentation: https://boto3.amazonaws.com/v1/documentation/api/latest/

## Prevention Tips

To avoid these issues in the future:

1. **Use dedicated IAM user for the application:**
   - Create user: `aws-cost-analysis-app`
   - Grant only `sts:AssumeRole` permission
   - Rotate credentials regularly

2. **Document your role ARNs:**
   - Keep a list of role ARNs for each environment
   - Use consistent naming: `AWSCostAnalysisRole-{env}`

3. **Test before deploying:**
   - Always run `python diagnose_aws.py` after setup
   - Test role assumption manually
   - Verify Cost Explorer access

4. **Monitor CloudTrail:**
   - Enable CloudTrail logging
   - Monitor AssumeRole calls
   - Set up alerts for failures

5. **Regular audits:**
   - Review IAM policies quarterly
   - Check for unused roles
   - Verify trust relationships

## Advanced Troubleshooting

### Enable Debug Logging

Add to your code:
```python
import logging
boto3.set_stream_logger('boto3.resources', logging.DEBUG)
```

### Check AWS Service Health

```bash
# Check AWS service status
curl https://status.aws.amazon.com/

# Check your region
aws ec2 describe-regions --query 'Regions[?RegionName==`us-east-1`]'
```

### Verify Network Connectivity

```bash
# Test AWS endpoints
curl -I https://sts.amazonaws.com
curl -I https://ce.us-east-1.amazonaws.com
```

### Check for Service Control Policies (SCPs)

If you're in an AWS Organization:
```bash
# List SCPs
aws organizations list-policies --filter SERVICE_CONTROL_POLICY

# Check if SCPs are blocking sts:AssumeRole
```

## Summary

Most IAM role validation issues are caused by:
1. ❌ Missing `sts:AssumeRole` permission on application credentials
2. ❌ Incorrect trust policy on the user's role
3. ❌ Invalid or missing AWS credentials in .env

**Quick fix:** Run `python diagnose_aws.py` to identify the exact issue.
