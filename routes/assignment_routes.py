import os
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, Assignment, Submission, Enrollment, Notification

assignment_bp = Blueprint('assignments', __name__, url_prefix='/assignments')

@assignment_bp.route('/')
@login_required
def index():
    if current_user.role == 'student':
        enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
        course_ids = [e.course_id for e in enrollments]
        assignments = Assignment.query.filter(Assignment.course_id.in_(course_ids)).order_by(Assignment.due_date.asc()).all() if course_ids else []
        
        # User submissions mapped by assignment_id
        user_submissions = {s.assignment_id: s for s in Submission.query.filter_by(student_id=current_user.id).all()}
        
        return render_template(
            'assignments/index.html',
            assignments=assignments,
            user_submissions=user_submissions
        )
    elif current_user.role == 'teacher':
        return redirect(url_for('teacher.assignments'))
    else:
        # Admin
        assignments = Assignment.query.order_by(Assignment.created_at.desc()).all()
        return render_template('assignments/index.html', assignments=assignments, user_submissions={})


@assignment_bp.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def detail(id):
    assignment = Assignment.query.get_or_404(id)
    submission = Submission.query.filter_by(assignment_id=assignment.id, student_id=current_user.id).first()
    
    if request.method == 'POST' and current_user.role == 'student':
        sub_text = request.form.get('submission_text', '').strip()
        file = request.files.get('file')
        
        saved_filename = None
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            unique_name = f"sub_{current_user.id}_{int(datetime.now().timestamp())}_{filename}"
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'assignments')
            os.makedirs(upload_dir, exist_ok=True)
            file.save(os.path.join(upload_dir, unique_name))
            saved_filename = unique_name
            
        if not sub_text and not saved_filename:
            flash('Please enter your written solution or attach a solution file.', 'warning')
            return render_template('assignments/detail.html', assignment=assignment, submission=submission)
            
        if not submission:
            submission = Submission(
                assignment_id=assignment.id,
                student_id=current_user.id,
                submission_text=sub_text,
                file_path=saved_filename,
                status='submitted'
            )
            db.session.add(submission)
        else:
            submission.submission_text = sub_text
            if saved_filename:
                submission.file_path = saved_filename
            submission.submitted_at = datetime.now(timezone.utc)
            submission.status = 'submitted'
            
        db.session.commit()
        flash('Assignment submitted successfully! Your instructor will evaluate it soon.', 'success')
        return redirect(url_for('assignments.detail', id=assignment.id))
        
    return render_template('assignments/detail.html', assignment=assignment, submission=submission)
