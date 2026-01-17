from flask import current_app
from flask_mail import Message, Mail
from datetime import datetime, timedelta
from models import LoginAttempt, EmailNotification, db
import boto3
from botocore.exceptions import ClientError

mail = Mail()

def send_email(to, subject, template):
    """Send email notification"""
    try:
        msg = Message(
            subject=subject,
            recipients=[to],
            html=template,
            sender=current_app.config['MAIL_DEFAULT_SENDER']
        )
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to send email to {to}: {str(e)}")
        return False


def send_login_notification(user, ip_address, user_agent):
    """Send email notification for new login"""
    try:
        # Check if we already sent a notification recently (within 1 hour)
        recent_notification = EmailNotification.query.filter_by(
            user_id=user.id,
            notification_type='login'
        ).filter(
            EmailNotification.sent_at > datetime.utcnow() - timedelta(hours=1)
        ).first()
        
        if recent_notification:
            return  # Don't spam user with notifications
        
        # Create notification record
        notification = EmailNotification(
            user_id=user.id,
            notification_type='login',
            ip_address=ip_address,
            device_info=user_agent
        )
        db.session.add(notification)
        db.session.commit()
        
        # Send email
        subject = 'New Login to Your AWS Cost Analysis Account'
        template = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #0066cc;">New Login Detected</h2>
                <p>Hello,</p>
                <p>We detected a new login to your AWS Cost Analysis account:</p>
                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <p style="margin: 5px 0;"><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
                    <p style="margin: 5px 0;"><strong>IP Address:</strong> {ip_address}</p>
                    <p style="margin: 5px 0;"><strong>Device:</strong> {user_agent[:100]}</p>
                </div>
                <p>If this was you, you can safely ignore this email.</p>
                <p>If you did not log in, please secure your account immediately by changing your password.</p>
                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated security notification from AWS Cost Analysis.
                </p>
            </div>
        </body>
        </html>
        """
        
        send_email(user.email, subject, template)
        
    except Exception as e:
        current_app.logger.error(f"Failed to send login notification: {str(e)}")


def send_signup_notification(user):
    """Send welcome email after signup"""
    try:
        subject = 'Welcome to AWS Cost Analysis'
        template = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #0066cc;">Welcome to AWS Cost Analysis!</h2>
                <p>Hello,</p>
                <p>Thank you for signing up for AWS Cost Analysis. Your account has been successfully created.</p>
                <div style="background-color: #f0f8ff; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #0066cc;">
                    <h3 style="margin-top: 0; color: #0066cc;">Getting Started</h3>
                    <ol style="margin: 10px 0; padding-left: 20px;">
                        <li>Log in to your dashboard</li>
                        <li>Verify your IAM Role ARN is correctly configured</li>
                        <li>Start analyzing your AWS costs</li>
                    </ol>
                </div>
                <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #ffc107;">
                    <h3 style="margin-top: 0; color: #856404;">Security Tip</h3>
                    <p style="margin: 0;">We recommend enabling Two-Factor Authentication (2FA) for enhanced security. You can enable it from your dashboard settings.</p>
                </div>
                <p>If you have any questions, please don't hesitate to contact our support team.</p>
                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated message from AWS Cost Analysis.
                </p>
            </div>
        </body>
        </html>
        """
        
        send_email(user.email, subject, template)
        
        # Create notification record
        notification = EmailNotification(
            user_id=user.id,
            notification_type='signup'
        )
        db.session.add(notification)
        db.session.commit()
        
    except Exception as e:
        current_app.logger.error(f"Failed to send signup notification: {str(e)}")


