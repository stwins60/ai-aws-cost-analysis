# AWS Cost Analysis - Setup Guide

This guide will help you set up the AWS Cost Analysis application with authentication, dashboard, and all security features.

## Prerequisites

- Python 3.8 or higher
- MySQL 5.7 or higher
- AWS Account with IAM role configured
- SMTP server for email notifications (Gmail, SendGrid, etc.)

## Installation Steps

### 1. Clone or Navigate to the Project

```bash
cd ai-aws-cost-analysis
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# On Linux/Mac
source venv/bin/activate

# On Windows
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up MySQL Database

```bash
# Login to MySQL
mysql -u root -p

# Create database
CREATE DATABASE aws_cost_analysis CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# Create user (optional)
CREATE USER 'awsuser'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON aws_cost_analysis.* TO 'awsuser'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 5. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your preferred editor
```

**Required Configuration:**

```env
# Generate a secure secret key
SECRET_KEY=your-very-secure-random-secret-key

# Database connection
DATABASE_URL=mysql+pymysql://awsuser:your_password@localhost/aws_cost_analysis

# Email configuration (for Gmail)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-specific-password
MAIL_DEFAULT_SENDER=noreply@awscostanalysis.com

# AWS Region
AWS_REGION=us-east-1
```

**Note for Gmail Users:**
- Enable 2-Step Verification in your Google Account
- Generate an App Password: https://myaccount.google.com/apppasswords
- Use the App Password in MAIL_PASSWORD

### 6. Initialize Database

```bash
# Initialize the database tables
flask init-db

# Or use Python directly
python -c "from app import app, db; app.app_context().push(); db.create_all(); print('Database initialized!')"
```

### 7. Create Admin User (Optional)

```bash
flask create-admin
```

Or manually:

```python
python
>>> from app import app, db
>>> from models import User
>>> app.app_context().push()
>>> user = User(email='admin@example.com', iam_role_arn='arn:aws:iam::123456789012:role/YourRole')
>>> user.set_password('YourSecurePassword123!')
>>> user.is_verified = True
>>> db.session.add(user)
>>> db.session.commit()
>>> print('Admin user created!')
```

### 8. Configure AWS IAM Role

Create an IAM role in your AWS account with the following:

**Trust Relationship:**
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

### 9. Run the Application

```bash
# Development mode
python app.py

# Or using Flask CLI
flask run --host=0.0.0.0 --port=5000
```

The application will be available at: http://localhost:5000

### 10. Test the Application

1. Open http://localhost:5000 in your browser
2. Click "Sign Up" to create an account
3. Enter your email, password, and IAM Role ARN
4. Log in with your credentials
5. Enable 2FA from the profile page (recommended)
6. View your AWS cost analysis on the dashboard

## Security Features

### Two-Factor Authentication (2FA)

1. Log in to your account
2. Go to Profile page
3. Scan the QR code with your authenticator app (Google Authenticator, Authy, etc.)
4. Enter the 6-digit code to enable 2FA
5. Future logins will require the 2FA code

### Email Notifications

You'll receive email notifications for:
- New account registration
- New login from any device
- 2FA enabled/disabled
- Security events

### Rate Limiting

Protection against brute force attacks:
- Login: 5 attempts per minute
- Signup: 10 per hour
- General API: 200 per day

## Production Deployment

### 1. Update Configuration

```env
FLASK_ENV=production
FLASK_DEBUG=False
SESSION_COOKIE_SECURE=True
```

### 2. Use Production WSGI Server

```bash
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 3. Set Up Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 4. Enable HTTPS

```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d your-domain.com
```

### 5. Set Up Systemd Service

Create `/etc/systemd/system/aws-cost-analysis.service`:

```ini
[Unit]
Description=AWS Cost Analysis Application
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/ai-aws-cost-analysis
Environment="PATH=/path/to/ai-aws-cost-analysis/venv/bin"
ExecStart=/path/to/ai-aws-cost-analysis/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 app:app

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable aws-cost-analysis
sudo systemctl start aws-cost-analysis
```

## Troubleshooting

### Database Connection Issues

```bash
# Test MySQL connection
mysql -u awsuser -p aws_cost_analysis

# Check if tables exist
SHOW TABLES;
```

### Email Not Sending

- Verify SMTP credentials
- Check firewall rules for port 587
- For Gmail, ensure App Password is used
- Check application logs for errors

### AWS IAM Role Issues

- Verify the role ARN format
- Check trust relationship
- Ensure Cost Explorer permissions
- Test with AWS CLI: `aws sts assume-role --role-arn YOUR_ROLE_ARN --role-session-name test`

### 2FA Not Working

- Ensure device time is synchronized
- Try multiple codes (they refresh every 30 seconds)
- Regenerate QR code if needed

## Support

For issues or questions:
1. Check the logs: `tail -f /var/log/aws-cost-analysis.log`
2. Review error messages in the browser console
3. Verify all environment variables are set correctly

## License

This project is licensed under the MIT License.
