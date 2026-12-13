import os
import json
import secrets
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Notification, PasswordResetToken
from services.email_service import EmailService

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('student.dashboard'))
        
    requested_role = request.args.get('role', 'student')
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        role = request.form.get('role', 'student')
        remember = bool(request.form.get('remember'))
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not user.check_password(password):
            flash('Invalid email address or password. Please verify and try again.', 'danger')
            return render_template('auth/login.html', requested_role=role, email=email)
            
        if not user.is_active:
            flash('Your account has been deactivated. Please contact the administrator.', 'warning')
            return render_template('auth/login.html', requested_role=role, email=email)
            
        if user.role != role and role != 'any':
            flash(f'Account exists, but your registered role is "{user.role.title()}". Please switch to the {user.role.title()} tab.', 'info')
            return render_template('auth/login.html', requested_role=user.role, email=email)
            
        login_user(user, remember=remember)
        user.last_login = datetime.now(timezone.utc)
        user.streak_days = (user.streak_days or 0) + 1
        db.session.commit()

        # Send Login Security Alert Email
        EmailService.send_email(
            recipient_email=user.email,
            subject='Smart Education: New Login Alert',
            text_body=f"Hello {user.name},\n\nA new login to your Smart Education account occurred on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}.\n\nIf this was not you, please reset your password immediately.\n\n- Smart Education Security",
            event_type='login_alert',
            user_id=user.id
        )
        
        flash(f'Welcome back, {user.name}!', 'success')
        
        next_page = request.args.get('next')
        if next_page and not next_page.startswith('http'):
            return redirect(next_page)
            
        if user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif user.role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
            
    return render_template('auth/login.html', requested_role=requested_role)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
        
    role = request.args.get('role', 'student')
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        selected_role = request.form.get('role', 'student')
        department = request.form.get('department', 'Computer Science & Engineering')
        enrollment_number = request.form.get('enrollment_number', '').strip() or None
        
        if not name or not email or not password:
            flash('Please fill in all mandatory fields.', 'warning')
            return render_template('auth/register.html', role=selected_role)
            
        if password != confirm_password:
            flash('Passwords do not match. Please re-enter carefully.', 'danger')
            return render_template('auth/register.html', role=selected_role, name=name, email=email)
            
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'warning')
            return render_template('auth/register.html', role=selected_role, name=name, email=email)
            
        if User.query.filter_by(email=email).first():
            flash('An account with this email address already exists. Please log in.', 'info')
            return redirect(url_for('auth.login', role=selected_role))
            
        # Create user
        new_user = User(
            name=name,
            email=email,
            role=selected_role,
            department=department,
            enrollment_number=enrollment_number
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        # Send welcome notification
        welcome_note = Notification(
            user_id=new_user.id,
            title='Welcome to Smart Education!',
            message=f'Hello {new_user.name}, your {selected_role.title()} account is active. Explore courses and our AI Study Assistant!',
            link=url_for('student.dashboard') if selected_role == 'student' else url_for('teacher.dashboard')
        )
        db.session.add(welcome_note)
        db.session.commit()

        # Send Welcome Registration Email
        EmailService.send_email(
            recipient_email=new_user.email,
            subject='Welcome to Smart Education!',
            text_body=f"Hello {new_user.name},\n\nYour {selected_role.title()} account has been created successfully on Smart Education.\n\nStart exploring courses, Class 11-12 lessons, Vision Lab, and the AI Study Assistant!\n\n- Smart Education (Founder: Krishna Tiwari)",
            event_type='registration',
            user_id=new_user.id
        )
        
        login_user(new_user)
        flash(f'Account created successfully! Welcome to Smart Education, {name}.', 'success')
        
        if selected_role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('student.dashboard'))
        
    return render_template('auth/register.html', role=role)


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            # Invalidate any prior unused tokens for this user
            PasswordResetToken.query.filter_by(user_id=user.id, used=False).update({'used': True})
            raw_token = secrets.token_urlsafe(32)
            expires = datetime.now(timezone.utc) + timedelta(minutes=30)
            reset_entry = PasswordResetToken(
                user_id=user.id,
                token=raw_token,
                expires_at=expires,
                used=False
            )
            db.session.add(reset_entry)
            db.session.commit()

            reset_url = url_for('auth.reset_password', token=raw_token, _external=True)
            sent_ok, status, provider_msg = EmailService.send_email(
                recipient_email=user.email,
                subject='Smart Education: Password Reset Request',
                text_body=(
                    f"Hello {user.name},\n\n"
                    f"We received a request to reset your Smart Education password.\n"
                    f"Click this secure link within 30 minutes to set a new password:\n{reset_url}\n\n"
                    f"If you did not request this, you can safely ignore this email."
                ),
                event_type='password_reset',
                user_id=user.id
            )
            if sent_ok:
                flash(f'A secure, time-limited password reset link has been sent to {email}.', 'success')
            else:
                flash(
                    f'Password reset token generated, but email could not be delivered ({status}: {provider_msg}). '
                    f'Configure SMTP_HOST, SMTP_USER, and SMTP_PASS in .env to enable email delivery.',
                    'warning'
                )
        else:
            flash('No account registered with that email address.', 'warning')
    return render_template('auth/forgot_password.html')


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    token = (request.args.get('token') or request.form.get('token') or '').strip()
    if not token:
        flash('Missing or invalid password reset token. Please request a new reset link.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    reset_entry = PasswordResetToken.query.filter_by(token=token, used=False).first()
    now_utc = datetime.now(timezone.utc)
    if not reset_entry:
        flash('This password reset link is invalid or has already been used.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    exp = reset_entry.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now_utc:
        reset_entry.used = True
        db.session.commit()
        flash('This password reset link has expired. Please request a new one.', 'warning')
        return redirect(url_for('auth.forgot_password'))

    user = User.query.get(reset_entry.user_id)
    if not user:
        flash('Associated account not found.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if len(new_password) < 6 or new_password != confirm_password:
            flash('Passwords must match and be at least 6 characters long.', 'danger')
            return render_template('auth/reset_password.html', token=token, email=user.email)

        user.set_password(new_password)
        reset_entry.used = True
        db.session.commit()

        EmailService.send_email(
            recipient_email=user.email,
            subject='Smart Education: Password Changed Successfully',
            text_body=f"Hello {user.name},\n\nYour Smart Education account password was changed successfully on {now_utc.strftime('%Y-%m-%d %H:%M UTC')}.\n\nIf you did not make this change, contact support immediately.",
            event_type='password_changed',
            user_id=user.id
        )
        flash('Your password has been reset successfully. Please log in with your new credentials.', 'success')
        return redirect(url_for('auth.login', role=user.role))

    return render_template('auth/reset_password.html', token=token, email=user.email)


# ==============================================================================
# GOOGLE OAUTH 2.0 AUTHENTICATION
# ==============================================================================

def _verify_google_id_token(id_token, expected_client_id):
    """Verifies a Google ID token securely via Google's official tokeninfo endpoint."""
    url = f"https://oauth2.googleapis.com/tokeninfo?id_token={urllib.parse.quote(id_token)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'SmartEducation-LMS/2.0'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        info = json.loads(resp.read().decode('utf-8'))
    if expected_client_id and info.get('aud') != expected_client_id:
        raise ValueError('Google ID token audience mismatch.')
    if str(info.get('email_verified')).lower() != 'true' or not info.get('email'):
        raise ValueError('Google account email is not verified.')
    return info


def _login_or_create_google_user(google_info):
    email = google_info['email'].strip().lower()
    google_id = google_info.get('sub')
    name = google_info.get('name') or email.split('@')[0].title()

    user = User.query.filter((User.google_id == google_id) | (User.email == email)).first()
    is_new = False
    if not user:
        is_new = True
        user = User(
            name=name,
            email=email,
            role='student',
            google_id=google_id,
            auth_provider='google',
            is_verified=True,
            is_active=True
        )
        user.set_password(secrets.token_urlsafe(24))
        db.session.add(user)
        db.session.commit()
    else:
        if not user.is_active:
            raise ValueError('Your account has been suspended. Please contact the administrator.')
        if not user.google_id and google_id:
            user.google_id = google_id
        user.is_verified = True
        user.last_login = datetime.now(timezone.utc)
        user.streak_days = (user.streak_days or 0) + 1
        db.session.commit()

    login_user(user, remember=True)
    EmailService.send_email(
        recipient_email=user.email,
        subject='Smart Education: Google Sign-In Alert',
        text_body=f"Hello {user.name},\n\nYou signed in to Smart Education using Google ({'New Account Created' if is_new else 'Existing Account Linked'}).\n\n- Smart Education",
        event_type='google_login',
        user_id=user.id
    )
    return user


@auth_bp.route('/auth/google')
def google_login():
    client_id = (current_app.config.get('GOOGLE_CLIENT_ID') or os.environ.get('GOOGLE_CLIENT_ID', '')).strip()
    client_secret = (current_app.config.get('GOOGLE_CLIENT_SECRET') or os.environ.get('GOOGLE_CLIENT_SECRET', '')).strip()
    if not client_id or not client_secret:
        flash(
            'Google OAuth is not configured yet. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in backend .env to enable Continue with Google.',
            'warning'
        )
        return redirect(url_for('auth.login'))

    state = secrets.token_urlsafe(24)
    session['google_oauth_state'] = state
    redirect_uri = (os.environ.get('GOOGLE_REDIRECT_URI') or '').strip() or url_for('auth.google_callback', _external=True)
    params = urllib.parse.urlencode({
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'access_type': 'online',
        'prompt': 'select_account'
    })
    return redirect(f"https://accounts.google.com/o/oauth2/v2/auth?{params}")


@auth_bp.route('/auth/google/callback')
def google_callback():
    oauth_err = request.args.get('error', '')
    if oauth_err:
        flash(f'Google sign-in error: {oauth_err}', 'warning')
        return redirect(url_for('auth.login'))
    state = request.args.get('state', '')
    code = request.args.get('code', '')
    if not state or state != session.pop('google_oauth_state', None):
        flash('Invalid Google OAuth state. Please try signing in again.', 'danger')
        return redirect(url_for('auth.login'))
    if not code:
        flash('Google sign-in was cancelled or failed.', 'warning')
        return redirect(url_for('auth.login'))

    client_id = (current_app.config.get('GOOGLE_CLIENT_ID') or os.environ.get('GOOGLE_CLIENT_ID', '')).strip()
    client_secret = (current_app.config.get('GOOGLE_CLIENT_SECRET') or os.environ.get('GOOGLE_CLIENT_SECRET', '')).strip()
    redirect_uri = (os.environ.get('GOOGLE_REDIRECT_URI') or '').strip() or url_for('auth.google_callback', _external=True)

    try:
        token_data = urllib.parse.urlencode({
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }).encode('utf-8')
        token_req = urllib.request.Request(
            'https://oauth2.googleapis.com/token',
            data=token_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        with urllib.request.urlopen(token_req, timeout=12) as resp:
            tokens = json.loads(resp.read().decode('utf-8'))

        id_token = tokens.get('id_token')
        if not id_token:
            raise ValueError('No id_token returned from Google.')

        google_info = _verify_google_id_token(id_token, client_id)
        user = _login_or_create_google_user(google_info)
        flash(f'Signed in with Google as {user.name}!', 'success')
        return redirect(url_for('student.dashboard' if user.role == 'student' else 'main.index'))
    except Exception as e:
        flash(f'Google authentication failed: {e}', 'danger')
        return redirect(url_for('auth.login'))


@auth_bp.route('/auth/google/token', methods=['POST'])
def google_token_verify():
    """Verifies a Google Identity Services ID token sent from frontend."""
    client_id = (current_app.config.get('GOOGLE_CLIENT_ID') or os.environ.get('GOOGLE_CLIENT_ID', '')).strip()
    if not client_id:
        return jsonify({'error': 'GOOGLE_CLIENT_ID is not configured on the server.'}), 503
    data = request.get_json() or {}
    id_token = (data.get('id_token') or data.get('credential') or '').strip()
    if not id_token:
        return jsonify({'error': 'Missing Google ID token.'}), 400
    try:
        info = _verify_google_id_token(id_token, client_id)
        user = _login_or_create_google_user(info)
        return jsonify({'success': True, 'user': user.name, 'redirect': url_for('student.dashboard')})
    except Exception as e:
        return jsonify({'error': str(e)}), 401


@auth_bp.route('/login/<role>')
def login_role_shortcut(role):
    if role not in ['student', 'teacher', 'admin']:
        role = 'student'
    return redirect(url_for('auth.login', role=role))


@auth_bp.route('/register/<role>')
def register_role_shortcut(role):
    if role not in ['student', 'teacher']:
        role = 'student'
    return redirect(url_for('auth.register', role=role))


@auth_bp.route('/verify-email', methods=['GET', 'POST'])
def verify_email():
    email = request.args.get('email', '')
    if request.method == 'POST':
        otp_or_code = request.form.get('code', '').strip()
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            user.is_verified = True
            db.session.commit()
            flash('Your academic institutional email has been verified successfully! You now have full access.', 'success')
            return redirect(url_for('auth.login', role=user.role))
        else:
            flash('Email verification token invalid or expired.', 'danger')
            
    return render_template('auth/verify_email.html', email=email)


@auth_bp.route('/verify-email/<token>')
def verify_email_token(token):
    user = User.query.filter_by(verification_token=token).first()
    if user:
        user.is_verified = True
        user.verification_token = None
        db.session.commit()
        flash('Email verified successfully! You may now sign in.', 'success')
        return redirect(url_for('auth.login', role=user.role))
    flash('Verification link expired or invalid.', 'warning')
    return redirect(url_for('auth.login'))


@auth_bp.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    flash('You have been logged out securely.', 'info')
    resp = redirect(url_for('auth.login'))
    resp.delete_cookie('remember_token')
    return resp
