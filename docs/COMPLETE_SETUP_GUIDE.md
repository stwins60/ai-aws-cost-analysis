# Complete Setup Guide - AWS Cost Analysis with Authentication

## Overview

This guide walks you through setting up the complete AWS Cost Analysis application with:
- ✅ User signup/login with MySQL database
- ✅ Two-Factor Authentication (2FA)
- ✅ Email notifications
- ✅ AWS cost analysis dashboard
- ✅ Secure IAM role assumption

## Prerequisites

- Python 3.8+
- MySQL 5.7+
- AWS Account with Cost Explorer enabled
- Gmail account (for email notifications)
- AWS Access Keys (for the application server)

## Step-by-Step Setup

### 1. Install Dependencies

```bash
cd ai-aws-cost-analysis
pip install -r requirements.txt
```

### 2. Set Up MySQL Database

```bash
# Log into MySQL
mysql -u root -p

# Create database
CREATE DATABASE aws_cost_analysis;

# Create user (optional but recommended)
CREATE USER 'aws_app'@'localhost' IDENTIFIED BY 'secure_password';
GRANT ALL PRIVILEGES ON aws_cost_analysis.* TO 'aws_app'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```env
# Flask Configuration
SECRET_KEY=your-very-secret-random-key-change-this-in-production
FLASK_ENV=development
FLASK_DEBUG=True

# Database Configuration
DATABASE_URL=mysql+pymysql://aws_app:secure_password@localhost/aws_cost_analysis

# Email Configuration (Gmail)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
MAIL_DEFAULT_SENDER=noreply@awscostanalysis.com

# AWS Configuration - APPLICATION CREDENTIALS
# These are the credentials for the application server to call AWS STS
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-aws-secret-access-key-here
AWS_REGION=us-east-1
```

**Important Notes:**
- **SECRET_KEY**: Generate with `python -c "import secrets; print(secrets.token_hex(32))"`
- **MAIL_PASSWORD**: Use Gmail App Password (not your regular password)
  - Go to: https://myaccount.google.com/apppasswords
  - Generate a new app password for "Mail"
- **AWS Credentials**: These are for the application server (see next section)

### 4. Set Up AWS Credentials for Application

The application needs AWS credentials to call STS and assume user roles.

#### Option A: Create Dedicated IAM User (Recommended)

```bash
# 1. Create IAM user
aws iam create-user --user-name aws-cost-analysis-app

# 2. Create and attach policy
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

aws iam put-user-policy \
  --user-name aws-cost-analysis-app \
  --policy-name AssumeRolePolicy \
  --policy-document file://assume-role-policy.json

# 3. Create access keys
aws iam create-access-key --user-name aws-cost-analysis-app

# 4. Copy the AccessKeyId and SecretAccessKey to your .env file
```

#### Option B: Use Existing AWS Credentials

If you already have AWS credentials, add them to `.env`:
```env
AWS_ACCESS_KEY_ID=your-existing-access-key
AWS_SECRET_ACCESS_KEY=your-existing-secret-key
```

**Required Permission:** The credentials must have `sts:AssumeRole` permission.

### 5. Set Up User IAM Role

Each user needs an IAM role in their AWS account. Follow these steps:

#### Create the Role

```bash
# 1. Create trust policy
cat > trust-policy.json << 'EOF'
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
EOF

# 2. Create the role
aws iam create-role \
  --role-name AWSCostAnalysisRole \
  --assume-role-policy-document file://trust-policy.json

# 3. Create permissions policy
cat > permissions-policy.json << 'EOF'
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
EOF

# 4. Attach permissions policy
aws iam put-role-policy \
  --role-name AWSCostAnalysisRole \
  --policy-name CostExplorerReadOnly \
  --policy-document file://permissions-policy.json

# 5. Get the Role ARN (you'll need this for signup)
aws iam get-role --role-name AWSCostAnalysisRole --query 'Role.Arn' --output text
```

**Save the Role ARN** - it will look like:
```
arn:aws:iam::908027395981:role/AWSCostAnalysisRole
```

### 6. Initialize Database

```bash
python -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Database initialized!')"
```

### 7. Run the Application

```bash
python app.py
```

The application will start on http://localhost:5000

### 8. Test the Application

1. **Visit Homepage**: http://localhost:5000
2. **Sign Up**:
   - Email: your-email@example.com
   - Password: SecurePassword123!
   - IAM Role ARN: arn:aws:iam::908027395981:role/AWSCostAnalysisRole
3. **Check Email**: You should receive a welcome email
4. **Log In**: Use your credentials
5. **Enable 2FA** (Optional but recommended):
   - Go to Profile
   - Click "Enable 2FA"
   - Scan QR code with authenticator app
6. **View Dashboard**: See your AWS costs

## How It Works

### Two Sets of AWS Credentials

**1. Application's AWS Credentials (in .env)**
```
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-key
```
- Used by the application server
- Allows calling AWS STS to assume roles
- Only needs `sts:AssumeRole` permission
- Stored in .env file (server-side only)

**2. User's IAM Role ARN (in database)**
```
arn:aws:iam::908027395981:role/AWSCostAnalysisRole
```
- Provided by each user during signup
- Stored in database (just the ARN, not credentials)
- Used to access that user's AWS cost data
- Has Cost Explorer read permissions

### The Flow

```
1. User signs up
   ├─ Provides email, password, and IAM Role ARN
   ├─ Application validates the role (test assumption)
   ├─ User account created in database
   └─ Welcome email sent

