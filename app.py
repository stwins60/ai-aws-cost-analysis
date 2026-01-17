from flask import Flask, jsonify, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
import boto3
import os
from datetime import datetime
import qrcode
import io
import base64

# Load environment variables from .env file
load_dotenv()

from config import Config
from models import db, User, LoginAttempt, EmailNotification
from forms import (
    SignupForm, LoginForm, TwoFactorForm, Enable2FAForm, 
    UpdateIAMRoleForm, PasswordResetRequestForm, PasswordResetForm
)
from utils import (
    mail, send_email, send_login_notification, send_signup_notification,
    send_2fa_enabled_notification, log_login_attempt, check_failed_login_attempts,
    get_boto3_client_with_role, validate_iam_role
)
from bedrock_utils import analyze_costs_with_bedrock, get_cost_recommendations, format_analysis_for_display

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Configure AWS credentials from environment variables
# This allows the application to call AWS STS to assume user roles
if os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY'):
    boto3.setup_default_session(
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_REGION', 'us-east-1')
    )
    app.logger.info('AWS credentials loaded from environment variables')
    
    # Validate AWS credentials on startup
    try:
        sts_client = boto3.client('sts')
        identity = sts_client.get_caller_identity()
        app.logger.info(f'AWS credentials validated. Account: {identity["Account"]}, ARN: {identity["Arn"]}')
    except Exception as e:
        app.logger.error(f'AWS credentials validation failed: {str(e)}')
        app.logger.error('IAM role assumption will not work. Please check your AWS credentials in .env file.')
else:
    app.logger.warning('AWS credentials not found in environment. Will use default credential chain (instance role, etc.)')

# Initialize extensions
db.init_app(app)
mail.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=app.config['RATELIMIT_STORAGE_URL']
)

@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login"""
    return User.query.get(int(user_id))


# Helper function to get user's AWS client
def get_user_aws_client(service):
    """Get AWS client using current user's IAM role"""
    if not current_user.is_authenticated:
        return None, 'User not authenticated'
    
    if not current_user.iam_role_arn:
        return None, 'IAM Role ARN not configured. Please update your profile.'
    
    return get_boto3_client_with_role(
        service, 
        current_user.iam_role_arn,
        app.config['AWS_REGION']
    )


def list_used_services():
    """List all AWS services used in the account with costs"""
    ce, error = get_user_aws_client('ce')
    
    if error:
        return None, error
    
    try:
        now = datetime.utcnow()
        start = now.replace(day=1).strftime('%Y-%m-%d')
        end = now.strftime('%Y-%m-%d')
        
        response = ce.get_cost_and_usage(
            TimePeriod={'Start': start, 'End': end},
            Granularity='MONTHLY',
            Metrics=['UnblendedCost'],
            GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
        )
        
        services = [
            {
                'service': g['Keys'][0],
                'cost': float(g['Metrics']['UnblendedCost']['Amount']),
                'unit': g['Metrics']['UnblendedCost']['Unit']
            }
            for g in response['ResultsByTime'][0]['Groups']
        ]
        
        # Sort by cost descending
        services.sort(key=lambda x: x['cost'], reverse=True)
        
        return services, None
        
    except Exception as e:
        return None, f'Failed to fetch AWS cost data: {str(e)}'


# ============================================================================
# PUBLIC ROUTES
# ============================================================================

