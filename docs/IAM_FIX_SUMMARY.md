# IAM Role Validation Issue - Fix Summary

## What Was the Problem?

You were experiencing an "Access denied" error when trying to validate or update your IAM role in the profile page. This error occurs when the application cannot assume your IAM role using AWS STS (Security Token Service).

## What Was Fixed?

### 1. Enhanced Error Messages (`utils.py`)
**Before:**
```
Access denied. Please verify your IAM role has the correct trust relationship and permissions.
```

**After:**
```
Access denied when assuming IAM role. Possible causes:
1. Your application AWS credentials lack sts:AssumeRole permission
2. The IAM role trust policy does not allow your AWS account
3. The role exists but has restrictive conditions

Technical details: [specific AWS error]

Run "python diagnose_aws.py" to diagnose the issue.
```

**Changes Made:**
- Added detailed error messages for different failure scenarios
- Included specific AWS error codes and messages
- Added guidance on how to diagnose the issue
- Better handling of credential-related errors

### 2. Startup Validation (`app.py`)
**Added:**
- AWS credentials validation when the application starts
- Logs showing whether credentials are valid
- Early warning if credentials will cause issues

**Benefits:**
- Know immediately if there's a configuration problem
- Don't wait until a user tries to sign up or update their profile
- Clear log messages for debugging

### 3. Diagnostic Tool (`diagnose_aws.py`)
**New comprehensive diagnostic tool that checks:**
1. ✅ Environment variables are set correctly
2. ✅ AWS credentials are valid
3. ✅ IAM permissions are configured
4. ✅ Role assumption works

**Usage:**
```bash
python diagnose_aws.py
```

**What it does:**
- Tests your AWS credentials
- Attempts to assume a test role
- Provides specific recommendations
- Shows exactly what's wrong and how to fix it

### 4. Quick Test Script (`test_iam_setup.py`)
**New quick validation script:**
```bash
python test_iam_setup.py
```

**What it does:**
- Fast check of basic setup
- Tests AWS credentials
- Optionally tests role assumption
- Perfect for quick verification

### 5. Comprehensive Troubleshooting Guide (`TROUBLESHOOTING.md`)
**New detailed guide covering:**
- Common issues and solutions
- Step-by-step debugging process
- AWS CLI commands for fixing issues
- Prevention tips
- Advanced troubleshooting

### 6. Updated Documentation (`README.md`)
**Added:**
- Links to diagnostic tools
- Quick troubleshooting section
- Common issues and solutions
- Better guidance for users

## How to Use the New Tools

### Step 1: Run the Diagnostic Tool
```bash
python diagnose_aws.py
```

This will:
1. Check if your .env file has AWS credentials
2. Validate those credentials work
3. Check IAM permissions
4. Test role assumption (if you provide a role ARN)
5. Give you specific recommendations

### Step 2: Follow the Recommendations

The diagnostic tool will tell you exactly what's wrong. Common issues:

#### Issue A: Missing sts:AssumeRole Permission
**Fix:**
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

#### Issue B: Role Trust Policy Doesn't Allow Your Account
**Fix:**
```bash
# Get your account ID
aws sts get-caller-identity --query Account --output text

# Update role trust policy (via AWS Console)
# IAM → Roles → [Your Role] → Trust relationships → Edit trust policy
# Add:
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

#### Issue C: Invalid AWS Credentials
**Fix:**
```bash
# Generate new credentials
aws iam create-access-key --user-name YOUR_USERNAME

# Update .env file with new credentials
```

### Step 3: Verify the Fix
```bash
# Quick test
python test_iam_setup.py

# Or full diagnostic
python diagnose_aws.py
```

### Step 4: Restart the Application
```bash
# Stop the app (Ctrl+C if running)
# Start again
python app.py
```

The application will now validate credentials on startup and show you if there are any issues.

## Understanding the Two Sets of Credentials

This is important to understand:

### 1. Application's AWS Credentials (in .env)
```env
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-key
```

**Purpose:**
- Used by the application server
- Allows calling AWS STS to assume roles
- Only needs `sts:AssumeRole` permission

**Where it's used:**
- When the application starts
- When validating user's IAM role during signup
- When assuming user's role to fetch cost data

### 2. User's IAM Role ARN (in database)
```
arn:aws:iam::123456789012:role/AWSCostAnalysisRole
```

**Purpose:**
- Identifies which role to assume for each user
- Has Cost Explorer permissions
- Allows access to that user's AWS cost data

**Where it's used:**
- Stored in database for each user
- Assumed using application's credentials
- Used to fetch cost data for dashboard

## The Complete Flow

```
1. Application starts
   ├─ Loads AWS credentials from .env
   ├─ Validates credentials (NEW!)
   └─ Logs success or failure (NEW!)

