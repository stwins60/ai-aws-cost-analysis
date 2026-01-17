# Quick Fix Guide - IAM Role Validation Error

## 🚨 Error You're Seeing
```
IAM Role validation failed: Access denied. Please verify your IAM role has the correct trust relationship and permissions.
```

## ⚡ Quick Fix (3 Steps)

### Step 1: Run Diagnostic Tool
```bash
python diagnose_aws.py
```

### Step 2: Apply the Fix
The diagnostic tool will tell you what's wrong. Most common fixes:

#### Fix A: Grant sts:AssumeRole Permission
```bash
# Replace YOUR_USERNAME with your IAM user name
aws iam put-user-policy \
  --user-name YOUR_USERNAME \
  --policy-name AssumeRolePolicy \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Action": "sts:AssumeRole",
      "Resource": "*"
    }]
  }'
```

#### Fix B: Update Role Trust Policy
```bash
# Get your account ID
aws sts get-caller-identity --query Account --output text

# Then update via AWS Console:
# IAM → Roles → [Your Role] → Trust relationships → Edit
# Ensure it has:
{
  "Principal": {
    "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:root"
  }
}
```

#### Fix C: Add AWS Credentials to .env
```bash
# Edit .env file and add:
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
```

### Step 3: Verify & Restart
```bash
# Verify the fix
python test_iam_setup.py

# Restart application
python app.py
```

## 📋 Checklist

Before asking for help, verify:
- [ ] .env file exists with AWS credentials
- [ ] Credentials work: `aws sts get-caller-identity`
- [ ] IAM user has `sts:AssumeRole` permission
- [ ] Role trust policy allows your account
- [ ] Diagnostic tool passes: `python diagnose_aws.py`

## 🔍 More Help

- **Detailed Guide:** [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **Full Summary:** [IAM_FIX_SUMMARY.md](IAM_FIX_SUMMARY.md)
- **Setup Guide:** [COMPLETE_SETUP_GUIDE.md](COMPLETE_SETUP_GUIDE.md)

## 💡 Understanding the Issue

You need TWO sets of credentials:

1. **Application credentials** (in .env) → To call AWS STS
2. **User's IAM role** (in profile) → To access cost data

The error means the application credentials can't assume the user's role.

---

**TL;DR:** Run `python diagnose_aws.py` and follow its recommendations.