@app.route('/')
def index():
    """Landing page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/signup', methods=['GET', 'POST'])
@limiter.limit("10 per hour")
def signup():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = SignupForm()
    
    if form.validate_on_submit():
        try:
            # Validate IAM role before creating account
            is_valid, error = validate_iam_role(form.iam_role_arn.data)
            if not is_valid:
                flash(f'IAM Role validation failed: {error}', 'danger')
                return render_template('signup.html', form=form)
            
            # Create new user
            user = User(
                email=form.email.data.lower(),
                iam_role_arn=form.iam_role_arn.data
            )
            user.set_password(form.password.data)
            
            db.session.add(user)
            db.session.commit()
            
            # Send welcome email
            send_signup_notification(user)
            
            # Log the signup
            app.logger.info(f'New user registered: {user.email}')
            
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f'Signup error: {str(e)}')
            flash('An error occurred during registration. Please try again.', 'danger')
    
    return render_template('signup.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        email = form.email.data.lower()
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent', '')
        
        # Check for too many failed attempts
        if check_failed_login_attempts(email, ip_address):
            log_login_attempt(email, ip_address, user_agent, False, failure_reason='Too many attempts')
            flash('Too many failed login attempts. Please try again in 15 minutes.', 'danger')
            return render_template('login.html', form=form)
        
        # Find user
        user = User.query.filter_by(email=email).first()
        
        if user is None or not user.check_password(form.password.data):
            log_login_attempt(email, ip_address, user_agent, False, 
                            user_id=user.id if user else None,
                            failure_reason='Invalid credentials')
            flash('Invalid email or password.', 'danger')
            return render_template('login.html', form=form)
        
        if not user.is_active:
            log_login_attempt(email, ip_address, user_agent, False, 
                            user_id=user.id,
                            failure_reason='Account disabled')
            flash('Your account has been disabled. Please contact support.', 'danger')
            return render_template('login.html', form=form)
        
        # Check if 2FA is enabled
        if user.is_2fa_enabled:
            # Store user ID in session for 2FA verification
            session['2fa_user_id'] = user.id
            session['remember_me'] = form.remember_me.data
            return redirect(url_for('verify_2fa'))
        
        # Log successful login
        log_login_attempt(email, ip_address, user_agent, True, user_id=user.id)
        
        # Login user
        login_user(user, remember=form.remember_me.data)
        user.update_last_login()
        
        # Send login notification email
        send_login_notification(user, ip_address, user_agent)
        
        flash(f'Welcome back, {user.email}!', 'success')
        
        # Redirect to next page or dashboard
        next_page = request.args.get('next')
        return redirect(next_page) if next_page else redirect(url_for('dashboard'))
    
    return render_template('login.html', form=form)


@app.route('/verify-2fa', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def verify_2fa():
    """Verify 2FA token"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    user_id = session.get('2fa_user_id')
    if not user_id:
        flash('Session expired. Please log in again.', 'warning')
        return redirect(url_for('login'))
    
    user = User.query.get(user_id)
    if not user:
        session.pop('2fa_user_id', None)
        flash('Invalid session. Please log in again.', 'danger')
        return redirect(url_for('login'))
    
    form = TwoFactorForm()
    
    if form.validate_on_submit():
        if user.verify_totp(form.token.data):
            # Clear 2FA session data
            session.pop('2fa_user_id', None)
            remember_me = session.pop('remember_me', False)
            
            # Log successful login
            ip_address = request.remote_addr
            user_agent = request.headers.get('User-Agent', '')
            log_login_attempt(user.email, ip_address, user_agent, True, user_id=user.id)
            
            # Login user
            login_user(user, remember=remember_me)
            user.update_last_login()
            
            # Send login notification
            send_login_notification(user, ip_address, user_agent)
            
            flash(f'Welcome back, {user.email}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid authentication code. Please try again.', 'danger')
    
    return render_template('verify_2fa.html', form=form)


@app.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


