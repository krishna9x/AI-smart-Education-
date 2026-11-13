from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Notification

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
            flash(f'Password reset instructions have been dispatched to {email}. (Demo: You may reset directly below)', 'info')
            return redirect(url_for('auth.reset_password', email=email))
        else:
            flash('No account registered with that email address.', 'warning')
    return render_template('auth/forgot_password.html')


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    email = request.args.get('email', '')
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not new_password or new_password != confirm_password:
            flash('Passwords do not match or are empty.', 'danger')
            return render_template('auth/reset_password.html', email=email)
            
        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(new_password)
            db.session.commit()
            flash('Your password has been reset successfully. Please log in with your new credentials.', 'success')
            return redirect(url_for('auth.login', role=user.role))
        else:
            flash('Account not found.', 'danger')
            
    return render_template('auth/reset_password.html', email=email)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out securely.', 'info')
    return redirect(url_for('main.index'))