2. User updates IAM role in profile
   ├─ User enters: arn:aws:iam::123456789012:role/AWSCostAnalysisRole
   ├─ Application validates by attempting to assume it
   ├─ Uses application's credentials from .env
   ├─ Calls: sts.assume_role(RoleArn=user_role_arn)
   ├─ If successful: Role ARN saved to database
   └─ If failed: Detailed error message shown (NEW!)

3. User views dashboard
   ├─ Application retrieves user's role ARN from database
   ├─ Application assumes the role using .env credentials
   ├─ Gets temporary credentials (valid 1 hour)
   ├─ Uses temp credentials to call Cost Explorer
   └─ Displays cost data
```

## What to Check Right Now

Run through this checklist:

1. **Check .env file exists:**
   ```bash
   ls -la .env
   ```

2. **Verify AWS credentials are set:**
   ```bash
   grep AWS_ACCESS_KEY_ID .env
   grep AWS_SECRET_ACCESS_KEY .env
   ```

3. **Test credentials work:**
   ```bash
   aws sts get-caller-identity
   ```

4. **Run diagnostic tool:**
   ```bash
   python diagnose_aws.py
   ```

5. **Check application logs:**
   ```bash
   python app.py
   # Look for AWS-related messages
   ```

## Expected Output

### When Everything Works

**Application startup:**
```
INFO: AWS credentials loaded from environment variables
INFO: AWS credentials validated. Account: 123456789012, ARN: arn:aws:iam::123456789012:user/app-user
```

**Diagnostic tool:**
```
==============================================================
  AWS Cost Analysis - Configuration Diagnostic Tool
==============================================================

==============================================================
  Step 1: Checking Environment Variables
==============================================================
✅ AWS_ACCESS_KEY_ID = AKIAXXX...
✅ AWS_SECRET_ACCESS_KEY = ********************
✅ AWS_REGION = us-east-1

==============================================================
  Step 2: Testing AWS Credentials
==============================================================
✅ AWS credentials are valid!
ℹ️  Account ID: 123456789012
ℹ️  User ARN: arn:aws:iam::123456789012:user/app-user

==============================================================
  Step 4: Testing IAM Role Assumption
==============================================================
✅ Successfully assumed role!
✅ Assumed role identity verified!

==============================================================
  Recommendations
==============================================================
✅ All checks passed! Your AWS configuration is correct.
```

### When There's a Problem

**Application startup:**
```
WARNING: AWS credentials loaded from environment variables
ERROR: AWS credentials validation failed: An error occurred (InvalidClientTokenId)...
ERROR: IAM role assumption will not work. Please check your AWS credentials in .env file.
```

**Diagnostic tool:**
```
❌ Failed to assume role: AccessDenied
Error: User: arn:aws:iam::123456789012:user/app-user is not authorized to perform: sts:AssumeRole

DIAGNOSIS: Access Denied
Possible causes:
1. Your AWS credentials don't have sts:AssumeRole permission
   Solution: Add this policy to your IAM user...
```

## Next Steps

1. **Run the diagnostic tool now:**
   ```bash
   python diagnose_aws.py
   ```

2. **Follow any recommendations it provides**

3. **If you need help, check:**
   - [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Detailed solutions
   - Application logs - Specific error messages
   - AWS IAM console - Verify permissions

4. **Once fixed, verify:**
   ```bash
   python test_iam_setup.py
   ```

5. **Restart the application:**
   ```bash
   python app.py
   ```

## Summary of Files Changed/Created

### Modified Files:
1. **utils.py** - Enhanced error messages and diagnostics
2. **app.py** - Added startup credential validation
3. **README.md** - Added troubleshooting section

### New Files:
1. **diagnose_aws.py** - Comprehensive diagnostic tool
2. **test_iam_setup.py** - Quick validation script
3. **TROUBLESHOOTING.md** - Detailed troubleshooting guide
4. **IAM_FIX_SUMMARY.md** - This file

## Getting Help

If you're still experiencing issues after running the diagnostic tool:

1. Save the diagnostic output:
   ```bash
   python diagnose_aws.py > diagnostic_output.txt
   ```

2. Check the TROUBLESHOOTING.md guide

3. Review your AWS IAM configuration in the AWS Console

4. Verify both sets of credentials are correct:
   - Application credentials (in .env)
   - User's IAM role ARN (in profile)

---

**Remember:** The diagnostic tool will tell you exactly what's wrong and how to fix it. Start there!