# ============================================================================
# PROTECTED ROUTES
# ============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard - analyze AWS costs"""
    services, error = list_used_services()
    
    if error:
        flash(error, 'danger')
        services = []
    
    # Calculate total cost
    total_cost = sum(s['cost'] for s in services) if services else 0
    
    # Get AI-powered analysis and recommendations using Bedrock
    ai_analysis = None
    ai_recommendations = []
    bedrock_error = None
    
    if services and total_cost > 0:
        # Get detailed analysis
        analysis_text, analysis_error = analyze_costs_with_bedrock(services, total_cost)
        if analysis_text:
            ai_analysis = format_analysis_for_display(analysis_text)
        elif analysis_error:
            bedrock_error = analysis_error
            app.logger.warning(f'Bedrock analysis failed: {analysis_error}')
        
        # Get quick recommendations
        recommendations, rec_error = get_cost_recommendations(services, total_cost)
        if recommendations:
            ai_recommendations = recommendations
        elif rec_error:
            app.logger.warning(f'Bedrock recommendations failed: {rec_error}')
    
    return render_template('dashboard.html', 
                         services=services, 
                         total_cost=total_cost,
                         user=current_user,
                         ai_analysis=ai_analysis,
                         ai_recommendations=ai_recommendations,
                         bedrock_error=bedrock_error)


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile page"""
    iam_form = UpdateIAMRoleForm()
    enable_2fa_form = Enable2FAForm()
    
    # Handle IAM role update
    if iam_form.validate_on_submit() and 'iam_role_arn' in request.form:
        # Validate the new IAM role
        is_valid, error = validate_iam_role(iam_form.iam_role_arn.data)
        if not is_valid:
            flash(f'IAM Role validation failed: {error}', 'danger')
        else:
            current_user.iam_role_arn = iam_form.iam_role_arn.data
            db.session.commit()
            flash('IAM Role ARN updated successfully!', 'success')
            return redirect(url_for('profile'))
    
    # Pre-fill IAM form
    if request.method == 'GET':
        iam_form.iam_role_arn.data = current_user.iam_role_arn
    
    # Generate QR code for 2FA if not enabled
    qr_code_data = None
    if not current_user.is_2fa_enabled:
        if not current_user.totp_secret:
            current_user.generate_totp_secret()
            db.session.commit()
        
        # Generate QR code
        totp_uri = current_user.get_totp_uri()
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        qr_code_data = base64.b64encode(buffer.getvalue()).decode()
    
    return render_template('profile.html', 
                         iam_form=iam_form,
                         enable_2fa_form=enable_2fa_form,
                         qr_code_data=qr_code_data,
                         user=current_user)


@app.route('/enable-2fa', methods=['POST'])
@login_required
def enable_2fa():
    """Enable two-factor authentication"""
    form = Enable2FAForm()
    
    if form.validate_on_submit():
        if current_user.verify_totp(form.token.data):
            current_user.is_2fa_enabled = True
            db.session.commit()
            
            # Send notification email
            send_2fa_enabled_notification(current_user)
            
            flash('Two-Factor Authentication enabled successfully!', 'success')
        else:
            flash('Invalid authentication code. Please try again.', 'danger')
    
    return redirect(url_for('profile'))


@app.route('/disable-2fa', methods=['POST'])
@login_required
def disable_2fa():
    """Disable two-factor authentication"""
    current_user.is_2fa_enabled = False
    current_user.totp_secret = None
    db.session.commit()
    
    flash('Two-Factor Authentication disabled.', 'info')
    return redirect(url_for('profile'))


@app.route('/analyze')
@login_required
def analyze():
    """Analyze AWS costs (redirect to dashboard)"""
    return redirect(url_for('dashboard'))


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


@app.errorhandler(429)
def ratelimit_handler(e):
    flash('Too many requests. Please slow down and try again later.', 'warning')
    return render_template('429.html'), 429


# ============================================================================
# CLI COMMANDS
# ============================================================================

@app.cli.command()
def init_db():
    """Initialize the database"""
    db.create_all()
    print('Database initialized successfully!')


@app.cli.command()
def create_admin():
    """Create an admin user"""
    email = input('Enter admin email: ')
    password = input('Enter admin password: ')
    iam_role = input('Enter IAM Role ARN: ')
    
    user = User(email=email.lower(), iam_role_arn=iam_role)
    user.set_password(password)
    user.is_verified = True
    
    db.session.add(user)
    db.session.commit()
    
    print(f'Admin user {email} created successfully!')


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
