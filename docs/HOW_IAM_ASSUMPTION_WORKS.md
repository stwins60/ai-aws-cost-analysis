# How IAM Role Assumption Works

## Overview

When a user provides their IAM Role ARN (e.g., `arn:aws:iam::908027395981:role/AWSCostAnalysisRole`), the application uses **AWS STS (Security Token Service)** to temporarily assume that role and access AWS Cost Explorer data.

**Key Point:** Your AWS credentials are NEVER stored. The application only stores the Role ARN and assumes it on-demand.

## The Complete Flow

### 1. User Signup
```
User enters: arn:aws:iam::908027395981:role/AWSCostAnalysisRole
                    ↓
Application validates the role ARN format
                    ↓
Application attempts to assume the role (test)
                    ↓
If successful, ARN is stored in database
                    ↓
User account is created
```

### 2. Dashboard Access (Role Assumption)
```
User logs in and visits dashboard
                    ↓
Application retrieves user's IAM Role ARN from database
                    ↓
Application calls AWS STS AssumeRole API
                    ↓
AWS returns temporary credentials (valid for 1 hour)
                    ↓
Application uses temp credentials to call Cost Explorer
                    ↓
Cost data is displayed to user
                    ↓
Temporary credentials expire after 1 hour
```

## Technical Implementation

### Step 1: Application's AWS Credentials

The application itself needs AWS credentials to call STS. These can be:

**Option A: EC2 Instance Role (Production - Recommended)**
```python
# No configuration needed - boto3 automatically uses instance role
sts_client = boto3.client('sts', region_name='us-east-1')
```

**Option B: AWS Credentials File (Development)**
```bash
# ~/.aws/credentials
[default]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY
```

**Option C: Environment Variables**
```bash
export AWS_ACCESS_KEY_ID=YOUR_ACCESS_KEY
export AWS_SECRET_ACCESS_KEY=YOUR_SECRET_KEY
export AWS_DEFAULT_REGION=us-east-1
```

### Step 2: Assuming the User's Role

Here's the actual code from `utils.py`:

```python
def get_boto3_client_with_role(service, role_arn, region='us-east-1'):
    """Get boto3 client using assumed role"""
    
    # Step 1: Create STS client using application's credentials
    sts_client = boto3.client('sts', region_name=region)
    
    # Step 2: Assume the user's role
    assumed_role = sts_client.assume_role(
        RoleArn=role_arn,  # User's role: arn:aws:iam::908027395981:role/AWSCostAnalysisRole
        RoleSessionName='AWSCostAnalysisSession',
        DurationSeconds=3600  # Credentials valid for 1 hour
    )
    
    # Step 3: Extract temporary credentials
    credentials = assumed_role['Credentials']
    # Returns:
    # - AccessKeyId: Temporary access key
    # - SecretAccessKey: Temporary secret key
    # - SessionToken: Temporary session token
    # - Expiration: When credentials expire
    
    # Step 4: Create service client with temporary credentials
    client = boto3.client(
        service,  # e.g., 'ce' for Cost Explorer
        region_name=region,
        aws_access_key_id=credentials['AccessKeyId'],
        aws_secret_access_key=credentials['SecretAccessKey'],
        aws_session_token=credentials['SessionToken']
    )
    
    return client, None
```

### Step 3: Using the Assumed Role

```python
# In app.py - when user visits dashboard
def get_user_aws_client(service):
    """Get AWS client using current user's IAM role"""
    
    # Get user's role ARN from database
    role_arn = current_user.iam_role_arn
    # e.g., "arn:aws:iam::908027395981:role/AWSCostAnalysisRole"
    
    # Assume the role and get client
    return get_boto3_client_with_role(service, role_arn, 'us-east-1')

# Usage in dashboard
def list_used_services():
    # Get Cost Explorer client with assumed role
    ce, error = get_user_aws_client('ce')
    
    if error:
        return None, error
    
    # Now we can call Cost Explorer APIs
    response = ce.get_cost_and_usage(
        TimePeriod={'Start': '2024-01-01', 'End': '2024-01-31'},
        Granularity='MONTHLY',
        Metrics=['UnblendedCost'],
        GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
    )
    
    return response, None
```

## Required AWS Setup

### For the Application (Server)

The server running the application needs credentials to call STS:

**Production (EC2/ECS):**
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

**Development (Local):**
```bash
# Configure AWS CLI
aws configure
# Enter your access key, secret key, and region
```

### For the User's Role

The user's role (`arn:aws:iam::908027395981:role/AWSCostAnalysisRole`) needs:

**1. Trust Relationship** (Who can assume this role):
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

**2. Permissions Policy** (What the role can do):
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

## Security Model

### What Gets Stored:
✅ User's email
✅ User's password (hashed with bcrypt)
✅ User's IAM Role ARN
✅ 2FA secret (encrypted)

### What NEVER Gets Stored:
❌ AWS Access Keys
❌ AWS Secret Keys
❌ AWS Session Tokens
❌ Any AWS credentials

### How It Works:
1. Application has its own AWS credentials (instance role or configured)
2. Application uses STS to assume user's role
3. STS returns temporary credentials (valid 1 hour)
4. Application uses temp credentials to access Cost Explorer
5. Temp credentials expire automatically
6. Process repeats on next dashboard visit

