import re
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, User, Course, Chapter, Lesson, Assignment, Submission, Exam, Question, Attendance, Notification, Enrollment

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

@teacher_bp.before_request
@login_required
def require_teacher():
    if current_user.role not in ['teacher', 'admin']:
        flash('Access restricted to faculty members.', 'warning')
        return redirect(url_for('student.dashboard'))


@teacher_bp.route('/dashboard')
def dashboard():
    my_courses = Course.query.filter_by(instructor_id=current_user.id).all()
    my_course_ids = [c.id for c in my_courses]
    
    # Total enrolled students across teacher's courses
    total_enrollments = sum(c.enrollments.count() for c in my_courses)
    
    # Assignments pending grading
    pending_submissions = []
    if my_course_ids:
        pending_submissions = Submission.query.join(Assignment).filter(
            Assignment.course_id.in_(my_course_ids),
            Submission.status == 'submitted'
        ).order_by(Submission.submitted_at.desc()).limit(8).all()
        
    # Exams created
    my_exams = Exam.query.filter_by(created_by=current_user.id).all()
    
    return render_template(
        'teacher/dashboard.html',
        my_courses=my_courses,
        total_enrollments=total_enrollments,
        pending_submissions=pending_submissions,
        my_exams=my_exams
    )


@teacher_bp.route('/courses')
def courses():
    my_courses = Course.query.filter_by(instructor_id=current_user.id).all()
    return render_template('teacher/courses.html', courses=my_courses)


@teacher_bp.route('/courses/create', methods=['GET', 'POST'])
def course_create():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Computer Science')
        level = request.form.get('level', 'Beginner')
        duration = int(request.form.get('duration_hours', 20) or 20)
        
        if not title or not description:
            flash('Title and description are required.', 'warning')
            return render_template('teacher/course_create.html')
            
        slug = re.sub(r'[^a-zA-Z0-9]+', '-', title.lower()).strip('-')
        # Check uniqueness
        if Course.query.filter_by(slug=slug).first():
            slug = f"{slug}-{int(datetime.now().timestamp())}"
            
        course = Course(
            title=title,
            slug=slug,
            description=description,
            category=category,
            level=level,
            duration_hours=duration,
            instructor_id=current_user.id
        )
        db.session.add(course)
        db.session.commit()
        
        # Add a default first chapter
        ch = Chapter(course_id=course.id, title="Module 1: Introduction & Fundamentals", order_num=1)
        db.session.add(ch)
        db.session.commit()
        
        flash(f'Course "{title}" created! You can now add chapters and lessons.', 'success')
        return redirect(url_for('teacher.course_chapters', id=course.id))
        
    return render_template('teacher/course_create.html')


@teacher_bp.route('/courses/<int:id>/chapters', methods=['GET', 'POST'])
def course_chapters(id):
    course = Course.query.get_or_404(id)
    if course.instructor_id != current_user.id and not current_user.is_admin:
        flash('Unauthorized access to course syllabus.', 'danger')
        return redirect(url_for('teacher.courses'))
        
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_chapter':
            title = request.form.get('chapter_title', '').strip()
            if title:
                order = course.chapters.count() + 1
                ch = Chapter(course_id=course.id, title=title, order_num=order)
                db.session.add(ch)
                db.session.commit()
                flash('Chapter added!', 'success')
                
        elif action == 'add_lesson':
            chapter_id = int(request.form.get('chapter_id'))
            lesson_title = request.form.get('lesson_title', '').strip()
            video_url = request.form.get('video_url', '').strip()
            content = request.form.get('content', '').strip()
            duration = int(request.form.get('duration_mins', 15) or 15)
            
            if lesson_title:
                ch = Chapter.query.get(chapter_id)
                order = ch.lessons.count() + 1 if ch else 1
                lesson = Lesson(
                    chapter_id=chapter_id,
                    title=lesson_title,
                    video_url=video_url,
                    content=content,
                    duration_mins=duration,
                    order_num=order
                )
                db.session.add(lesson)
                db.session.commit()
                flash('Lesson added to chapter!', 'success')
                
        return redirect(url_for('teacher.course_chapters', id=course.id))
        
    return render_template('teacher/course_chapters.html', course=course)


@teacher_bp.route('/assignments', methods=['GET', 'POST'])
def assignments():
    my_courses = Course.query.filter_by(instructor_id=current_user.id).all()
    my_course_ids = [c.id for c in my_courses]
    
    if request.method == 'POST':
        course_id = int(request.form.get('course_id'))
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        max_marks = int(request.form.get('max_marks', 100) or 100)
        due_date_str = request.form.get('due_date', '')
        
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
        except Exception:
            due_date = datetime.now(timezone.utc)
            
        assignment = Assignment(
            course_id=course_id,
            title=title,
            description=description,
            max_marks=max_marks,
            due_date=due_date,
            created_by=current_user.id
        )
        db.session.add(assignment)
        db.session.commit()
        flash('Assignment published to students!', 'success')
        return redirect(url_for('teacher.assignments'))
        
    assignments_list = Assignment.query.filter(Assignment.course_id.in_(my_course_ids)).all() if my_course_ids else []
    submissions = Submission.query.join(Assignment).filter(Assignment.course_id.in_(my_course_ids)).order_by(Submission.submitted_at.desc()).all() if my_course_ids else []
    
    return render_template('teacher/assignments.html', my_courses=my_courses, assignments=assignments_list, submissions=submissions)


