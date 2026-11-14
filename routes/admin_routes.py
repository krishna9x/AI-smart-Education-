from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from models import db, User, Course, Exam, StudyMaterial, Assignment, Submission, Announcement, Conversation, Subject, ExamResult, Certificate
from services.ai_service import AIService

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.before_request
@login_required
def require_admin():
    if not current_user.is_admin:
        flash('Administrator access required.', 'danger')
        return redirect(url_for('student.dashboard'))


@admin_bp.route('/dashboard')
def dashboard():
    total_students = User.query.filter_by(role='student').count()
    total_teachers = User.query.filter_by(role='teacher').count()
    total_courses = Course.query.count()
    total_exams = Exam.query.count()
    total_materials = StudyMaterial.query.count()
    total_conversations = Conversation.query.count()
    
    recent_users = User.query.order_by(User.created_at.desc()).limit(8).all()
    recent_courses = Course.query.order_by(Course.created_at.desc()).limit(5).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()
    
    return render_template(
        'admin/dashboard.html',
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        total_exams=total_exams,
        total_materials=total_materials,
        total_conversations=total_conversations,
        recent_users=recent_users,
        recent_courses=recent_courses,
        announcements=announcements
    )


@admin_bp.route('/users')
def users():
    role_filter = request.args.get('role', 'all')
    search_q = request.args.get('q', '').strip()
    
    query = User.query
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    if search_q:
        pattern = f"%{search_q}%"
        query = query.filter((User.name.ilike(pattern)) | (User.email.ilike(pattern)))
        
    all_users = query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users, current_role=role_filter, search_q=search_q)


@admin_bp.route('/users/toggle-status/<int:id>', methods=['POST'])
def toggle_user_status(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own administrative account.', 'warning')
        return redirect(url_for('admin.users'))
        
    user.is_active = not user.is_active
    db.session.commit()
    status_str = "activated" if user.is_active else "deactivated"
    flash(f'Account for {user.name} ({user.email}) has been {status_str}.', 'info')
    return redirect(url_for('admin.users'))


@admin_bp.route('/courses')
def courses():
    all_courses = Course.query.order_by(Course.created_at.desc()).all()
    return render_template('admin/courses.html', courses=all_courses)


@admin_bp.route('/courses/toggle-publish/<int:id>', methods=['POST'])
def toggle_course_publish(id):
    course = Course.query.get_or_404(id)
    course.is_published = not course.is_published
    db.session.commit()
    status = "published" if course.is_published else "unpublished"
    flash(f'Course "{course.title}" is now {status}.', 'success')
    return redirect(url_for('admin.courses'))


@admin_bp.route('/announcements', methods=['POST'])
def create_announcement():
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    target_role = request.form.get('target_role', 'all')
    
    if title and content:
        a = Announcement(title=title, content=content, target_role=target_role, posted_by=current_user.name)
        db.session.add(a)
        db.session.commit()
        flash('Announcement broadcasted to campus!', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/settings')
def settings():
    # Test OpenAI API configuration status
    openai_key_set = bool(current_app.config.get('OPENAI_API_KEY'))
    model_name = current_app.config.get('OPENAI_MODEL', 'gpt-4o-mini')
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')
    
    return render_template(
        'admin/settings.html',
        openai_key_set=openai_key_set,
        model_name=model_name,
        db_uri=db_uri
    )


@admin_bp.route('/subjects', methods=['GET', 'POST'])
def subjects():
    if request.method == 'POST':
        code = request.form.get('code', '').strip().upper()
        name = request.form.get('name', '').strip()
        department = request.form.get('department', 'Computer Science & Engineering')
        semester = int(request.form.get('semester', 5) or 5)
        credits = int(request.form.get('credits', 4) or 4)
        description = request.form.get('description', '').strip()
        
        if code and name:
            if Subject.query.filter_by(code=code).first():
                flash(f'Subject code {code} already registered.', 'warning')
            else:
                subj = Subject(code=code, name=name, department=department, semester=semester, credits=credits, description=description)
                db.session.add(subj)
                db.session.commit()
                flash(f'Subject {code} - {name} added to curriculum!', 'success')
        return redirect(url_for('admin.subjects'))
        
    all_subjects = Subject.query.order_by(Subject.semester.asc(), Subject.code.asc()).all()
    return render_template('admin/subjects.html', subjects=all_subjects)


@admin_bp.route('/subjects/delete/<int:id>', methods=['POST'])
def delete_subject(id):
    subj = Subject.query.get_or_404(id)
    db.session.delete(subj)
    db.session.commit()
    flash(f'Subject {subj.code} removed.', 'info')
    return redirect(url_for('admin.subjects'))


@admin_bp.route('/reports')
def reports():
    total_students = User.query.filter_by(role='student').count()
    total_teachers = User.query.filter_by(role='teacher').count()
    total_courses = Course.query.count()
    total_exams = Exam.query.count()
    total_results = ExamResult.query.count()
    total_passed = ExamResult.query.filter_by(is_passed=True).count()
    pass_rate = round((total_passed / total_results * 100), 1) if total_results > 0 else 100.0
    total_certs = Certificate.query.count()
    
    courses = Course.query.all()
    return render_template(
        'admin/reports.html',
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        total_exams=total_exams,
        total_results=total_results,
        pass_rate=pass_rate,
        total_certs=total_certs,
        courses=courses
    )