## Example: Complete Flow

### User: john@example.com
### Role ARN: arn:aws:iam::908027395981:role/AWSCostAnalysisRole

```
1. User signs up
   ├─ Enters: john@example.com
   ├─ Enters: SecurePassword123!
   └─ Enters: arn:aws:iam::908027395981:role/AWSCostAnalysisRole

2. Application validates role
   ├─ Calls: sts.assume_role(RoleArn='arn:aws:iam::908027395981:role/AWSCostAnalysisRole')
   ├─ AWS checks: Can application assume this role?
   ├─ AWS checks: Does role exist?
   ├─ AWS checks: Does trust policy allow it?
   └─ Returns: Success or Error

3. Database stores
   ├─ email: john@example.com
   ├─ password_hash: $2b$12$... (bcrypt hash)
   └─ iam_role_arn: arn:aws:iam::908027395981:role/AWSCostAnalysisRole

4. User logs in and visits dashboard
   ├─ Application retrieves: iam_role_arn from database
   ├─ Application calls: sts.assume_role(RoleArn='arn:aws:iam::908027395981:role/AWSCostAnalysisRole')
   ├─ AWS returns temporary credentials:
   │   ├─ AccessKeyId: ASIAXXX...
   │   ├─ SecretAccessKey: xxx...
   │   ├─ SessionToken: xxx...
   │   └─ Expiration: 2024-01-15 15:30:00
   ├─ Application creates Cost Explorer client with temp credentials
   ├─ Application calls: ce.get_cost_and_usage(...)
   ├─ AWS returns cost data
   └─ Dashboard displays costs

5. After 1 hour
   └─ Temporary credentials expire (automatic)

6. Next dashboard visit
   └─ Process repeats from step 4
```

## Common Questions

### Q: Where does the application get its AWS credentials?

**A:** The application (server) needs its own AWS credentials to call STS. Options:

1. **EC2 Instance Role** (Production - Best)
   - Attach IAM role to EC2 instance
   - Boto3 automatically uses instance credentials
   - No configuration needed

2. **AWS Credentials File** (Development)
   - `~/.aws/credentials`
   - Configure with `aws configure`

3. **Environment Variables**
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`

### Q: Can the application access my AWS account without my role?

**A:** No. The application can only:
- Call STS to assume roles
- It cannot access your account unless you provide a role ARN
- The role must explicitly trust your account in its trust policy

### Q: What if I revoke the role?

**A:** If you delete or modify the role:
- Application cannot assume it anymore
- Dashboard will show an error
- No cost data will be displayed
- Your account remains active (just can't fetch costs)

### Q: How long are the temporary credentials valid?

**A:** 1 hour (3600 seconds). After that:
- Credentials expire automatically
- Next dashboard visit gets new credentials
- No manual refresh needed

### Q: Can someone steal my credentials?

**A:** No, because:
- Credentials are never stored
- They're only in memory during the request
- They expire after 1 hour
- Each request gets fresh credentials

### Q: What permissions does the application's role need?

**A:** Only one permission:
```json
{
  "Effect": "Allow",
  "Action": "sts:AssumeRole",
  "Resource": "*"
}
```

This allows the application to assume any role that trusts it.

## Troubleshooting

### Error: "Access Denied"

**Cause:** Trust relationship not configured correctly

**Solution:**
```json
// In your role's trust policy, ensure:
{
  "Principal": {
    "AWS": "arn:aws:iam::908027395981:root"  // Your account
  }
}
```

### Error: "Invalid Role ARN"

**Cause:** Incorrect ARN format

**Solution:**
- Correct: `arn:aws:iam::908027395981:role/AWSCostAnalysisRole`
- Wrong: `arn:aws:iam::role/AWSCostAnalysisRole` (missing account ID)
- Wrong: `AWSCostAnalysisRole` (not an ARN)

### Error: "Role not found"

**Cause:** Role doesn't exist in your account

**Solution:**
- Verify role exists in IAM console
- Check you're using the correct account ID
- Ensure role name is spelled correctly

## Security Best Practices

1. ✅ **Use Instance Roles in Production**
   - Don't hardcode credentials
   - Let AWS manage credential rotation

2. ✅ **Minimal Permissions**
   - User's role: Only Cost Explorer read
   - Application's role: Only STS AssumeRole

3. ✅ **Monitor Role Usage**
   - Enable CloudTrail
   - Monitor AssumeRole calls
   - Set up alerts for unusual activity

4. ✅ **Regular Audits**
   - Review who can assume roles
   - Check trust relationships
   - Verify permissions are still needed

## Summary

The application uses **AWS STS AssumeRole** to temporarily access your AWS account:

1. You provide: IAM Role ARN
2. Application stores: Only the ARN (not credentials)
3. On dashboard visit: Application assumes your role
4. AWS returns: Temporary credentials (1 hour)
5. Application uses: Temp credentials to fetch costs
6. Credentials expire: Automatically after 1 hour
7. Next visit: Process repeats

**Your AWS credentials are NEVER stored or exposed.**
