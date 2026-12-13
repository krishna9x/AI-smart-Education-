import re
import secrets
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, LiveClass

live_bp = Blueprint('live', __name__, url_prefix='/live')


def _slugify(text):
    slug = re.sub(r'[^a-z0-9]+', '-', (text or '').lower()).strip('-')
    return slug[:60] or 'session'


@live_bp.route('/')
def index():
    category = (request.args.get('category') or '').strip()
    status = (request.args.get('status') or '').strip()
    lang = (request.args.get('lang') or '').strip()
    q = (request.args.get('q') or '').strip()

    query = LiveClass.query
    if category and category != 'All':
        query = query.filter(LiveClass.category == category)
    if status and status != 'all':
        query = query.filter(LiveClass.status == status)
    if lang and lang != 'all':
        query = query.filter(LiveClass.language == lang)
    if q:
        like_q = f'%{q}%'
        query = query.filter(
            (LiveClass.title.ilike(like_q)) |
            (LiveClass.subject.ilike(like_q)) |
            (LiveClass.instructor.ilike(like_q))
        )

    sessions = query.order_by(
        db.case((LiveClass.status == 'live', 0), (LiveClass.status == 'upcoming', 1), else_=2),
        LiveClass.scheduled_at.asc()
    ).all()

    counts = {
        'total': LiveClass.query.count(),
        'live': LiveClass.query.filter_by(status='live').count(),
        'bpt': LiveClass.query.filter_by(category='BPT').count(),
        'tech': LiveClass.query.filter_by(category='Technical').count(),
        'school': LiveClass.query.filter_by(category='Class 11 & 12').count(),
    }

    return render_template(
        'live/index.html',
        sessions=sessions,
        counts=counts,
        active_category=category or 'All',
        active_status=status or 'all',
        active_lang=lang or 'all',
        search_query=q
    )


@live_bp.route('/join/<int:class_id>')
def join(class_id):
    session_obj = LiveClass.query.get_or_404(class_id)
    session_obj.join_count = (session_obj.join_count or 0) + 1
    db.session.commit()
    return render_template('live/room.html', live_class=session_obj)


@live_bp.route('/create', methods=['POST'])
@login_required
def create():
    if current_user.role not in ('teacher', 'admin'):
        flash('Only faculty or admin can schedule live classes.', 'warning')
        return redirect(url_for('live.index'))

    title = (request.form.get('title') or '').strip()
    category = (request.form.get('category') or 'Technical').strip()
    subject = (request.form.get('subject') or 'General').strip()
    language = (request.form.get('language') or 'bilingual').strip()
    description = (request.form.get('description') or '').strip()
    status = (request.form.get('status') or 'live').strip()
    duration_min = int(request.form.get('duration_min') or 60)
    recording_url = (request.form.get('recording_url') or '').strip() or None

    if not title:
        flash('Class title is required.', 'danger')
        return redirect(url_for('live.index'))

    slug = f"SmartEdu-{_slugify(title)}-{secrets.token_hex(3)}"
    meeting_url = f"https://meet.jit.si/{slug}"

    new_cls = LiveClass(
        title=title,
        category=category,
        subject=subject,
        instructor=current_user.name,
        language=language,
        description=description,
        room_slug=slug,
        meeting_url=meeting_url,
        recording_url=recording_url,
        status=status if status in ('live', 'upcoming', 'recorded') else 'live',
        scheduled_at=datetime.now(timezone.utc),
        duration_min=max(15, min(240, duration_min)),
        created_by=current_user.id
    )
    db.session.add(new_cls)
    db.session.commit()
    flash(f'Live class "{title}" scheduled successfully!', 'success')
    return redirect(url_for('live.index'))