2. User logs in
   ├─ Credentials verified
   ├─ 2FA code verified (if enabled)
   ├─ Session created
   └─ Redirected to dashboard

3. Dashboard loads
   ├─ Application retrieves user's IAM Role ARN from database
   ├─ Application uses .env credentials to call AWS STS
   ├─ STS assumes the user's role
   ├─ STS returns temporary credentials (valid 1 hour)
   ├─ Application uses temp credentials to call Cost Explorer
   ├─ Cost data retrieved and displayed
   └─ Temporary credentials discarded

4. Next dashboard visit
   └─ Process repeats from step 3
```

### Security Model

**What's Stored:**
- ✅ User email (database)
- ✅ Password hash (database, bcrypt)
- ✅ IAM Role ARN (database)
- ✅ 2FA secret (database, encrypted)
- ✅ Application AWS credentials (.env file, server-side)

**What's NOT Stored:**
- ❌ User's AWS access keys
- ❌ User's AWS secret keys
- ❌ Temporary credentials (discarded after use)
- ❌ Any AWS credentials in database

## Verification Checklist

Before using in production, verify:

- [ ] MySQL database created and accessible
- [ ] .env file configured with all required variables
- [ ] SECRET_KEY is random and secure
- [ ] Gmail App Password configured
- [ ] Application AWS credentials in .env
- [ ] Application IAM user has `sts:AssumeRole` permission
- [ ] User IAM role created with correct trust policy
- [ ] User IAM role has Cost Explorer permissions
- [ ] Database tables created successfully
- [ ] Application starts without errors
- [ ] Can sign up a new user
- [ ] Welcome email received
- [ ] Can log in successfully
- [ ] Dashboard displays cost data
- [ ] 2FA setup works (optional)

## Troubleshooting

### Database Connection Error

```
Error: Can't connect to MySQL server
```

**Solution:**
```bash
# Check MySQL is running
sudo systemctl status mysql

# Test connection
mysql -u aws_app -p aws_cost_analysis

# Verify DATABASE_URL in .env
```

### Email Not Sending

```
Error: SMTP authentication failed
```

**Solution:**
- Use Gmail App Password, not regular password
- Enable "Less secure app access" (if using regular password)
- Check MAIL_USERNAME and MAIL_PASSWORD in .env

### AWS Role Assumption Failed

```
Error: Access denied when assuming role
```

**Solution:**
1. Check trust policy includes your account:
   ```json
   {
     "Principal": {
       "AWS": "arn:aws:iam::908027395981:root"
     }
   }
   ```

2. Verify application credentials have `sts:AssumeRole`:
   ```bash
   aws sts assume-role \
     --role-arn arn:aws:iam::908027395981:role/AWSCostAnalysisRole \
     --role-session-name test
   ```

### No Cost Data Displayed

```
Dashboard shows "No cost data available"
```

**Solution:**
- Cost Explorer needs 24 hours to collect data
- Ensure you have AWS usage (EC2, S3, etc.)
- Check role has Cost Explorer permissions
- Verify correct time period selected

## Production Deployment

### Security Hardening

1. **Change SECRET_KEY**:
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

2. **Use HTTPS**:
   ```env
   SESSION_COOKIE_SECURE=True
   SESSION_COOKIE_HTTPONLY=True
   ```

3. **Use Production WSGI Server**:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

4. **Use EC2 Instance Role** (instead of .env credentials):
   - Attach IAM role to EC2 instance
   - Remove AWS credentials from .env
   - Boto3 will automatically use instance role

5. **Enable CloudTrail**:
   - Monitor AssumeRole calls
   - Set up alerts for unusual activity

### Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

## Additional Resources

- **IAM_ROLE_SETUP.md** - Detailed IAM role configuration
- **AWS_CREDENTIALS_SETUP.md** - AWS credentials management
- **HOW_IAM_ASSUMPTION_WORKS.md** - Technical deep dive
- **QUICKSTART.md** - 5-minute quick start guide
- **README.md** - Full documentation

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review the verification checklist
3. Check application logs for specific errors
4. Verify all environment variables are set correctly

## Summary

You now have a complete AWS Cost Analysis application with:
- ✅ Secure user authentication (bcrypt password hashing)
- ✅ Two-Factor Authentication (TOTP)
- ✅ Email notifications for security events
- ✅ Rate limiting (5 login attempts/min)
- ✅ Real-time AWS cost analysis
- ✅ Secure IAM role assumption (no credentials stored)
- ✅ MySQL database for user management
- ✅ Responsive Bootstrap UI

**Your AWS credentials are completely secure:**
- Application credentials in .env (server-side only)
- User role ARNs in database (just identifiers)
- Temporary credentials obtained on-demand
- No user AWS credentials ever stored
