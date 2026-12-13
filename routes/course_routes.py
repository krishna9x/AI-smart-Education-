import uuid
import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, Response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import (
    db, Course, Chapter, Lesson, Enrollment, LessonProgress, Certificate,
    Notification, LessonVideo, LessonQuiz, CourseQuestionBank, CourseQuizAttempt, CourseExamAttempt
)
from services.video_service import VideoService
from services.course_generator_service import CourseGeneratorService
from services.assessment_service import (
    get_course_workflow_status, start_course_quiz, submit_course_quiz,
    start_course_exam, submit_course_exam
)
from services.pdf_service import generate_text_document_pdf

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

    # Exclude BPT/Medical/Physiotherapy courses from CS-focused catalog
    _bpt_exclusions = ['physiotherapy', 'bpt', 'medical', 'anatomy', 'healthcare', 'rehabilitation']
    query = Course.query.filter_by(is_published=True)
    for _excl in _bpt_exclusions:
        query = query.filter(
            ~Course.category.ilike(f'%{_excl}%'),
            ~Course.discipline.ilike(f'%{_excl}%')
        )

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
        if c[0] and not any(excl in c[0].lower() for excl in _bpt_exclusions)
    )))

    disciplines = sorted(list(set(
        c[0] for c in db.session.query(Course.discipline).filter_by(is_published=True).distinct().all()
        if c[0] and not any(excl in c[0].lower() for excl in _bpt_exclusions)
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
    
    workflow = None
    if current_user.is_authenticated:
        enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course.id).first()
        if enrollment:
            is_enrolled = True
            progress = enrollment.progress_percent
        workflow = get_course_workflow_status(current_user.id, course)
            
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
        first_lesson=first_lesson,
        workflow=workflow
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
        
        if pct >= 100.0:
            note_exists = Notification.query.filter_by(
                user_id=current_user.id,
                title=f'Lessons Completed: {course.title}'
            ).first()
            if not note_exists:
                note = Notification(
                    user_id=current_user.id,
                    title=f'Lessons Completed: {course.title}',
                    message=f'You completed 100% of lessons in "{course.title}"! Take the 20-Question Course Quiz to unlock your Final Exam.',
                    link=url_for('courses.detail', slug=course.slug)
                )
                db.session.add(note)
                flash('All lessons completed! Your 20-Question Course Quiz is now unlocked.', 'success')
                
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


# ==============================================================================
# COURSE STUDY BOOK (ONLINE READER & PDF DOWNLOAD)
# ==============================================================================

def _compile_course_book_sections(course):
    sections = [
        (
            "Course Syllabus & Overview",
            f"Course: {course.title}\nCategory: {course.category} | Level: {course.level} | Duration: {course.duration_hours} Hours\n\n"
            f"{course.description or ''}\n\n"
            "Assessment Structure:\n"
            "1. Complete 100% of all modules and lessons.\n"
            "2. Pass the 20-Question Course Quiz (minimum 50%).\n"
            "3. Pass the 35-Question Final Examination (minimum 60%).\n"
            "4. Earn your Official Verified Certificate signed by Founder Krishna Tiwari."
        )
    ]
    for ch in course.chapters:
        chapter_parts = []
        for l_idx, les in enumerate(ch.lessons, start=1):
            body = les.content or f"Detailed study material for {les.title}."
            chapter_parts.append(f"Lesson {l_idx}: {les.title} ({les.duration_mins} mins)\n\n{body}")
        chapter_parts.append(
            f"Module Practice Exercises ({ch.title}):\n"
            "1. Summarize the core theoretical principles covered in this module.\n"
            "2. Implement a working example demonstrating the key algorithm or workflow.\n"
            "3. Test your knowledge with the end-of-course 20-question Quiz."
        )
        sections.append((ch.title, "\n\n---\n\n".join(chapter_parts)))
    return sections


@course_bp.route('/<slug>/book')
def course_book(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    sections = _compile_course_book_sections(course)
    return render_template('courses/book.html', course=course, sections=sections)


@course_bp.route('/<slug>/book/pdf')
def course_book_pdf(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    sections = _compile_course_book_sections(course)
    pdf_bytes = generate_text_document_pdf(
        title=f"{course.title} -- Complete Study Book",
        subtitle=f"{course.category} | {course.level} | {course.duration_hours} Hours",
        sections=sections
    )
    safe_name = f"{secure_filename(course.slug) or 'course_book'}_study_book.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{safe_name}"'}
    )


# ==============================================================================
# 20-QUESTION COURSE QUIZ WORKFLOW
# ==============================================================================

@course_bp.route('/<slug>/quiz')
@login_required
def take_quiz(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    result_pair, err = start_course_quiz(current_user.id, course)
    if err:
        flash(err, 'warning')
        return redirect(url_for('courses.detail', slug=course.slug))

    attempt, questions = result_pair
    return render_template('courses/quiz_take.html', course=course, attempt=attempt, questions=questions)


@course_bp.route('/<slug>/quiz/<int:attempt_id>/submit', methods=['POST'])
@login_required
def submit_quiz(slug, attempt_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    attempt = CourseQuizAttempt.query.filter_by(id=attempt_id, user_id=current_user.id, course_id=course.id).first_or_404()
    time_taken = request.form.get('time_taken_seconds', 0, type=int)
    attempt, newly_submitted = submit_course_quiz(attempt, request.form, time_taken_seconds=time_taken)
    if newly_submitted:
        flash(
            f"Course Quiz submitted! Score: {attempt.score}/{attempt.total_questions} ({attempt.percentage}%).",
            'success' if attempt.is_passed else 'warning'
        )
    return redirect(url_for('courses.quiz_result', slug=course.slug, attempt_id=attempt.id))


@course_bp.route('/<slug>/quiz/result/<int:attempt_id>')
@login_required
def quiz_result(slug, attempt_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    attempt = CourseQuizAttempt.query.filter_by(id=attempt_id, user_id=current_user.id, course_id=course.id).first_or_404()
    if attempt.status != 'submitted':
        return redirect(url_for('courses.take_quiz', slug=course.slug))

    q_ids = attempt.get_question_ids()
    q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
    opt_map = json.loads(attempt.option_map_json) if attempt.option_map_json else {}
    user_answers = attempt.get_answers()

    review = []
    for qid in q_ids:
        q = q_by_id.get(qid)
        if not q:
            continue
        mapping = opt_map.get(str(qid), {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'})
        orig_texts = {'A': q.option_a, 'B': q.option_b, 'C': q.option_c, 'D': q.option_d}
        disp_options = {k: orig_texts[mapping[k]] for k in ['A', 'B', 'C', 'D']}
        correct_disp = next((k for k, v in mapping.items() if v == q.correct_option.strip().upper()), 'A')
        selected = user_answers.get(str(qid), '')
        review.append({
            'question_text': q.question_text,
            'options': disp_options,
            'selected': selected,
            'correct_option': correct_disp,
            'is_correct': selected == correct_disp,
            'explanation': q.explanation
        })

    return render_template('courses/quiz_result.html', course=course, attempt=attempt, review=review)


# ==============================================================================
# 35-QUESTION FINAL EXAMINATION WORKFLOW
# ==============================================================================

@course_bp.route('/<slug>/exam')
@login_required
def take_exam(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    result_pair, err = start_course_exam(current_user.id, course)
    if err:
        flash(err, 'warning')
        return redirect(url_for('courses.detail', slug=course.slug))

    attempt, questions = result_pair
    return render_template('courses/exam_take.html', course=course, attempt=attempt, questions=questions)


@course_bp.route('/<slug>/exam/<int:attempt_id>/submit', methods=['POST'])
@login_required
def submit_exam(slug, attempt_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    attempt = CourseExamAttempt.query.filter_by(id=attempt_id, user_id=current_user.id, course_id=course.id).first_or_404()
    time_taken = request.form.get('time_taken_seconds', 0, type=int)
    attempt, newly_submitted = submit_course_exam(attempt, request.form, time_taken_seconds=time_taken)
    if newly_submitted:
        flash(
            f"Final Examination evaluated! Score: {attempt.correct_count}/{attempt.total_questions} ({attempt.percentage}%).",
            'success' if attempt.is_passed else 'warning'
        )
    return redirect(url_for('courses.exam_result', slug=course.slug, attempt_id=attempt.id))


@course_bp.route('/<slug>/exam/result/<int:attempt_id>')
@login_required
def exam_result(slug, attempt_id):
    course = Course.query.filter_by(slug=slug).first_or_404()
    attempt = CourseExamAttempt.query.filter_by(id=attempt_id, user_id=current_user.id, course_id=course.id).first_or_404()
    if attempt.status != 'submitted':
        return redirect(url_for('courses.take_exam', slug=course.slug))

    q_ids = attempt.get_question_ids()
    q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
    opt_map = json.loads(attempt.option_map_json) if attempt.option_map_json else {}
    user_answers = attempt.get_answers()

    review = []
    for qid in q_ids:
        q = q_by_id.get(qid)
        if not q:
            continue
        mapping = opt_map.get(str(qid), {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'})
        orig_texts = {'A': q.option_a, 'B': q.option_b, 'C': q.option_c, 'D': q.option_d}
        disp_options = {k: orig_texts[mapping[k]] for k in ['A', 'B', 'C', 'D']}
        correct_disp = next((k for k, v in mapping.items() if v == q.correct_option.strip().upper()), 'A')
        selected = user_answers.get(str(qid), '')
        review.append({
            'question_text': q.question_text,
            'difficulty': q.difficulty,
            'options': disp_options,
            'selected': selected,
            'correct_option': correct_disp,
            'is_correct': selected == correct_disp,
            'is_unattempted': selected == '',
            'explanation': q.explanation
        })

    cert = Certificate.query.filter_by(user_id=current_user.id, course_id=course.id).first()
    return render_template('courses/exam_result.html', course=course, attempt=attempt, review=review, certificate=cert)


@course_bp.route('/spoken-english-lab')
def spoken_english_lab():
    course = Course.query.filter_by(slug='professional-communication-skills-spoken-english-masterclass').first()
    return render_template('courses/spoken_english.html', course=course)
