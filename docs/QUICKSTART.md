# Quick Start Guide - AWS Cost Analysis

Get up and running in 5 minutes!

## ✅ Prerequisites Check

Before starting, ensure you have:
- [ ] Python 3.8+ installed
- [ ] MySQL 5.7+ installed and running
- [ ] AWS IAM Role ARN ready
- [ ] Email account for SMTP (Gmail recommended)

## 🚀 Installation (5 Steps)

### Step 1: Install Dependencies (2 min)

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

### Step 2: Set Up Database (1 min)

```bash
# Create MySQL database
mysql -u root -p -e "CREATE DATABASE aws_cost_analysis;"
```

### Step 3: Configure Environment (1 min)

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your settings
nano .env
```

**Minimum required settings:**
```env
SECRET_KEY=your-random-secret-key-here
DATABASE_URL=mysql+pymysql://root:password@localhost/aws_cost_analysis
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
```

### Step 4: Initialize Database (30 sec)

```bash
python -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Database initialized!')"
```

### Step 5: Run Application (30 sec)

```bash
python app.py
```

🎉 **Done!** Open http://localhost:5000 in your browser

## 📝 First Time Setup

1. **Sign Up**
   - Click "Sign Up" button
   - Enter email and password
   - Provide your AWS IAM Role ARN
   - Click "Sign Up"

2. **Login**
   - Use your email and password
   - Click "Login"

3. **Enable 2FA (Recommended)**
   - Go to Profile page
   - Scan QR code with authenticator app
   - Enter 6-digit code
   - Click "Enable 2FA"

4. **View Dashboard**
   - See your AWS costs by service
   - View monthly totals
   - Analyze spending patterns

## 🔑 Getting AWS IAM Role ARN

### Quick Setup:

1. **Go to AWS IAM Console**
   - https://console.aws.amazon.com/iam/

2. **Create Role**
   - Click "Roles" → "Create role"
   - Select "AWS account" → "This account"
   - Click "Next"

3. **Attach Permissions**
   - Search for "Cost Explorer"
   - Select these policies:
     - `AWSCostExplorerReadOnlyAccess` (or create custom)
   - Click "Next"

4. **Name and Create**
   - Role name: `AWSCostAnalysisRole`
   - Click "Create role"

5. **Copy ARN**
   - Click on the created role
   - Copy the ARN (looks like: `arn:aws:iam::123456789012:role/AWSCostAnalysisRole`)

### Custom Policy (Minimal Permissions):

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

## 📧 Gmail App Password Setup

1. **Enable 2-Step Verification**
   - Go to https://myaccount.google.com/security
   - Enable 2-Step Verification

2. **Generate App Password**
   - Go to https://myaccount.google.com/apppasswords
   - Select "Mail" and "Other (Custom name)"
   - Name it "AWS Cost Analysis"
   - Copy the 16-character password

3. **Use in .env**
   ```env
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=abcd efgh ijkl mnop  # The 16-char password
   ```

## 🐛 Common Issues

### "ModuleNotFoundError"
```bash
# Make sure virtual environment is activated
source venv/bin/activate
pip install -r requirements.txt
```

### "Can't connect to MySQL"
```bash
# Check MySQL is running
sudo systemctl status mysql

# Test connection
mysql -u root -p
```

### "Invalid IAM Role ARN"
- Verify ARN format: `arn:aws:iam::123456789012:role/RoleName`
- Check role has Cost Explorer permissions
- Verify trust relationship allows your account

### "Email not sending"
- Use Gmail App Password (not regular password)
- Check SMTP settings in .env
- Verify firewall allows port 587

## 📚 Next Steps

- ✅ Read [SETUP.md](SETUP.md) for detailed configuration
- ✅ Read [README.md](README.md) for full documentation
- ✅ Enable 2FA for security
- ✅ Configure email notifications
- ✅ Set up production deployment

## 🎯 Testing the Application

### Test Signup
```bash
# Open browser to http://localhost:5000
# Click "Sign Up"
# Fill in the form
# Check email for welcome message
```

### Test Login
```bash
# Use your credentials
# Should redirect to dashboard
# Check email for login notification
```

### Test Dashboard
```bash
# Should see AWS cost breakdown
# Verify IAM role is working
# Check service costs are displayed
```

## 💡 Tips

1. **Use strong passwords** - At least 8 characters with mixed case, numbers, and symbols
2. **Enable 2FA immediately** - Adds extra security layer
3. **Keep IAM role minimal** - Only grant necessary permissions
4. **Monitor email notifications** - Stay aware of account activity
5. **Update regularly** - Keep dependencies up to date

## 🆘 Need Help?

- Check [SETUP.md](SETUP.md) for detailed instructions
- Review error messages in terminal
- Check application logs
- Verify all environment variables are set

## 🎉 Success Checklist

- [ ] Application runs without errors
- [ ] Can sign up new account
- [ ] Can log in successfully
- [ ] Dashboard shows AWS costs
- [ ] Email notifications work
- [ ] 2FA can be enabled
- [ ] Profile page accessible

---

**Congratulations!** You now have a fully functional AWS Cost Analysis application with authentication, 2FA, and email notifications! 🚀
