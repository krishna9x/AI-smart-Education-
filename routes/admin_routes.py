import os
import csv
import io
import shutil
from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, Response
from flask_login import login_required, current_user
from sqlalchemy import func
from models import (
    db, User, Course, Exam, StudyMaterial, Assignment, Submission, Announcement,
    Conversation, Message, Subject, ExamResult, Certificate, Enrollment,
    LessonProgress, CourseQuizAttempt, CourseExamAttempt, VisionLabSession,
    DigitalBookReadingProgress, SchoolVideoProgress, PlatformFeedback, AdminAuditLog
)
from services.ai_service import AIService

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def _log_admin_action(action, target_type=None, target_id=None, details=None):
    try:
        entry = AdminAuditLog(
            admin_id=current_user.id,
            admin_email=current_user.email,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            details=details
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()

@admin_bp.before_request
@login_required
def require_admin():
    if not current_user.is_admin:
        flash('Administrator access required.', 'danger')
        return redirect(url_for('student.dashboard'))


@admin_bp.route('/dashboard')
def dashboard():
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = now - timedelta(days=7)
    month_start = now - timedelta(days=30)

    # User Analytics (Real DB Queries)
    total_users = User.query.count()
    total_students = User.query.filter_by(role='student').count()
    total_teachers = User.query.filter_by(role='teacher').count()
    active_users_count = User.query.filter_by(is_active=True).count()
    verified_users_count = User.query.filter_by(is_verified=True).count()
    google_users_count = User.query.filter_by(auth_provider='google').count()
    email_users_count = User.query.filter((User.auth_provider == 'local') | (User.auth_provider.is_(None))).count()

    new_today = User.query.filter(User.created_at >= today_start).count()
    new_week = User.query.filter(User.created_at >= week_start).count()
    new_month = User.query.filter(User.created_at >= month_start).count()

    dau = User.query.filter(User.last_login >= today_start).count()
    wau = User.query.filter(User.last_login >= week_start).count()
    mau = User.query.filter(User.last_login >= month_start).count()

    # Course & Assessment Analytics
    total_courses = Course.query.count()
    total_enrollments = Enrollment.query.count()
    completed_enrollments = Enrollment.query.filter_by(is_completed=True).count()
    certificates_issued = Certificate.query.count()
    popular_courses = db.session.query(
        Course.title, Course.slug, func.count(Enrollment.id).label('enr_cnt')
    ).outerjoin(Enrollment, Course.id == Enrollment.course_id).group_by(Course.id).order_by(func.count(Enrollment.id).desc()).limit(6).all()

    avg_quiz_pct = round(db.session.query(func.avg(CourseQuizAttempt.percentage)).filter(CourseQuizAttempt.status == 'submitted').scalar() or 0.0, 1)
    avg_exam_pct = round(db.session.query(func.avg(CourseExamAttempt.percentage)).filter(CourseExamAttempt.status == 'submitted').scalar() or 0.0, 1)

    # Platform Analytics
    total_exams = Exam.query.count()
    total_materials = StudyMaterial.query.count()
    total_conversations = Conversation.query.count()
    total_ai_messages = Message.query.count()
    vision_sessions_count = VisionLabSession.query.count()
    book_readers_count = DigitalBookReadingProgress.query.count()
    video_engagement_count = SchoolVideoProgress.query.count()
    total_completed_lessons = LessonProgress.query.filter_by(is_completed=True).count()

    # Feedback & Support
    feedbacks = PlatformFeedback.query.order_by(PlatformFeedback.created_at.desc()).limit(15).all()
    open_feedbacks_count = PlatformFeedback.query.filter(PlatformFeedback.status != 'resolved').count()
    audit_logs = AdminAuditLog.query.order_by(AdminAuditLog.created_at.desc()).limit(10).all()

    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_courses = Course.query.order_by(Course.created_at.desc()).limit(5).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()
    
    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        total_students=total_students,
        total_teachers=total_teachers,
        active_users_count=active_users_count,
        verified_users_count=verified_users_count,
        google_users_count=google_users_count,
        email_users_count=email_users_count,
        new_today=new_today,
        new_week=new_week,
        new_month=new_month,
        dau=dau, wau=wau, mau=mau,
        total_courses=total_courses,
        total_enrollments=total_enrollments,
        completed_enrollments=completed_enrollments,
        certificates_issued=certificates_issued,
        popular_courses=popular_courses,
        avg_quiz_pct=avg_quiz_pct,
        avg_exam_pct=avg_exam_pct,
        total_exams=total_exams,
        total_materials=total_materials,
        total_conversations=total_conversations,
        total_ai_messages=total_ai_messages,
        vision_sessions_count=vision_sessions_count,
        book_readers_count=book_readers_count,
        video_engagement_count=video_engagement_count,
        total_completed_lessons=total_completed_lessons,
        feedbacks=feedbacks,
        open_feedbacks_count=open_feedbacks_count,
        audit_logs=audit_logs,
        recent_users=recent_users,
        recent_courses=recent_courses,
        announcements=announcements
    )


