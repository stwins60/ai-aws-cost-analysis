from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Regexp
from models import User
import re

class SignupForm(FlaskForm):
    """User registration form"""
    
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Invalid email address'),
        Length(max=120)
    ])
    
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])
    
    iam_role_arn = StringField('AWS IAM Role ARN', validators=[
        DataRequired(message='IAM Role ARN is required'),
        Regexp(
            r'^arn:aws:iam::\d{12}:role/[\w+=,.@-]+$',
            message='Invalid IAM Role ARN format. Expected: arn:aws:iam::123456789012:role/RoleName'
        )
    ])
    
    submit = SubmitField('Sign Up')
    
    def validate_email(self, email):
        """Check if email already exists"""
        user = User.query.filter_by(email=email.data.lower()).first()
        if user:
            raise ValidationError('Email already registered. Please use a different email or login.')
    
    def validate_password(self, password):
        """Validate password strength"""
        pwd = password.data
        if not re.search(r'[A-Z]', pwd):
            raise ValidationError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', pwd):
            raise ValidationError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', pwd):
            raise ValidationError('Password must contain at least one number')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', pwd):
            raise ValidationError('Password must contain at least one special character')


class LoginForm(FlaskForm):
    """User login form"""
    
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Invalid email address')
    ])
    
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required')
    ])
    
    remember_me = BooleanField('Remember Me')
    
    submit = SubmitField('Login')


class TwoFactorForm(FlaskForm):
    """Two-factor authentication form"""
    
    token = StringField('6-Digit Code', validators=[
        DataRequired(message='Authentication code is required'),
        Length(min=6, max=6, message='Code must be 6 digits'),
        Regexp(r'^\d{6}$', message='Code must contain only numbers')
    ])
    
    submit = SubmitField('Verify')


class Enable2FAForm(FlaskForm):
    """Form to enable 2FA"""
    
    token = StringField('6-Digit Code', validators=[
        DataRequired(message='Authentication code is required'),
        Length(min=6, max=6, message='Code must be 6 digits'),
        Regexp(r'^\d{6}$', message='Code must contain only numbers')
    ])
    
    submit = SubmitField('Enable 2FA')


class UpdateIAMRoleForm(FlaskForm):
    """Form to update IAM role ARN"""
    
    iam_role_arn = StringField('AWS IAM Role ARN', validators=[
        DataRequired(message='IAM Role ARN is required'),
        Regexp(
            r'^arn:aws:iam::\d{12}:role/[\w+=,.@-]+$',
            message='Invalid IAM Role ARN format. Expected: arn:aws:iam::123456789012:role/RoleName'
        )
    ])
    
    submit = SubmitField('Update IAM Role')


class PasswordResetRequestForm(FlaskForm):
    """Form to request password reset"""
    
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Invalid email address')
    ])
    
    submit = SubmitField('Reset Password')


class PasswordResetForm(FlaskForm):
    """Form to reset password"""
    
    password = PasswordField('New Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])
    
    submit = SubmitField('Reset Password')
    
    def validate_password(self, password):
        """Validate password strength"""
        pwd = password.data
        if not re.search(r'[A-Z]', pwd):
            raise ValidationError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', pwd):
            raise ValidationError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', pwd):
            raise ValidationError('Password must contain at least one number')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', pwd):
            raise ValidationError('Password must contain at least one special character')