@teacher_bp.route('/assignments/grade/<int:submission_id>', methods=['POST'])
def grade_submission(submission_id):
    sub = Submission.query.get_or_404(submission_id)
    marks = int(request.form.get('marks', 0))
    feedback = request.form.get('feedback', '').strip()
    
    sub.marks_obtained = marks
    sub.feedback = feedback
    sub.status = 'graded'
    sub.graded_at = datetime.now(timezone.utc)
    
    # Notify student
    note = Notification(
        user_id=sub.student_id,
        title='Assignment Evaluated',
        message=f'Your submission for "{sub.assignment.title}" has been graded: {marks}/{sub.assignment.max_marks}.',
        link=url_for('assignments.index')
    )
    db.session.add(note)
    db.session.commit()
    
    flash(f'Submission graded successfully ({marks} marks awarded).', 'success')
    return redirect(url_for('teacher.assignments'))


@teacher_bp.route('/exams', methods=['GET', 'POST'])
def exams():
    my_courses = Course.query.filter_by(instructor_id=current_user.id).all()
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subject = request.form.get('subject', '').strip()
        course_id = request.form.get('course_id') or None
        duration = int(request.form.get('duration_minutes', 30) or 30)
        total_marks = int(request.form.get('total_marks', 50) or 50)
        passing_marks = int(request.form.get('passing_marks', 20) or 20)
        instructions = request.form.get('instructions', '').strip()
        
        exam = Exam(
            title=title,
            subject=subject,
            course_id=int(course_id) if course_id else None,
            duration_minutes=duration,
            total_marks=total_marks,
            passing_marks=passing_marks,
            instructions=instructions,
            created_by=current_user.id
        )
        db.session.add(exam)
        db.session.commit()
        flash(f'Exam "{title}" created! Now add multiple choice questions.', 'success')
        return redirect(url_for('teacher.exam_questions', id=exam.id))
        
    exams_list = Exam.query.filter_by(created_by=current_user.id).all()
    return render_template('teacher/exams.html', exams=exams_list, my_courses=my_courses)


@teacher_bp.route('/exams/<int:id>/questions', methods=['GET', 'POST'])
def exam_questions(id):
    exam = Exam.query.get_or_404(id)
    if exam.created_by != current_user.id and not current_user.is_admin:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('teacher.exams'))
        
    if request.method == 'POST':
        q_text = request.form.get('question_text', '').strip()
        opt_a = request.form.get('option_a', '').strip()
        opt_b = request.form.get('option_b', '').strip()
        opt_c = request.form.get('option_c', '').strip()
        opt_d = request.form.get('option_d', '').strip()
        correct = request.form.get('correct_option', 'A')
        explanation = request.form.get('explanation', '').strip()
        marks = int(request.form.get('marks', 2) or 2)
        
        if q_text and opt_a and opt_b and opt_c and opt_d:
            q = Question(
                exam_id=exam.id,
                question_text=q_text,
                option_a=opt_a,
                option_b=opt_b,
                option_c=opt_c,
                option_d=opt_d,
                correct_option=correct,
                explanation=explanation,
                marks=marks
            )
            db.session.add(q)
            db.session.commit()
            flash('Question added to exam!', 'success')
            
        return redirect(url_for('teacher.exam_questions', id=exam.id))
        
    return render_template('teacher/exam_questions.html', exam=exam)


@teacher_bp.route('/attendance', methods=['GET', 'POST'])
def attendance():
    students = User.query.filter_by(role='student', is_active=True).all()
    courses = Course.query.filter_by(instructor_id=current_user.id).all()
    
    if request.method == 'POST':
        subject_name = request.form.get('subject_name', 'Data Structures & Algorithms')
        att_date_str = request.form.get('date', datetime.now().strftime('%Y-%m-%d'))
        att_date = datetime.strptime(att_date_str, '%Y-%m-%d').date()
        
        # Process each student status
        for s in students:
            status = request.form.get(f'status_{s.id}', 'Present')
            
            # Check if record already exists for date and student
            existing = Attendance.query.filter_by(student_id=s.id, date=att_date, subject_name=subject_name).first()
            if existing:
                existing.status = status
            else:
                att = Attendance(
                    student_id=s.id,
                    subject_name=subject_name,
                    date=att_date,
                    status=status,
                    marked_by=current_user.id
                )
                db.session.add(att)
                
        db.session.commit()
        flash(f'Attendance recorded for {att_date_str} ({subject_name})!', 'success')
        return redirect(url_for('teacher.attendance'))
        
    return render_template('teacher/attendance.html', students=students, courses=courses)


@teacher_bp.route('/students')
def students():
    my_courses = Course.query.filter_by(instructor_id=current_user.id).all()
    my_course_ids = [c.id for c in my_courses]
    
    # Get students enrolled in instructor courses
    students_data = []
    if my_course_ids:
        enrollments = Enrollment.query.filter(Enrollment.course_id.in_(my_course_ids)).all()
        student_set = {}
        for enr in enrollments:
            s = enr.student
            if s.id not in student_set:
                student_set[s.id] = {
                    'student': s,
                    'courses': [],
                    'attendance_pct': s.get_attendance_percentage(),
                    'submissions_count': s.submissions.count(),
                    'exam_results_count': s.exam_results.count()
                }
            student_set[s.id]['courses'].append(enr.course.title)
        students_data = list(student_set.values())
        
    return render_template('teacher/students.html', students=students_data, my_courses=my_courses)
