# AWS IAM Role Setup Guide

Complete guide for setting up the IAM role for AWS Cost Analysis application.

## Overview

The application needs an IAM role with Cost Explorer permissions to analyze your AWS costs. Your credentials are **never stored** - we only assume the role temporarily.

## Step-by-Step Setup

### 1. Create IAM Role

1. **Go to AWS IAM Console**
   - Navigate to: https://console.aws.amazon.com/iam/
   - Click on "Roles" in the left sidebar
   - Click "Create role"

2. **Select Trusted Entity**
   - Choose: "AWS account"
   - Select: "This account" (your AWS account ID: 908027397011)
   - Click "Next"

### 2. Attach Permissions Policy

**Option A: Use Managed Policy (Easier)**
- Search for: `AWSCostExplorerReadOnlyAccess`
- Check the box next to it
- Click "Next"

**Option B: Create Custom Policy (Recommended - Minimal Permissions)**

1. Click "Create policy"
2. Choose "JSON" tab
3. Paste this policy:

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

4. Click "Next: Tags" (optional)
5. Click "Next: Review"
6. Name it: `AWSCostAnalysisPolicy`
7. Click "Create policy"
8. Go back to role creation and attach this policy

### 3. Configure Trust Relationship

The trust relationship allows the application to assume this role.

**Trust Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::908027397011:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**What this means:**
- Your AWS account (908027397011) can assume this role
- The application running under your account credentials can use this role
- No external access is granted

### 4. Name and Create Role

1. **Role name:** `AWSCostAnalysisRole`
2. **Description:** "Role for AWS Cost Analysis application to read cost data"
3. Click "Create role"

### 5. Copy Role ARN

1. Click on the newly created role
2. Copy the **Role ARN** (it looks like this):
   ```
   arn:aws:iam::908027397011:role/AWSCostAnalysisRole
   ```
3. Save this ARN - you'll need it during signup

## Verification

### Test the Role with AWS CLI

```bash
# Test assuming the role
aws sts assume-role \
  --role-arn arn:aws:iam::908027397011:role/AWSCostAnalysisRole \
  --role-session-name test-session

# If successful, you'll see temporary credentials
```

### Test Cost Explorer Access

```bash
# Set the temporary credentials from above
export AWS_ACCESS_KEY_ID=<AccessKeyId>
export AWS_SECRET_ACCESS_KEY=<SecretAccessKey>
export AWS_SESSION_TOKEN=<SessionToken>

# Test Cost Explorer
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics UnblendedCost
```

## Common Issues and Solutions

### Issue 1: "Access Denied" Error

**Cause:** Trust relationship not configured correctly

**Solution:**
1. Go to IAM Role → Trust relationships tab
2. Click "Edit trust policy"
3. Ensure the Principal AWS ARN matches your account: `arn:aws:iam::908027397011:root`
4. Save changes

### Issue 2: "Invalid Role ARN Format"

**Cause:** Incorrect ARN format

**Solution:**
- Correct format: `arn:aws:iam::908027397011:role/RoleName`
- Must start with `arn:aws:iam::`
- Must include your 12-digit account ID
- Must end with `/role/RoleName`

### Issue 3: "Cost Explorer Not Enabled"

**Cause:** Cost Explorer service not activated

**Solution:**
1. Go to AWS Cost Explorer: https://console.aws.amazon.com/cost-management/home
2. Click "Enable Cost Explorer"
3. Wait 24 hours for data to populate
4. Try again

### Issue 4: "No Cost Data Available"

**Cause:** New AWS account or no usage yet

**Solution:**
- Cost Explorer needs 24 hours to collect data
- Ensure you have some AWS usage (EC2, S3, etc.)
- Check if you're looking at the correct time period

## Security Best Practices

### 1. Principle of Least Privilege
✅ Only grant Cost Explorer read permissions
❌ Don't grant write or admin permissions

### 2. Regular Audits
- Review role usage in CloudTrail
- Check for unexpected assume-role calls
- Rotate credentials regularly

### 3. Monitoring
- Enable CloudTrail logging
- Set up CloudWatch alarms for role usage
- Monitor for unauthorized access attempts

### 4. Trust Relationship
- Only allow your own AWS account
- Don't add external accounts
- Review trust policy regularly

## Role Permissions Explained

### Required Permissions:

| Permission | Purpose | Required? |
|------------|---------|-----------|
| `ce:GetCostAndUsage` | Retrieve cost data by service | ✅ Yes |
| `ce:GetCostForecast` | Get cost predictions | ✅ Yes |
| `ce:GetDimensionValues` | List available services | ⚠️ Recommended |
| `ce:GetTags` | Retrieve cost allocation tags | ⚠️ Recommended |

### NOT Required:
- ❌ `ce:CreateReport` - We don't create reports
- ❌ `ce:UpdateReport` - We don't modify anything
- ❌ `ce:DeleteReport` - We don't delete anything
- ❌ Any write permissions - Read-only access only

## Multi-Account Setup (Optional)

If you want to analyze costs across multiple AWS accounts:

### 1. Create Role in Each Account

Repeat the setup process in each AWS account you want to monitor.

### 2. Update Trust Relationship

In each child account, allow the main account to assume the role:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::908027397011:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

### 3. Use Different Role ARNs

When signing up, you can provide different role ARNs for different accounts.

## Troubleshooting Checklist

Before contacting support, verify:

- [ ] Role exists in IAM console
- [ ] Role has Cost Explorer permissions attached
- [ ] Trust relationship includes your account ID (908027397011)
- [ ] Role ARN format is correct
- [ ] Cost Explorer is enabled in your account
- [ ] You have AWS usage data (wait 24 hours for new accounts)
- [ ] Your AWS credentials are valid
- [ ] No service control policies (SCPs) blocking access

## Example: Complete Role Configuration

Here's a complete example of a properly configured role:

**Role Name:** `AWSCostAnalysisRole`

**Role ARN:** `arn:aws:iam::908027397011:role/AWSCostAnalysisRole`

**Permissions Policy:**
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

**Trust Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::908027397011:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

## Next Steps

After creating the role:

1. ✅ Copy the Role ARN
2. ✅ Go to the application signup page
3. ✅ Enter your email, password, and Role ARN
4. ✅ Complete registration
5. ✅ Log in and view your cost analysis

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Verify all checklist items
3. Review application logs for specific error messages
4. Test role assumption with AWS CLI

---

**Security Note:** This role only has read-only access to Cost Explorer. It cannot modify, delete, or create any AWS resources. Your credentials are never stored by the application.
