# AI AWS Cost Analysis

A secure Flask-based web application for analyzing AWS costs with user authentication, two-factor authentication, and real-time cost tracking.

## 🚀 Features

### Authentication & Security
- ✅ **User Registration & Login** - Secure account creation with email/password
- ✅ **Two-Factor Authentication (2FA)** - TOTP-based 2FA using authenticator apps
- ✅ **Password Encryption** - Bcrypt hashing for secure password storage
- ✅ **Rate Limiting** - Protection against brute force attacks
- ✅ **Email Notifications** - Alerts for new logins and security events
- ✅ **Session Management** - Secure cookie-based sessions with Flask-Login
- ✅ **CSRF Protection** - Built-in protection against cross-site request forgery

### AWS Cost Analysis
- 📊 **Real-Time Cost Tracking** - View current month's AWS spending by service
- 🤖 **AI-Powered Insights** - Amazon Bedrock analyzes costs and provides optimization recommendations
- 🔐 **IAM Role Integration** - Secure access using your AWS IAM role (credentials never stored)
- 📈 **Service Breakdown** - Detailed cost analysis for each AWS service
- 💰 **Total Cost Summary** - Quick overview of monthly spending
- 💡 **Smart Recommendations** - Get 5 actionable cost optimization tips
- 🔄 **Auto-Refresh** - Dashboard updates automatically

### User Dashboard
- 👤 **Profile Management** - Update IAM role and account settings
- 📧 **Email Preferences** - Manage notification settings
- 🔒 **Security Settings** - Enable/disable 2FA, view login history
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile devices

## 📋 Prerequisites

- Python 3.8+
- MySQL 5.7+
- AWS Account with IAM role configured
- SMTP server for email notifications

## 🛠️ Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Database

```bash
mysql -u root -p
CREATE DATABASE aws_cost_analysis;
EXIT;
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 4. Initialize Database

```bash
flask init-db
```

### 5. Run Application

```bash
python app.py
```

Visit http://localhost:5000 to access the application.

## 📖 Detailed Setup

- **[COMPLETE_SETUP_GUIDE.md](COMPLETE_SETUP_GUIDE.md)** - Full setup instructions
- **[BEDROCK_SETUP_GUIDE.md](BEDROCK_SETUP_GUIDE.md)** - AI-powered insights setup
- **[IAM_ROLE_SETUP.md](IAM_ROLE_SETUP.md)** - IAM role configuration
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Common issues and solutions

## 🔐 Security Features

### Two-Factor Authentication
- TOTP-based authentication using standard authenticator apps
- QR code generation for easy setup
- Backup codes for account recovery

### Rate Limiting
- **Login**: 5 attempts per minute
- **Signup**: 10 per hour
- **API Requests**: 200 per day

### Email Notifications
Automatic notifications for:
- New account registration
- Login from new device/location
- 2FA enabled/disabled
- Security-related events

### Password Requirements
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character

## 🏗️ Architecture

```
ai-aws-cost-analysis/
├── app.py                 # Main Flask application
├── config.py             # Configuration settings
├── models.py             # Database models
├── forms.py              # WTForms for validation
├── utils.py              # Utility functions
├── requirements.txt      # Python dependencies
├── .env.example         # Environment variables template
├── templates/           # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── profile.html
│   └── ...
└── SETUP.md            # Detailed setup guide
```

## 🔧 Configuration

### Environment Variables

```env
SECRET_KEY=your-secret-key
DATABASE_URL=mysql+pymysql://user:pass@localhost/aws_cost_analysis
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
AWS_REGION=us-east-1
```

### AWS IAM Role Setup

Your IAM role must have:

1. **Cost Explorer Permissions**:
   - `ce:GetCostAndUsage`
   - `ce:GetCostForecast`
   - `ce:GetDimensionValues`

2. **Trust Relationship**: Allow the application to assume the role

Example IAM Policy:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ce:GetCostAndUsage",
        "ce:GetCostForecast"
      ],
      "Resource": "*"
    }
  ]
}
```

