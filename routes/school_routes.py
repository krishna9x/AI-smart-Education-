import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from models import (
    db, SchoolSubject, SchoolChapter, SchoolChapterProgress,
    SchoolVideoProgress, SchoolChapterQuizAttempt
)

school_bp = Blueprint('school', __name__, url_prefix='/school')

SUPPORTED_BOARDS = ['CBSE', 'ICSE / ISC', 'UP Board', 'Maharashtra State Board', 'RBSE', 'MP Board', 'Bihar Board']


@school_bp.route('/')
def index():
    class_level = request.args.get('class_level') or (current_user.selected_class if current_user.is_authenticated and current_user.selected_class else '12')
    stream = request.args.get('stream') or (current_user.selected_stream if current_user.is_authenticated and current_user.selected_stream else 'Science')
    board = request.args.get('board') or (current_user.selected_board if current_user.is_authenticated and current_user.selected_board else 'CBSE')
    medium = request.args.get('medium') or (current_user.selected_medium if current_user.is_authenticated and current_user.selected_medium else 'English')

    # Save preferences to logged-in student profile
    if current_user.is_authenticated and any(k in request.args for k in ('class_level', 'stream', 'board', 'medium')):
        current_user.selected_class = class_level
        current_user.selected_stream = stream
        current_user.selected_board = board
        current_user.selected_medium = medium
        db.session.commit()

    query = SchoolSubject.query.filter_by(class_level=str(class_level))
    if stream != 'all':
        query = query.filter_by(stream=stream)
    subjects = query.order_by(SchoolSubject.name.asc()).all()

    return render_template(
        'school/index.html',
        subjects=subjects,
        class_level=str(class_level),
        stream=stream,
        board=board,
        medium=medium,
        boards=SUPPORTED_BOARDS
    )


@school_bp.route('/subject/<slug>')
def subject_detail(slug):
    subject = SchoolSubject.query.filter_by(slug=slug).first_or_404()
    chapters = subject.chapters.all()
    active_ch_id = request.args.get('chapter_id', type=int)
    active_chapter = next((c for c in chapters if c.id == active_ch_id), chapters[0] if chapters else None)
    lang = request.args.get('lang') or ('hi' if (current_user.is_authenticated and current_user.selected_medium == 'Hindi') else 'en')

    completed_ch_ids = set()
    video_progress = None
    quiz_attempts = []
    if current_user.is_authenticated:
        completed_ch_ids = {
            p.chapter_id for p in SchoolChapterProgress.query.filter_by(
                user_id=current_user.id, subject_id=subject.id, is_completed=True
            ).all()
        }
        if active_chapter:
            video_progress = SchoolVideoProgress.query.filter_by(
                user_id=current_user.id, chapter_id=active_chapter.id
            ).first()
            quiz_attempts = SchoolChapterQuizAttempt.query.filter_by(
                user_id=current_user.id, chapter_id=active_chapter.id
            ).order_by(SchoolChapterQuizAttempt.submitted_at.desc()).limit(3).all()

    return render_template(
        'school/subject.html',
        subject=subject,
        chapters=chapters,
        active_chapter=active_chapter,
        lang=lang,
        completed_ch_ids=completed_ch_ids,
        video_progress=video_progress,
        quiz_attempts=quiz_attempts,
        mcqs=active_chapter.get_mcqs() if active_chapter else []
    )


@school_bp.route('/api/video-progress', methods=['POST'])
@login_required
def save_video_progress():
    data = request.get_json() or {}
    chapter_id = data.get('chapter_id')
    position = float(data.get('position', 0) or 0)
    duration = float(data.get('duration', 0) or 0)
    lang = data.get('lang', 'en')

    if not chapter_id:
        return jsonify({'error': 'chapter_id required'}), 400

    pct = round(min(100.0, (position / duration) * 100.0), 1) if duration > 0 else 0.0
    vp = SchoolVideoProgress.query.filter_by(user_id=current_user.id, chapter_id=chapter_id).first()
    if not vp:
        vp = SchoolVideoProgress(
            user_id=current_user.id,
            chapter_id=chapter_id,
            language=lang,
            last_position_sec=position,
            duration_sec=duration,
            progress_pct=pct
        )
        db.session.add(vp)
    else:
        vp.language = lang
        vp.last_position_sec = position
        if duration > 0:
            vp.duration_sec = duration
        vp.progress_pct = max(vp.progress_pct or 0.0, pct)
    db.session.commit()
    return jsonify({'success': True, 'progress_pct': vp.progress_pct, 'last_position_sec': vp.last_position_sec})


@school_bp.route('/api/chapter-complete', methods=['POST'])
@login_required
def toggle_chapter_complete():
    data = request.get_json() or {}
    chapter_id = data.get('chapter_id')
    chapter = SchoolChapter.query.get_or_404(chapter_id)
    existing = SchoolChapterProgress.query.filter_by(user_id=current_user.id, chapter_id=chapter.id).first()
    if not existing:
        existing = SchoolChapterProgress(
            user_id=current_user.id,
            chapter_id=chapter.id,
            subject_id=chapter.subject_id,
            is_completed=True
        )
        db.session.add(existing)
    else:
        existing.is_completed = True
    db.session.commit()
    return jsonify({'success': True, 'completed': True})


@school_bp.route('/api/chapter-quiz', methods=['POST'])
@login_required
def submit_chapter_quiz():
    data = request.get_json() or {}
    chapter_id = data.get('chapter_id')
    answers = data.get('answers') or {}
    chapter = SchoolChapter.query.get_or_404(chapter_id)
    mcqs = chapter.get_mcqs()
    if not mcqs:
        return jsonify({'error': 'No MCQs available for this chapter'}), 400

    score = 0
    results = []
    for idx, q in enumerate(mcqs):
        chosen = str(answers.get(str(idx), '')).strip().upper()
        correct = str(q.get('correct', 'A')).strip().upper()
        is_ok = (chosen == correct)
        if is_ok:
            score += 1
        results.append({
            'index': idx,
            'chosen': chosen,
            'correct': correct,
            'is_correct': is_ok,
            'explanation': q.get('explanation', '')
        })

    total = len(mcqs)
    pct = round((score / total) * 100.0, 1)
    attempt = SchoolChapterQuizAttempt(
        user_id=current_user.id,
        chapter_id=chapter.id,
        subject_id=chapter.subject_id,
        score=score,
        total_questions=total,
        percentage=pct
    )
    db.session.add(attempt)
    db.session.commit()
    return jsonify({'success': True, 'score': score, 'total': total, 'percentage': pct, 'results': results})
