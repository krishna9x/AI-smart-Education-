from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, Response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import (
    db, User, Course, Enrollment, Assignment, Submission, Exam, ExamResult,
    Attendance, Notification, Certificate, LessonProgress, Bookmark,
    CourseQuizAttempt, CourseExamAttempt, Conversation, EmailLog,
    SchoolChapterProgress, SchoolVideoProgress, SchoolChapterQuizAttempt
)
from services.pdf_service import generate_certificate_pdf

student_bp = Blueprint('student', __name__, url_prefix='/student')

@student_bp.before_request
@login_required
def require_student():
    # Allow admins to preview student screens if needed, otherwise ensure student role
    if current_user.role not in ['student', 'admin']:
        flash('Access restricted to students.', 'warning')
        return redirect(url_for('teacher.dashboard'))


@student_bp.route('/dashboard')
def dashboard():
    # Enrolled courses
    enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
    enrolled_courses = [e.course for e in enrollments]
    
    # Assignments & Submissions
    submitted_assignment_ids = [s.assignment_id for s in Submission.query.filter_by(student_id=current_user.id).all()]
    all_course_ids = [e.course_id for e in enrollments]
    
    pending_assignments = []
    if all_course_ids:
        pending_assignments = Assignment.query.filter(
            Assignment.course_id.in_(all_course_ids),
            ~Assignment.id.in_(submitted_assignment_ids)
        ).order_by(Assignment.due_date.asc()).limit(5).all()
        
    # Exams & Results
    taken_exam_ids = [r.exam_id for r in ExamResult.query.filter_by(student_id=current_user.id).all()]
    upcoming_exams = Exam.query.filter(~Exam.id.in_(taken_exam_ids), Exam.is_published == True).limit(4).all()
    recent_results = ExamResult.query.filter_by(student_id=current_user.id).order_by(ExamResult.submitted_at.desc()).limit(5).all()
    
    # Attendance
    attendance_pct = current_user.get_attendance_percentage()
    recent_attendance = Attendance.query.filter_by(student_id=current_user.id).order_by(Attendance.date.desc()).limit(10).all()
    
    # Completed lessons count & pending lessons
    completed_lessons_count = LessonProgress.query.filter_by(user_id=current_user.id, is_completed=True).count()
    total_enrolled_lessons = sum(e.course.total_lessons() for e in enrollments if e.course)
    pending_lessons_count = max(0, total_enrolled_lessons - completed_lessons_count)
    completed_courses_count = sum(1 for e in enrollments if e.is_completed)

    # Course Quiz & Final Exam Attempts
    quiz_attempts = CourseQuizAttempt.query.filter_by(
        user_id=current_user.id, status='submitted'
    ).order_by(CourseQuizAttempt.submitted_at.desc()).limit(8).all()
    course_exam_attempts = CourseExamAttempt.query.filter_by(
        user_id=current_user.id, status='submitted'
    ).order_by(CourseExamAttempt.submitted_at.desc()).limit(8).all()

    # Certificates earned & downloaded
    certs = Certificate.query.filter_by(user_id=current_user.id).order_by(Certificate.issue_date.desc()).all()
    certificates_count = len(certs)
    downloaded_certificates_count = sum(1 for c in certs if (c.download_count or 0) > 0)

    # Recent learning activity
    recent_activity = LessonProgress.query.filter_by(
        user_id=current_user.id, is_completed=True
    ).order_by(LessonProgress.completed_at.desc()).limit(6).all()

    # Class 11-12 School progress, AI conversations & Email notification logs
    school_chapters_done = SchoolChapterProgress.query.filter_by(user_id=current_user.id, is_completed=True).count()
    school_videos_watched = SchoolVideoProgress.query.filter_by(user_id=current_user.id).count()
    school_quiz_attempts = SchoolChapterQuizAttempt.query.filter_by(user_id=current_user.id).order_by(SchoolChapterQuizAttempt.submitted_at.desc()).limit(5).all()
    ai_conversations_count = Conversation.query.filter_by(user_id=current_user.id).count()
    email_logs = EmailLog.query.filter_by(user_id=current_user.id).order_by(EmailLog.created_at.desc()).limit(6).all()
    
    # Unread notifications
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(6).all()
    
    # Time-based greeting
    current_hour = datetime.now().hour
    if current_hour < 12:
        greeting = "Good Morning"
    elif current_hour < 17:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"
        
    return render_template(
        'student/dashboard.html',
        enrollments=enrollments,
        enrolled_courses=enrolled_courses,
        pending_assignments=pending_assignments,
        upcoming_exams=upcoming_exams,
        recent_results=recent_results,
        attendance_pct=attendance_pct,
        recent_attendance=recent_attendance,
        completed_lessons_count=completed_lessons_count,
        pending_lessons_count=pending_lessons_count,
        completed_courses_count=completed_courses_count,
        quiz_attempts=quiz_attempts,
        course_exam_attempts=course_exam_attempts,
        certificates=certs,
        certificates_count=certificates_count,
        downloaded_certificates_count=downloaded_certificates_count,
        recent_activity=recent_activity,
        school_chapters_done=school_chapters_done,
        school_videos_watched=school_videos_watched,
        school_quiz_attempts=school_quiz_attempts,
        ai_conversations_count=ai_conversations_count,
        email_logs=email_logs,
        notifications=notifications,
        greeting=greeting
    )


