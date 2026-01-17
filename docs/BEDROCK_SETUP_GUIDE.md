# Amazon Bedrock Integration Guide

## Overview

The AWS Cost Analysis application now includes AI-powered cost insights using Amazon Bedrock with Claude 3 Sonnet. This provides intelligent cost optimization recommendations and detailed analysis of your AWS spending.

## Features

### 1. AI-Powered Cost Insights
- **Automated Analysis**: Bedrock analyzes your cost data and identifies patterns
- **Smart Recommendations**: Get 5 actionable recommendations to reduce costs
- **Detailed Breakdown**: Comprehensive analysis of cost drivers and optimization opportunities
- **Potential Savings**: Estimates of how much you can save

### 2. What You Get
- **Cost Overview**: Summary of spending patterns
- **Top Cost Drivers**: Identification of most expensive services
- **Optimization Opportunities**: Specific recommendations for each service
- **Best Practices**: AWS cost optimization tips
- **Savings Estimates**: Projected monthly savings

## Prerequisites

### 1. AWS Credentials
Your AWS credentials (already configured in `.env`) need Bedrock permissions:

```env
AWS_ACCESS_KEY_ID=AKIAT5RZQC...
AWS_SECRET_ACCESS_KEY=S/lD...
AWS_REGION=us-east-1
```

### 2. Required IAM Permissions

Add these permissions to your IAM user (account 269629789070):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
    }
  ]
}
```

### 3. Enable Bedrock Model Access

1. Go to [Amazon Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. Click **Model access** in the left sidebar
3. Click **Manage model access**
4. Find **Claude 3 Sonnet** by Anthropic
5. Check the box next to it
6. Click **Request model access**
7. Wait for approval (usually instant for Claude models)

## Setup Instructions

### Step 1: Verify AWS Credentials

Your credentials are already configured. Verify they work:

```bash
aws sts get-caller-identity
```

Should show:
```json
{
    "UserId": "AIDAT5RZQCOHDFOBBCKLJ",
    "Account": "269629789070",
    "Arn": "arn:aws:iam::269629789070:user/demo-user"
}
```

### Step 2: Add Bedrock Permissions

**Option A: Via AWS Console**

1. Go to [IAM Console](https://console.aws.amazon.com/iam/)
2. Click **Users** → **demo-user**
3. Click **Add permissions** → **Create inline policy**
4. Choose **JSON** tab
5. Paste:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
      ]
    }
  ]
}
```

6. Name it: `BedrockInvokeModelPolicy`
7. Click **Create policy**

**Option B: Via AWS CLI**

```bash
# Create policy file
cat > bedrock-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
      ]
    }
  ]
}
EOF

# Attach to demo-user
aws iam put-user-policy \
  --user-name demo-user \
  --policy-name BedrockInvokeModelPolicy \
  --policy-document file://bedrock-policy.json
```

### Step 3: Enable Model Access

