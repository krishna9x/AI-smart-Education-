import uuid
import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db, Course, Chapter, Lesson, Enrollment, LessonProgress, Certificate, Notification, LessonVideo, LessonQuiz
from services.video_service import VideoService
from services.course_generator_service import CourseGeneratorService

course_bp = Blueprint('courses', __name__, url_prefix='/courses')

@course_bp.route('/')
def index():
    category = request.args.get('category', 'all')
    level = request.args.get('level', 'all')
    search_q = request.args.get('q', '').strip()
    discipline = request.args.get('discipline', 'all')
    autogen = request.args.get('autogen', 'false') == 'true'
    page = request.args.get('page', 1, type=int)
    per_page = 24

    query = Course.query.filter_by(is_published=True)

    if category != 'all':
        query = query.filter(Course.category.ilike(f"%{category}%"))
    if level != 'all':
        query = query.filter_by(level=level)
    if discipline != 'all':
        query = query.filter(Course.discipline.ilike(f"%{discipline}%"))
    if search_q:
        pattern = f"%{search_q}%"
        query = query.filter(
            (Course.title.ilike(pattern)) |
            (Course.description.ilike(pattern)) |
            (Course.category.ilike(pattern)) |
            (Course.discipline.ilike(pattern))
        )

    total_count = query.count()
    courses_list = query.order_by(Course.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    total_pages = max(1, (total_count + per_page - 1) // per_page)

    # Check if student requested auto-generation when course is not in database
    if autogen and search_q and not courses_list:
        try:
            new_course = CourseGeneratorService.generate_ai_course(search_q, student_user=current_user)
            flash(f'✨ "{new_course.title}" was not found in catalog, so AI automatically generated the complete course with video lectures, notes & quizzes!', 'success')
            return redirect(url_for('courses.detail', slug=new_course.slug))
        except Exception as e:
            flash(f'Auto-generation error: {e}', 'warning')

    # Check current user enrollments if logged in
    user_enrolled_ids = []
    if current_user.is_authenticated:
        user_enrolled_ids = [e.course_id for e in current_user.enrollments]

    categories = sorted(list(set(
        c[0] for c in db.session.query(Course.category).filter_by(is_published=True).distinct().all()
    )))

    disciplines = sorted(list(set(
        c[0] for c in db.session.query(Course.discipline).filter_by(is_published=True).distinct().all()
        if c[0]
    )))

    return render_template(
        'courses/index.html',
        courses=courses_list,
        current_category=category,
        current_level=level,
        current_discipline=discipline,
        search_q=search_q,
        categories=categories,
        disciplines=disciplines,
        user_enrolled_ids=user_enrolled_ids,
        total_count=total_count,
        page=page,
        total_pages=total_pages,
        per_page=per_page
    )


@course_bp.route('/generate-ai', methods=['GET', 'POST'])
@login_required
def generate_ai():
    """
    Multi-Disciplinary AI Course Architecture Endpoint.
    Generates structured modules, sequenced educational videos (with Hindi/English options),
    detailed notes, practical case studies/code, and checkpoint quizzes.
    """
    if request.method == 'POST':
        topic = request.form.get('topic', '').strip()
        if not topic:
            flash('Please enter a course topic, engineering discipline, or medical subject to architect.', 'warning')
            return redirect(url_for('courses.index'))
            
        try:
            course = CourseGeneratorService.generate_ai_course(topic, student_user=current_user)
            flash(f'🎉 Course "{course.title}" architected with video lectures, notes & quizzes across all modules!', 'success')
            return redirect(url_for('courses.detail', slug=course.slug))
        except Exception as e:
            flash(f'Error generating AI course: {str(e)}', 'danger')
            return redirect(url_for('courses.index'))
            
    topic = request.args.get('topic', '').strip()
    return render_template('courses/generate_ai.html', initial_topic=topic)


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
    
    # Dynamic video discovery & caching for any lesson lacking video records
    if lesson.videos.count() == 0:
        ch_title = lesson.chapter.title if lesson.chapter else ''
        VideoService.attach_videos_to_lesson(lesson, course.title, ch_title)

    # Mark lesson completed if user clicks complete
    mark_done = request.args.get('complete', 'false') == 'true'
    if mark_done:
        progress_record = LessonProgress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()
        if not progress_record:
            progress_record = LessonProgress(user_id=current_user.id, lesson_id=lesson.id, course_id=course.id, is_completed=True)
            db.session.add(progress_record)
            
        total_lessons = course.total_lessons()
        completed_lessons = LessonProgress.query.filter_by(user_id=current_user.id, course_id=course.id, is_completed=True).count()
        
        pct = round((completed_lessons / total_lessons * 100), 1) if total_lessons > 0 else 100.0
        enrollment.progress_percent = pct
        
        if pct >= 100.0 and not enrollment.is_completed:
            enrollment.is_completed = True
            enrollment.completed_at = datetime.now(timezone.utc)
            
            cert_code = f"SE-{course.id:03d}-{uuid.uuid4().hex[:6].upper()}"
            if not Certificate.query.filter_by(user_id=current_user.id, course_id=course.id).first():
                cert = Certificate(
                    certificate_code=cert_code,
                    user_id=current_user.id,
                    course_id=course.id,
                    grade='A+'
                )
                db.session.add(cert)
                
                note = Notification(
                    user_id=current_user.id,
                    title='Course Completed! Certificate Earned 🎓',
                    message=f'Congratulations! You completed {course.title}. View your official certificate now.',
                    link=url_for('student.certificates')
                )
                db.session.add(note)
                flash('Congratulations! You completed the course and earned an official Certificate of Completion!', 'success')
                
        db.session.commit()
        
    completed_ids = [p.lesson_id for p in LessonProgress.query.filter_by(user_id=current_user.id, course_id=course.id, is_completed=True).all()]
    
    # Ordered playlist navigation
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
    
    # Language filtering
    current_lang = request.args.get('lang', 'all')
    primary_video = lesson.get_primary_video(lang=None if current_lang == 'all' else current_lang)
    alternate_videos = lesson.get_alternate_videos(lang=None if current_lang == 'all' else current_lang)
    available_languages = lesson.get_available_languages()
    quizzes = lesson.quizzes.all()
    
    # Check if primary video has AI script
    ai_script_data = None
    if primary_video and hasattr(primary_video, 'ai_script') and primary_video.ai_script:
        try:
            ai_script_data = json.loads(primary_video.ai_script)
        except Exception:
            pass

    return render_template(
        'courses/lesson.html',
        course=course,
        lesson=lesson,
        enrollment=enrollment,
        completed_ids=completed_ids,
        prev_lesson=prev_lesson,
        next_lesson=next_lesson,
        primary_video=primary_video,
        alternate_videos=alternate_videos,
        available_languages=available_languages,
        current_lang=current_lang,
        quizzes=quizzes,
        ai_script_data=ai_script_data
    )


@course_bp.route('/api/switch-video', methods=['POST'])
@login_required
def switch_video():
    """
    API endpoint to switch the primary active video for a lesson.
    """
    data = request.get_json(silent=True) or request.form
    lesson_id = data.get('lesson_id')
    video_id = data.get('video_id')
    lang = data.get('lang')
    
    if not lesson_id or not video_id:
        return jsonify({'success': False, 'error': 'Missing parameters'}), 400
        
    target = VideoService.switch_primary_video(lesson_id, video_id, lang=lang)
    if target:
        return jsonify({
            'success': True,
            'video_id': target.video_id,
            'title': target.title,
            'channel_title': target.channel_title,
            'language': target.language,
            'embed_url': target.embed_url
        })
    return jsonify({'success': False, 'error': 'Target video not found'}), 404