@student_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        bio = request.form.get('bio', '').strip()
        phone = request.form.get('phone', '').strip()
        department = request.form.get('department', '').strip()
        current_pwd = request.form.get('current_password', '')
        new_pwd = request.form.get('new_password', '')
        
        if name:
            current_user.name = name
        current_user.bio = bio
        current_user.phone = phone
        if department:
            current_user.department = department
            
        if current_pwd and new_pwd:
            if current_user.check_password(current_pwd):
                current_user.set_password(new_pwd)
                flash('Password updated successfully!', 'success')
            else:
                flash('Current password incorrect.', 'danger')
                
        db.session.commit()
        flash('Profile settings updated successfully!', 'success')
        return redirect(url_for('student.profile'))
        
    return render_template('student/profile.html')


@student_bp.route('/attendance')
def attendance():
    records = Attendance.query.filter_by(student_id=current_user.id).order_by(Attendance.date.desc()).all()
    total_classes = len(records)
    present_classes = sum(1 for r in records if r.status in ['Present', 'Late'])
    pct = round((present_classes / total_classes * 100), 1) if total_classes > 0 else 100.0
    
    # Subject-wise breakdown
    subjects = {}
    for r in records:
        if r.subject_name not in subjects:
            subjects[r.subject_name] = {'total': 0, 'present': 0}
        subjects[r.subject_name]['total'] += 1
        if r.status in ['Present', 'Late']:
            subjects[r.subject_name]['present'] += 1
            
    subject_stats = []
    for subj, data in subjects.items():
        s_pct = round((data['present'] / data['total'] * 100), 1) if data['total'] > 0 else 100.0
        subject_stats.append({
            'subject': subj,
            'total': data['total'],
            'present': data['present'],
            'percentage': s_pct,
            'is_low': s_pct < 75.0
        })
        
    return render_template(
        'student/attendance.html',
        records=records,
        total_classes=total_classes,
        present_classes=present_classes,
        overall_percentage=pct,
        subject_stats=subject_stats
    )


@student_bp.route('/certificates')
def certificates():
    certs = Certificate.query.filter_by(user_id=current_user.id).order_by(Certificate.issue_date.desc()).all()
    return render_template('student/certificates.html', certificates=certs)


@student_bp.route('/certificates/<cert_code>/download')
def download_certificate_pdf(cert_code):
    cert = Certificate.query.filter_by(certificate_code=cert_code).first_or_404()
    if cert.user_id != current_user.id and current_user.role != 'admin':
        flash('Unauthorized access to certificate.', 'danger')
        return redirect(url_for('student.certificates'))

    owner = User.query.get(cert.user_id)
    recipient = owner.name if owner else (cert.recipient_name or current_user.name)
    if not cert.recipient_name:
        cert.recipient_name = recipient
    cert.download_count = (cert.download_count or 0) + 1
    db.session.commit()

    issue_str = cert.issue_date.strftime('%B %d, %Y') if cert.issue_date else '2026'
    pdf_bytes = generate_certificate_pdf(
        recipient_name=recipient,
        course_title=cert.course.title,
        cert_code=cert.certificate_code,
        issue_date_str=issue_str,
        grade=cert.grade or 'A+',
        founder_name=cert.founder_name or 'KRISHNA TIWARI'
    )
    safe_name = f"Certificate_{secure_filename(cert.certificate_code)}.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{safe_name}"'}
    )


@student_bp.route('/leaderboard')
def leaderboard():
    # Top students ranked by completed lessons and exam scores
    students = User.query.filter_by(role='student', is_active=True).all()
    leaderboard_data = []
    
    for s in students:
        exam_points = sum(r.score for r in s.exam_results)
        lessons_points = LessonProgress.query.filter_by(user_id=s.id, is_completed=True).count() * 10
        total_points = exam_points + lessons_points + (s.streak_days or 1) * 5
        
        # Badges
        badges = []
        if (s.streak_days or 1) >= 5:
            badges.append({'name': 'Consistent Learner', 'icon': 'fa-fire', 'color': '#ff7675'})
        if s.exam_results.count() >= 2:
            badges.append({'name': 'Quiz Master', 'icon': 'fa-award', 'color': '#fdcb6e'})
        if s.certificates.count() >= 1:
            badges.append({'name': 'Course Certified', 'icon': 'fa-graduation-cap', 'color': '#0984e3'})
        if total_points >= 100:
            badges.append({'name': 'Top Scholar', 'icon': 'fa-crown', 'color': '#f1c40f'})
            
        leaderboard_data.append({
            'user': s,
            'points': total_points,
            'badges': badges,
            'exams_taken': s.exam_results.count(),
            'streak': s.streak_days or 1
        })
        
    leaderboard_data.sort(key=lambda x: x['points'], reverse=True)
    return render_template('student/leaderboard.html', leaderboard=leaderboard_data)


@student_bp.route('/bookmarks')
def bookmarks():
    user_bookmarks = Bookmark.query.filter_by(user_id=current_user.id).order_by(Bookmark.created_at.desc()).all()
    return render_template('student/bookmarks.html', bookmarks=user_bookmarks)


@student_bp.route('/bookmarks/toggle', methods=['POST'])
def toggle_bookmark():
    item_type = request.form.get('item_type', 'course')
    item_id = int(request.form.get('item_id', 0))
    title = request.form.get('title', 'Academic Resource')
    link = request.form.get('link', '#')
    
    existing = Bookmark.query.filter_by(user_id=current_user.id, item_type=item_type, item_id=item_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash(f'Removed "{title}" from bookmarks.', 'info')
    else:
        new_bm = Bookmark(user_id=current_user.id, item_type=item_type, item_id=item_id, title=title, link=link)
        db.session.add(new_bm)
        db.session.commit()
        flash(f'Added "{title}" to your bookmarks!', 'success')
        
    return redirect(request.referrer or url_for('student.bookmarks'))