@admin_bp.route('/users/export-csv')
def export_users_csv():
    """Exports permitted user records as CSV (never includes passwords, tokens, or API keys)."""
    users_list = User.query.order_by(User.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'User ID', 'Full Name', 'Email', 'Role', 'Auth Provider', 'Verified Email',
        'Account Active', 'Class', 'Stream', 'Board', 'Enrollments', 'Certificates',
        'Created At', 'Last Login'
    ])
    for u in users_list:
        writer.writerow([
            u.id, u.name, u.email, u.role, u.auth_provider or 'local',
            'Yes' if u.is_verified else 'No', 'Active' if u.is_active else 'Suspended',
            u.selected_class or '-', u.selected_stream or '-', u.selected_board or '-',
            u.enrollments.count(), u.certificates.count(),
            u.created_at.strftime('%Y-%m-%d %H:%M') if u.created_at else '',
            u.last_login.strftime('%Y-%m-%d %H:%M') if u.last_login else ''
        ])

    _log_admin_action('EXPORT_USERS_CSV', 'user', None, f'Exported {len(users_list)} user records')
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="smart_education_users_report.csv"'}
    )


@admin_bp.route('/users/<int:id>/progress')
def user_progress(id):
    u = User.query.get_or_404(id)
    enrollments = Enrollment.query.filter_by(user_id=u.id).all()
    quiz_attempts = CourseQuizAttempt.query.filter_by(user_id=u.id, status='submitted').order_by(CourseQuizAttempt.submitted_at.desc()).all()
    exam_attempts = CourseExamAttempt.query.filter_by(user_id=u.id, status='submitted').order_by(CourseExamAttempt.submitted_at.desc()).all()
    certs = Certificate.query.filter_by(user_id=u.id).all()
    return render_template('admin/user_progress.html', target_user=u, enrollments=enrollments, quiz_attempts=quiz_attempts, exam_attempts=exam_attempts, certs=certs)


@admin_bp.route('/feedback/<int:id>/resolve', methods=['POST'])
def resolve_feedback(id):
    fb = PlatformFeedback.query.get_or_404(id)
    new_status = request.form.get('status', 'resolved')
    notes = request.form.get('admin_notes', '').strip()
    if new_status in ('open', 'in_progress', 'resolved'):
        fb.status = new_status
    if notes:
        fb.admin_notes = notes
    if fb.status == 'resolved':
        fb.resolved_at = datetime.now(timezone.utc)
    db.session.commit()
    _log_admin_action('UPDATE_FEEDBACK', 'feedback', fb.id, f'Status set to {fb.status}')
    flash(f'Feedback #{fb.id} updated to {fb.status}.', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/backup-db', methods=['POST'])
def backup_db():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'smart_education.db')
    if not os.path.exists(db_path):
        flash('Database file not found for backup.', 'danger')
        return redirect(url_for('admin.dashboard'))
    backup_dir = os.path.join(os.path.dirname(db_path), 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    dest = os.path.join(backup_dir, f'smart_education_backup_{ts}.db')
    shutil.copy2(db_path, dest)
    _log_admin_action('DATABASE_BACKUP', 'database', ts, f'Backup created: {os.path.basename(dest)}')
    flash(f'Database backup created successfully: {os.path.basename(dest)}', 'success')
    return redirect(url_for('admin.dashboard'))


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
    _log_admin_action('TOGGLE_USER_STATUS', 'user', user.id, f'{user.email} -> {status_str}')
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