def send_2fa_enabled_notification(user):
    """Send notification when 2FA is enabled"""
    try:
        subject = 'Two-Factor Authentication Enabled'
        template = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #28a745;">Two-Factor Authentication Enabled</h2>
                <p>Hello,</p>
                <p>Two-Factor Authentication (2FA) has been successfully enabled on your AWS Cost Analysis account.</p>
                <div style="background-color: #d4edda; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #28a745;">
                    <p style="margin: 0;"><strong>Your account is now more secure!</strong></p>
                    <p style="margin: 10px 0 0 0;">You will need to enter a 6-digit code from your authenticator app each time you log in.</p>
                </div>
                <p>If you did not enable 2FA, please contact support immediately.</p>
                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated security notification from AWS Cost Analysis.
                </p>
            </div>
        </body>
        </html>
        """
        
        send_email(user.email, subject, template)
        
        # Create notification record
        notification = EmailNotification(
            user_id=user.id,
            notification_type='2fa_enabled'
        )
        db.session.add(notification)
        db.session.commit()
        
    except Exception as e:
        current_app.logger.error(f"Failed to send 2FA notification: {str(e)}")


def log_login_attempt(email, ip_address, user_agent, success, user_id=None, failure_reason=None):
    """Log login attempt for security tracking"""
    try:
        attempt = LoginAttempt(
            user_id=user_id,
            email=email.lower(),
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            failure_reason=failure_reason
        )
        db.session.add(attempt)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f"Failed to log login attempt: {str(e)}")


def check_failed_login_attempts(email, ip_address, time_window_minutes=15, max_attempts=5):
    """Check if there are too many failed login attempts"""
    try:
        cutoff_time = datetime.utcnow() - timedelta(minutes=time_window_minutes)
        
        # Check failed attempts by email
        email_attempts = LoginAttempt.query.filter(
            LoginAttempt.email == email.lower(),
            LoginAttempt.success == False,
            LoginAttempt.timestamp > cutoff_time
        ).count()
        
        # Check failed attempts by IP
        ip_attempts = LoginAttempt.query.filter(
            LoginAttempt.ip_address == ip_address,
            LoginAttempt.success == False,
            LoginAttempt.timestamp > cutoff_time
        ).count()
        
        return email_attempts >= max_attempts or ip_attempts >= max_attempts
        
    except Exception as e:
        current_app.logger.error(f"Failed to check login attempts: {str(e)}")
        return False


def get_boto3_client_with_role(service, role_arn, region='us-east-1'):
    """Get boto3 client using assumed role"""
    try:
        # Create STS client
        sts_client = boto3.client('sts', region_name=region)
        
        # Assume the role
        assumed_role = sts_client.assume_role(
            RoleArn=role_arn,
            RoleSessionName='AWSCostAnalysisSession',
            DurationSeconds=3600  # 1 hour
        )
        
        # Get temporary credentials
        credentials = assumed_role['Credentials']
        
        # Create service client with temporary credentials
        client = boto3.client(
            service,
            region_name=region,
            aws_access_key_id=credentials['AccessKeyId'],
            aws_secret_access_key=credentials['SecretAccessKey'],
            aws_session_token=credentials['SessionToken']
        )
        
        return client, None
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        
        if error_code == 'AccessDenied':
            # Provide more detailed error message
            detailed_error = (
                'Access denied when assuming IAM role. Possible causes:\n'
                '1. Your application AWS credentials lack sts:AssumeRole permission\n'
                '2. The IAM role trust policy does not allow your AWS account\n'
                '3. The role exists but has restrictive conditions\n\n'
                f'Technical details: {error_message}\n\n'
                'Run "python diagnose_aws.py" to diagnose the issue.'
            )
            return None, detailed_error
        elif error_code == 'InvalidClientTokenId':
            return None, 'Invalid AWS credentials. Please check your .env file has valid AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY.'
        elif error_code == 'NoSuchEntity':
            return None, f'IAM role not found. Please verify the role ARN is correct: {role_arn}'
        elif error_code == 'MalformedPolicyDocument':
            return None, 'The IAM role has a malformed trust policy. Please check the role configuration in AWS console.'
        else:
            return None, f'AWS Error ({error_code}): {error_message}'
            
    except Exception as e:
        error_msg = str(e)
        if 'Could not connect' in error_msg or 'Unable to locate credentials' in error_msg:
            return None, 'AWS credentials not configured. Please ensure AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are set in your .env file.'
        return None, f'Failed to assume role: {error_msg}'


def validate_iam_role(role_arn):
    """Validate IAM role by attempting to assume it"""
    try:
        client, error = get_boto3_client_with_role('sts', role_arn)
        if error:
            return False, error
        
        # Try to get caller identity to verify the role works
        client.get_caller_identity()
        return True, None
        
    except Exception as e:
        return False, f'Failed to validate IAM role: {str(e)}'