## 📊 Usage

### Sign Up
1. Navigate to http://localhost:5000
2. Click "Sign Up"
3. Enter email, password, and AWS IAM Role ARN
4. Verify email (if configured)

### Enable 2FA
1. Log in to your account
2. Go to Profile page
3. Scan QR code with authenticator app
4. Enter 6-digit code to enable

### View Cost Analysis
1. Log in to dashboard
2. View real-time AWS cost breakdown
3. Analyze spending by service
4. Track monthly totals

## 🚀 Production Deployment

### Using Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Using Docker (Optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🔍 API Endpoints

| Endpoint | Method | Description | Auth Required |
|----------|--------|-------------|---------------|
| `/` | GET | Landing page | No |
| `/signup` | GET, POST | User registration | No |
| `/login` | GET, POST | User login | No |
| `/logout` | GET | User logout | Yes |
| `/dashboard` | GET | Main dashboard | Yes |
| `/profile` | GET, POST | User profile | Yes |
| `/verify-2fa` | GET, POST | 2FA verification | No |
| `/enable-2fa` | POST | Enable 2FA | Yes |
| `/disable-2fa` | POST | Disable 2FA | Yes |

## 🛡️ Security Best Practices

1. **Always use HTTPS in production**
2. **Set strong SECRET_KEY**
3. **Enable 2FA for all accounts**
4. **Regularly update dependencies**
5. **Monitor login attempts**
6. **Use strong passwords**
7. **Keep IAM roles with minimal permissions**

## 🐛 Troubleshooting

### Quick Diagnostic Tools

We provide several tools to help diagnose and fix issues:

#### 1. Quick Test (Fastest)
```bash
python test_iam_setup.py
```
Quick validation of your AWS credentials and IAM role setup.

#### 2. Full Diagnostic (Recommended)
```bash
python diagnose_aws.py
```
Comprehensive diagnostic that checks:
- ✅ Environment variables
- ✅ AWS credentials validity
- ✅ IAM permissions
- ✅ Role assumption capability

#### 3. Detailed Troubleshooting Guide
See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for detailed solutions to common issues.

### Common Issues

#### IAM Role Validation Failed
**Error:** "Access denied. Please verify your IAM role has the correct trust relationship and permissions."

**Quick Fix:**
```bash
# Run diagnostic tool
python diagnose_aws.py

# Follow the recommendations provided
```

**Common Causes:**
1. Application AWS credentials lack `sts:AssumeRole` permission
2. IAM role trust policy doesn't allow your account
3. Invalid or missing AWS credentials in .env

**Solutions:** See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for step-by-step fixes.

#### Database Connection Error
```bash
# Check MySQL is running
sudo systemctl status mysql

# Test connection
mysql -u username -p database_name
```

#### Email Not Sending
- Verify SMTP credentials
- Check firewall rules
- For Gmail, use App Password

#### AWS Credentials Not Found
```bash
# Verify .env file exists
ls -la .env

# Check credentials are set
grep AWS_ACCESS_KEY_ID .env
```

**Solution:** Add AWS credentials to .env file:
```env
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
```

## 📝 License

This project is licensed under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

For issues or questions:
- Check [SETUP.md](SETUP.md) for detailed instructions
- Review application logs
- Open an issue on GitHub

## 🎯 Roadmap

- [x] AI-powered cost optimization recommendations (Amazon Bedrock)
- [ ] Multi-account support
- [ ] Cost forecasting with ML
- [ ] Budget alerts and notifications
- [ ] Export reports (PDF, CSV)
- [ ] API access with tokens
- [ ] Mobile app
- [ ] Historical cost trends
- [ ] Custom dashboards

## ⚠️ Important Notes

- **Your AWS credentials are NEVER stored**
- We only assume your IAM role for analysis
- All passwords are encrypted with bcrypt
- Sessions are secure with HTTPOnly cookies
- Rate limiting protects against attacks

---

Made with ❤️ for AWS cost optimization
