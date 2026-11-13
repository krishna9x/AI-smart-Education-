import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Exam, Question, ExamResult, Notification

exam_bp = Blueprint('exams', __name__, url_prefix='/exams')

@exam_bp.route('/')
@login_required
def index():
    exams = Exam.query.filter_by(is_published=True).order_by(Exam.created_at.desc()).all()
    results = ExamResult.query.filter_by(student_id=current_user.id).order_by(ExamResult.submitted_at.desc()).all()
    
    taken_exam_ids = [r.exam_id for r in results]
    latest_results = {r.exam_id: r for r in results}
    
    return render_template(
        'exams/index.html',
        exams=exams,
        results=results,
        taken_exam_ids=taken_exam_ids,
        latest_results=latest_results
    )


@exam_bp.route('/<int:id>/instructions')
@login_required
def instructions(id):
    exam = Exam.query.get_or_404(id)
    return render_template('exams/instructions.html', exam=exam)


@exam_bp.route('/<int:id>/take')
@login_required
def take(id):
    exam = Exam.query.get_or_404(id)
    questions = exam.questions.all()
    
    if not questions:
        flash('This examination currently has no questions assigned. Please check back later.', 'warning')
        return redirect(url_for('exams.index'))
        
    return render_template('exams/take.html', exam=exam, questions=questions)


@exam_bp.route('/<int:id>/submit', methods=['POST'])
@login_required
def submit(id):
    exam = Exam.query.get_or_404(id)
    questions = exam.questions.all()
    
    # Process submitted answers from form
    # answers format: {question_id: selected_option}
    student_answers = {}
    total_score = 0
    total_possible = 0
    
    for q in questions:
        total_possible += q.marks
        user_choice = request.form.get(f'q_{q.id}', '').strip().upper()
        student_answers[str(q.id)] = user_choice
        
        if user_choice == q.correct_option.strip().upper():
            total_score += q.marks
            
    pct = round((total_score / total_possible * 100), 1) if total_possible > 0 else 0.0
    passed = total_score >= exam.passing_marks
    
    result = ExamResult(
        exam_id=exam.id,
        student_id=current_user.id,
        score=total_score,
        total_marks=total_possible,
        percentage=pct,
        is_passed=passed,
        answers_json=json.dumps(student_answers)
    )
    db.session.add(result)
    
    # Notification
    status_str = "Passed 🎉" if passed else "Needs Improvement"
    note = Notification(
        user_id=current_user.id,
        title=f'Exam Results: {exam.title}',
        message=f'You scored {total_score}/{total_possible} ({pct}%) - Status: {status_str}',
        link=url_for('exams.result', result_id=result.id if result.id else 1)
    )
    db.session.add(note)
    db.session.commit()
    
    # Update notification link with exact result id
    note.link = url_for('exams.result', result_id=result.id)
    db.session.commit()
    
    flash(f'Examination completed! Your score: {total_score}/{total_possible} ({pct}%).', 'success' if passed else 'info')
    return redirect(url_for('exams.result', result_id=result.id))


@exam_bp.route('/result/<int:result_id>')
@login_required
def result(result_id):
    res = ExamResult.query.get_or_404(result_id)
    if res.student_id != current_user.id and not current_user.is_admin and not current_user.is_teacher:
        flash('Unauthorized to view this test score.', 'danger')
        return redirect(url_for('exams.index'))
        
    exam = res.exam
    questions = exam.questions.all()
    user_answers = res.get_answers()
    
    # Build detailed question review breakdown
    review = []
    correct_count = 0
    incorrect_count = 0
    unattempted_count = 0
    
    for q in questions:
        selected = user_answers.get(str(q.id), '')
        is_correct = (selected == q.correct_option.strip().upper())
        is_unattempted = not bool(selected)
        
        if is_correct:
            correct_count += 1
        elif is_unattempted:
            unattempted_count += 1
        else:
            incorrect_count += 1
            
        review.append({
            'question': q,
            'selected': selected,
            'is_correct': is_correct,
            'is_unattempted': is_unattempted,
            'correct_option': q.correct_option,
            'explanation': q.explanation or 'No detailed explanation provided for this question.'
        })
        
    return render_template(
        'exams/result.html',
        result=res,
        exam=exam,
        review=review,
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        unattempted_count=unattempted_count
    )
