import uuid
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Course, Chapter, Lesson, Enrollment, LessonProgress, Certificate, Notification

course_bp = Blueprint('courses', __name__, url_prefix='/courses')

@course_bp.route('/')
def index():
    category = request.args.get('category', 'all')
    level = request.args.get('level', 'all')
    search_q = request.args.get('q', '').strip()
    
    query = Course.query.filter_by(is_published=True)
    
    if category != 'all':
        query = query.filter_by(category=category)
    if level != 'all':
        query = query.filter_by(level=level)
    if search_q:
        pattern = f"%{search_q}%"
        query = query.filter((Course.title.ilike(pattern)) | (Course.description.ilike(pattern)))
        
    courses_list = query.order_by(Course.created_at.desc()).all()
    
    # Check current user enrollments if logged in
    user_enrolled_ids = []
    if current_user.is_authenticated:
        user_enrolled_ids = [e.course_id for e in current_user.enrollments]
        
    categories = ['Computer Science', 'Web Development', 'Artificial Intelligence', 'Database Systems', 'Algorithms']
    
    return render_template(
        'courses/index.html',
        courses=courses_list,
        current_category=category,
        current_level=level,
        search_q=search_q,
        categories=categories,
        user_enrolled_ids=user_enrolled_ids
    )


@course_bp.route('/<slug>')
def detail(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    is_enrolled = False
    progress = 0
    enrollment = None
    
    if current_user.is_authenticated:
        enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course.id).first()
        if enrollment:
            is_enrolled = True
            progress = enrollment.progress_percent
            
    # Find first lesson for "Start Learning" button
    first_lesson = None
    first_ch = course.chapters.first()
    if first_ch:
        first_lesson = first_ch.lessons.first()
        
    return render_template(
        'courses/detail.html',
        course=course,
        is_enrolled=is_enrolled,
        enrollment=enrollment,
        progress=progress,
        first_lesson=first_lesson
    )


@course_bp.route('/<slug>/enroll', methods=['POST'])
@login_required
def enroll(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    
    existing = Enrollment.query.filter_by(user_id=current_user.id, course_id=course.id).first()
    if not existing:
        new_enrollment = Enrollment(user_id=current_user.id, course_id=course.id, progress_percent=0.0)
        db.session.add(new_enrollment)
        
        # Add welcome notification
        note = Notification(
            user_id=current_user.id,
            title='Course Enrolled!',
            message=f'You have successfully enrolled in "{course.title}". Start watching the lectures now!',
            link=url_for('courses.detail', slug=course.slug)
        )
        db.session.add(note)
        db.session.commit()
        flash(f'Successfully enrolled in {course.title}!', 'success')
    else:
        flash('You are already enrolled in this course.', 'info')
        
    return redirect(url_for('courses.detail', slug=course.slug))


@course_bp.route('/<slug>/learn/<int:lesson_id>')
@login_required
def learn(slug, lesson_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course.id).first()
    
    # Auto-enroll if not yet enrolled
    if not enrollment:
        enrollment = Enrollment(user_id=current_user.id, course_id=course.id, progress_percent=0.0)
        db.session.add(enrollment)
        db.session.commit()
        
    lesson = Lesson.query.get_or_404(lesson_id)
    
    # Mark lesson completed if user clicks complete
    mark_done = request.args.get('complete', 'false') == 'true'
    if mark_done:
        progress_record = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()
        if not progress_record:
            progress_record = LessonProgress(user_id=current_user.id, lesson_id=lesson.id, course_id=course.id, is_completed=True)
            db.session.add(progress_record)
            
        # Recalculate course percentage
        total_lessons = course.total_lessons()
        completed_lessons = LessonProgress.query.filter_by(user_id=current_user.id, course_id=course.id, is_completed=True).count()
        
        pct = round((completed_lessons / total_lessons * 100), 1) if total_lessons > 0 else 100.0
        enrollment.progress_percent = pct
        
        # Check 100% completion & award certificate
        if pct >= 100.0 and not enrollment.is_completed:
            enrollment.is_completed = True
            enrollment.completed_at = datetime.now(timezone.utc)
            
            # Generate certificate
            cert_code = f"SE-{course.id:03d}-{uuid.uuid4().hex[:6].upper()}"
            if not Certificate.query.filter_by(user_id=current_user.id, course_id=course.id).first():
                cert = Certificate(
                    certificate_code=cert_code,
                    user_id=current_user.id,
                    course_id=course.id,
                    grade='A+'
                )
                db.session.add(cert)
                
                # Notify student
                note = Notification(
                    user_id=current_user.id,
                    title='Course Completed! Certificate Earned 🎓',
                    message=f'Congratulations! You completed {course.title}. View your official certificate now.',
                    link=url_for('student.certificates')
                )
                db.session.add(note)
                flash('Congratulations! You completed the course and earned an official Certificate of Completion!', 'success')
                
        db.session.commit()
        
    # Get all completed lesson IDs for this student
    completed_ids = [p.lesson_id for p in LessonProgress.query.filter_by(user_id=current_user.id, course_id=course.id, is_completed=True).all()]
    
    # Find next and previous lessons
    all_lessons = []
    for ch in course.chapters:
        for les in ch.lessons:
            all_lessons.append(les)
            
    cur_idx = -1
    for idx, l in enumerate(all_lessons):
        if l.id == lesson.id:
            cur_idx = idx
            break
            
    prev_lesson = all_lessons[cur_idx - 1] if cur_idx > 0 else None
    next_lesson = all_lessons[cur_idx + 1] if cur_idx < len(all_lessons) - 1 else None
    
    return render_template(
        'courses/lesson.html',
        course=course,
        lesson=lesson,
        enrollment=enrollment,
        completed_ids=completed_ids,
        prev_lesson=prev_lesson,
        next_lesson=next_lesson
    )