1. Go to [Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. Select **us-east-1** region (top-right)
3. Click **Model access** (left sidebar)
4. Click **Manage model access**
5. Find **Anthropic** section
6. Check **Claude 3 Sonnet**
7. Click **Request model access**
8. Accept terms and submit

### Step 4: Test Bedrock Access

```bash
# Test Bedrock access
aws bedrock list-foundation-models --region us-east-1

# Should show Claude models including:
# - anthropic.claude-3-sonnet-20240229-v1:0
```

### Step 5: Restart Application

```bash
# Stop the application (Ctrl+C)
# Start again
python3 app.py
```

## How It Works

### 1. Cost Data Collection
- Application fetches your AWS cost data via Cost Explorer
- Identifies top services by cost
- Calculates total monthly spending

### 2. AI Analysis
- Sends cost data to Amazon Bedrock
- Uses Claude 3 Sonnet model for analysis
- Generates insights and recommendations

### 3. Display Results
- Shows quick recommendations on dashboard
- Provides detailed analysis in expandable section
- Updates automatically when you refresh

## Dashboard Features

### Quick Optimization Recommendations
- 5 actionable recommendations
- Service-specific suggestions
- One-click to view details

### Detailed AI Analysis
- **Cost Overview**: Spending pattern summary
- **Top Cost Drivers**: Most expensive services
- **Optimization Opportunities**: Specific actions
- **Best Practices**: AWS tips
- **Potential Savings**: Estimated savings

## Troubleshooting

### Error: "Access denied to Amazon Bedrock"

**Cause**: IAM user lacks bedrock:InvokeModel permission

**Solution**:
```bash
# Add Bedrock permissions (see Step 2 above)
aws iam put-user-policy \
  --user-name demo-user \
  --policy-name BedrockInvokeModelPolicy \
  --policy-document file://bedrock-policy.json
```

### Error: "Bedrock model not found"

**Cause**: Claude 3 Sonnet not enabled in your account

**Solution**:
1. Go to Bedrock Console
2. Enable model access for Claude 3 Sonnet
3. Wait for approval (usually instant)

### Error: "Bedrock API rate limit exceeded"

**Cause**: Too many requests to Bedrock

**Solution**:
- Wait a few seconds and refresh
- Bedrock has rate limits per account
- Consider upgrading to higher limits if needed

### No AI Insights Showing

**Possible Causes**:
1. No cost data available
2. Bedrock permissions not configured
3. Model access not enabled

**Solution**:
1. Ensure you have cost data (IAM role configured)
2. Check Bedrock permissions
3. Verify model access in Bedrock Console
4. Check application logs for errors

## Cost Considerations

### Bedrock Pricing
- **Claude 3 Sonnet**: ~$0.003 per 1K input tokens, ~$0.015 per 1K output tokens
- **Typical analysis**: ~500 input tokens + ~1000 output tokens
- **Cost per analysis**: ~$0.017 (less than 2 cents)
- **Monthly cost** (daily refresh): ~$0.50/month

### Cost Explorer API
- Free tier: 1,000 requests per month
- After free tier: $0.01 per request
- This app: ~30 requests/month (daily refresh)
- Cost: Free (within free tier)

### Total Monthly Cost
- **Bedrock**: ~$0.50
- **Cost Explorer**: Free
- **Total**: ~$0.50/month for AI insights

## Best Practices

### 1. Review Recommendations Regularly
- Check dashboard daily or weekly
- Implement high-impact recommendations first
- Track savings over time

### 2. Combine with AWS Cost Explorer
- Use Cost Explorer for detailed analysis
- Use Bedrock for quick insights
- Cross-reference recommendations

### 3. Monitor Bedrock Usage
- Check CloudWatch for Bedrock metrics
- Monitor costs in AWS Billing
- Set up budget alerts

### 4. Optimize Bedrock Calls
- Dashboard caches analysis for 5 minutes
- Refresh only when needed
- Consider batch analysis for multiple accounts

## Advanced Configuration

### Change Bedrock Model

Edit `bedrock_utils.py`:

```python
# Use Claude 3 Haiku (faster, cheaper)
modelId='anthropic.claude-3-haiku-20240307-v1:0'

# Use Claude 3 Opus (more detailed, expensive)
modelId='anthropic.claude-3-opus-20240229-v1:0'
```

### Adjust Analysis Depth

Edit `bedrock_utils.py`:

```python
# More detailed analysis
"max_tokens": 3000,  # Default: 2000

# More creative recommendations
"temperature": 0.9,  # Default: 0.7
```

### Custom Prompts

Modify the prompt in `bedrock_utils.py` to focus on specific areas:
- Security optimization
- Performance optimization
- Specific service recommendations

## Security Notes

### Credentials
- ✅ AWS credentials stored in .env (server-side only)
- ✅ Never exposed to client
- ✅ Bedrock calls use same credentials as Cost Explorer

### Data Privacy
- ✅ Cost data sent to Bedrock is aggregated (no sensitive details)
- ✅ Only service names and costs are shared
- ✅ No account IDs or personal information sent
- ✅ Bedrock doesn't store your data (per AWS policy)

### Permissions
- ✅ Bedrock permissions limited to InvokeModel only
- ✅ No write permissions granted
- ✅ Cannot modify AWS resources
- ✅ Read-only access to cost data

## Support

### Check Logs
```bash
# Application logs show Bedrock errors
python3 app.py

# Look for:
# - "Bedrock analysis failed: ..."
# - "Bedrock recommendations failed: ..."
```

### Test Bedrock Directly
```bash
# Test Bedrock access
aws bedrock invoke-model \
  --model-id anthropic.claude-3-sonnet-20240229-v1:0 \
  --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":100,"messages":[{"role":"user","content":"Hello"}]}' \
  --region us-east-1 \
  output.json

cat output.json
```

### Resources
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Claude 3 Model Card](https://www.anthropic.com/claude)
- [Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/)

## Summary

Amazon Bedrock integration provides:
- ✅ AI-powered cost insights
- ✅ Automated recommendations
- ✅ Detailed analysis
- ✅ Potential savings estimates
- ✅ Low cost (~$0.50/month)
- ✅ Easy setup (3 steps)

**Next Steps:**
1. Add Bedrock permissions to demo-user
2. Enable Claude 3 Sonnet model access
3. Restart application
4. View AI insights on dashboard!
