import json
from datetime import datetime, timezone
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from models import (
    db,
    BptAcademicYear,
    BptBookmark,
    BptEnrollment,
    BptLesson,
    BptPracticalModule,
    BptQuiz,
    BptQuizResult,
    BptSemester,
    BptStudentProgress,
    BptSubject,
    BptUnit,
    BptVideoHistory,
    BptVideoLecture,
)
from services.ai_service import AIService
from services.bpt_video_service import BptVideoService

bpt_bp = Blueprint('bpt', __name__, url_prefix='/bpt')

UNIVERSITY_FRAMEWORKS = {
    'UGC / NCAHP Standard Framework': {
        'pattern': '8 Semesters (CBCS Credit Pattern) + 6 Months Compulsory Clinical Internship',
        'detail': 'National Commission for Allied and Healthcare Professions (NCAHP) competency-based model mapping core sciences in Years 1–2, clinical medicine/surgery in Year 3, specialized rehab & research in Year 4, and rotatory internship.'
    },
    'RGUHS Karnataka BPT': {
        'pattern': '4 Academic Years (Annual University Exams) + 6 Months Rotatory Internship',
        'detail': 'Rajiv Gandhi University of Health Sciences groups Semesters 1–2 into 1st BPT, 3–4 into 2nd BPT, 5–6 into 3rd BPT, and 7–8 into Final BPT with dedicated Research Project & Viva.'
    },
    'MUHS Maharashtra BPT': {
        'pattern': '4 Academic Years (Annual Exam + Clinical Posting Assessment) + 6 Months Internship',
        'detail': 'Maharashtra University of Health Sciences emphasizes early Kinesiotherapy/Electrotherapy practical examinations in Year 1–2 and Functional Diagnosis & ICF Integration in Years 3–4.'
    },
    'KUHS Kerala BPT': {
        'pattern': '4 Years Annual/Semester Regulated Framework + 6 Months Compulsory Internship',
        'detail': 'Kerala University of Health Sciences integrates Early Clinical Exposure from Year 2 and places strong emphasis on Community-Based Rehabilitation (CBR) and Electrodiagnosis.'
    },
    'GGSIPU Delhi BPT': {
        'pattern': '8 Semesters + Compulsory Hospital Internship Track',
        'detail': 'Guru Gobind Singh Indraprastha University follows semester-wise university theory & practical papers across all 8 semesters with internal continuous assessment.'
    }
}


def _recalculate_subject_enrollment(user_id, subject):
    """Recalculates and saves real completion percentage for a user's BptEnrollment."""
    enr = BptEnrollment.query.filter_by(user_id=user_id, subject_id=subject.id).first()
    if not enr:
        enr = BptEnrollment(
            user_id=user_id,
            subject_id=subject.id,
            university_board=session.get('bpt_university', 'UGC / NCAHP Standard Framework')[:100],
            progress_percent=0.0,
        )
        db.session.add(enr)
        db.session.flush()
    total = subject.total_lessons()
    completed = BptStudentProgress.query.filter_by(
        user_id=user_id, subject_id=subject.id, is_completed=True
    ).count()
    enr.progress_percent = round((completed / total) * 100.0, 1) if total > 0 else 0.0
    enr.last_accessed_at = datetime.now(timezone.utc)
    return enr


def _format_study_time(total_seconds):
    total_seconds = int(total_seconds or 0)
    hrs = total_seconds // 3600
    mins = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    if hrs > 0:
        return f"{hrs}h {mins}m"
    if mins > 0:
        return f"{mins}m {secs}s"
    return f"{secs}s"


# ==============================================================================
# HTML PAGE ROUTES
# ==============================================================================

@bpt_bp.route('/')
def index():
    """Main BPT Learning Portal: Years 1-4 + Internship, search, filters, university framework notice."""
    year_filter = request.args.get('year', 'all')
    sem_filter = request.args.get('semester', 'all')
    cat_filter = request.args.get('category', 'all')
    search_q = request.args.get('q', '').strip()
    req_univ = request.args.get('university')
    if req_univ and req_univ in UNIVERSITY_FRAMEWORKS:
        session['bpt_university'] = req_univ
    university = session.get('bpt_university', 'UGC / NCAHP Standard Framework')
    univ_info = UNIVERSITY_FRAMEWORKS.get(university, UNIVERSITY_FRAMEWORKS['UGC / NCAHP Standard Framework'])

    years = BptAcademicYear.query.order_by(BptAcademicYear.year_number).all()
    semesters = BptSemester.query.order_by(BptSemester.semester_number).all()

    subj_query = BptSubject.query.join(BptSemester)
    if year_filter != 'all' and year_filter.isdigit():
        subj_query = subj_query.filter(BptSemester.academic_year_id == int(year_filter))
    if sem_filter != 'all' and sem_filter.isdigit():
        subj_query = subj_query.filter(BptSemester.semester_number == int(sem_filter))
    if cat_filter != 'all':
        subj_query = subj_query.filter(BptSubject.category == cat_filter)
    if search_q:
        pat = f"%{search_q}%"
        subj_query = subj_query.filter(
            (BptSubject.title.ilike(pat)) |
            (BptSubject.code.ilike(pat)) |
            (BptSubject.category.ilike(pat)) |
            (BptSubject.introduction.ilike(pat)) |
            (BptSubject.syllabus_overview.ilike(pat))
        )

    subjects = subj_query.order_by(BptSemester.semester_number, BptSubject.code).all()
    categories = sorted(list({s[0] for s in db.session.query(BptSubject.category).distinct().all() if s[0]}))
    practicals = BptPracticalModule.query.order_by(BptPracticalModule.order_num).limit(6).all()

    enrolled_map = {}
    if current_user.is_authenticated:
        for e in BptEnrollment.query.filter_by(user_id=current_user.id).all():
            enrolled_map[e.subject_id] = e.progress_percent

    stats = {
        'total_subjects': BptSubject.query.count(),
        'total_lessons': BptLesson.query.count(),
        'total_videos': BptVideoLecture.query.filter_by(is_available=True).count(),
        'total_practicals': BptPracticalModule.query.count(),
        'total_quizzes': BptQuiz.query.count(),
    }

    return render_template(
        'bpt/index.html',
        years=years,
        semesters=semesters,
        subjects=subjects,
        categories=categories,
        practicals=practicals,
        enrolled_map=enrolled_map,
        stats=stats,
        current_year_filter=year_filter,
        current_sem_filter=sem_filter,
        current_cat_filter=cat_filter,
        search_q=search_q,
        university=university,
        univ_info=univ_info,
        university_options=list(UNIVERSITY_FRAMEWORKS.keys()),
    )


@bpt_bp.route('/dashboard')
@login_required
def dashboard():
    """Dedicated Student BPT Dashboard with real DB-persisted progress, history, scores & study time."""
    enrollments = BptEnrollment.query.filter_by(user_id=current_user.id).order_by(BptEnrollment.last_accessed_at.desc()).all()
    enrolled_subjects_count = len(enrollments)

    total_lessons_in_enrolled = sum(e.subject.total_lessons() for e in enrollments if e.subject)
    completed_progress_rows = BptStudentProgress.query.filter_by(user_id=current_user.id, is_completed=True).all()
    completed_lessons_count = len(completed_progress_rows)
    remaining_lessons_count = max(0, total_lessons_in_enrolled - completed_lessons_count)

    # Real study time across all BptStudentProgress records
    all_progress = BptStudentProgress.query.filter_by(user_id=current_user.id).all()
    total_study_seconds = sum(p.study_seconds or 0 for p in all_progress)
    study_time_formatted = _format_study_time(total_study_seconds)

    # Course completion percentage across enrolled subjects
    if enrollments:
        overall_completion_pct = round(sum(e.progress_percent for e in enrollments) / len(enrollments), 1)
    else:
        overall_completion_pct = 0.0

    # Semester progress breakdown (all 9 semesters)
    semesters = BptSemester.query.order_by(BptSemester.semester_number).all()
    completed_lesson_ids = {p.lesson_id for p in completed_progress_rows}
    semester_progress = []
    for sem in semesters:
        sem_subjs = sem.subjects.all()
        sem_total = sum(s.total_lessons() for s in sem_subjs)
        sem_done = sum(
            1 for s in sem_subjs for u in s.units for l in u.lessons
            if l.id in completed_lesson_ids
        )
        pct = round((sem_done / sem_total) * 100.0, 1) if sem_total > 0 else 0.0
        semester_progress.append({
            'semester_number': sem.semester_number,
            'title': sem.title,
            'subjects_count': len(sem_subjs),
            'total_lessons': sem_total,
            'completed_lessons': sem_done,
            'percentage': pct,
        })

    # Watched video history
    video_history = BptVideoHistory.query.filter_by(user_id=current_user.id).order_by(BptVideoHistory.watched_at.desc()).limit(10).all()

    # Bookmarks
    bookmarks = BptBookmark.query.filter_by(user_id=current_user.id).order_by(BptBookmark.created_at.desc()).all()

    # Quiz scores
    quiz_results = BptQuizResult.query.filter_by(user_id=current_user.id).order_by(BptQuizResult.submitted_at.desc()).limit(10).all()
    avg_quiz_score = round(sum(r.percentage for r in quiz_results) / len(quiz_results), 1) if quiz_results else 0.0

    # Continue Learning target
    continue_target = None
    last_prog = BptStudentProgress.query.filter_by(user_id=current_user.id).order_by(BptStudentProgress.updated_at.desc()).first()
    if last_prog and last_prog.subject and last_prog.lesson:
        ordered = last_prog.subject.all_ordered_lessons()
        next_uncomp = next((l for l in ordered if l.id not in completed_lesson_ids), last_prog.lesson)
        continue_target = {
            'subject': last_prog.subject,
            'lesson': next_uncomp,
            'progress': next((e.progress_percent for e in enrollments if e.subject_id == last_prog.subject_id), 0.0)
        }
    elif enrollments and enrollments[0].subject:
        first_les = enrollments[0].subject.all_ordered_lessons()[0] if enrollments[0].subject.all_ordered_lessons() else None
        if first_les:
            continue_target = {'subject': enrollments[0].subject, 'lesson': first_les, 'progress': enrollments[0].progress_percent}
    else:
        first_subj = BptSubject.query.order_by(BptSubject.id).first()
        if first_subj and first_subj.all_ordered_lessons():
            continue_target = {'subject': first_subj, 'lesson': first_subj.all_ordered_lessons()[0], 'progress': 0.0}

    return render_template(
        'bpt/dashboard.html',
        enrollments=enrollments,
        enrolled_subjects_count=enrolled_subjects_count,
        completed_lessons_count=completed_lessons_count,
        remaining_lessons_count=remaining_lessons_count,
        total_lessons_in_enrolled=total_lessons_in_enrolled,
        study_time_formatted=study_time_formatted,
        total_study_seconds=total_study_seconds,
        overall_completion_pct=overall_completion_pct,
        semester_progress=semester_progress,
        video_history=video_history,
        bookmarks=bookmarks,
        quiz_results=quiz_results,
        avg_quiz_score=avg_quiz_score,
        continue_target=continue_target,
    )


@bpt_bp.route('/semester/<int:sem_num>')
def semester_view(sem_num):
    semester = BptSemester.query.filter_by(semester_number=sem_num).first_or_404()
    semesters = BptSemester.query.order_by(BptSemester.semester_number).all()
    subjects = semester.subjects.order_by(BptSubject.code).all()

    enrolled_map = {}
    if current_user.is_authenticated:
        for e in BptEnrollment.query.filter_by(user_id=current_user.id).all():
            enrolled_map[e.subject_id] = e.progress_percent

    return render_template(
        'bpt/semester.html',
        semester=semester,
        semesters=semesters,
        subjects=subjects,
        enrolled_map=enrolled_map,
    )


@bpt_bp.route('/subject/<slug>')
def subject_detail(slug):
    subject = BptSubject.query.filter_by(slug=slug).first_or_404()
    units = subject.units.order_by(BptUnit.unit_number).all()
    ordered_lessons = subject.all_ordered_lessons()
    first_lesson = ordered_lessons[0] if ordered_lessons else None

    lang_filter = request.args.get('lang', 'all')
    subject_videos_en = subject.videos.filter_by(language='en', is_available=True).all()
    subject_videos_hi = subject.videos.filter_by(language='hi', is_available=True).all()
    playlist_videos = subject_videos_hi if lang_filter == 'hi' else (subject_videos_en if lang_filter == 'en' else subject.videos.filter_by(is_available=True).all())

    enrollment = None
    completed_ids = set()
    if current_user.is_authenticated:
        enrollment = BptEnrollment.query.filter_by(user_id=current_user.id, subject_id=subject.id).first()
        completed_ids = {
            p.lesson_id for p in BptStudentProgress.query.filter_by(
                user_id=current_user.id, subject_id=subject.id, is_completed=True
            ).all()
        }

    return render_template(
        'bpt/subject_detail.html',
        subject=subject,
        units=units,
        first_lesson=first_lesson,
        playlist_videos=playlist_videos,
        subject_videos_en=subject_videos_en,
        subject_videos_hi=subject_videos_hi,
        lang_filter=lang_filter,
        enrollment=enrollment,
        completed_ids=completed_ids,
    )


@bpt_bp.route('/learn/<slug>/<int:lesson_id>')
@login_required
def learn_lesson(slug, lesson_id):
    subject = BptSubject.query.filter_by(slug=slug).first_or_404()
    lesson = BptLesson.query.get_or_404(lesson_id)
    if lesson.unit.subject_id != subject.id:
        return redirect(url_for('bpt.subject_detail', slug=subject.slug))

    # Ensure enrolled and update access time
    enrollment = _recalculate_subject_enrollment(current_user.id, subject)

    # Ensure progress row exists (without falsely marking completed)
    prog = BptStudentProgress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()
    if not prog:
        prog = BptStudentProgress(user_id=current_user.id, lesson_id=lesson.id, subject_id=subject.id, is_completed=False)
        db.session.add(prog)

    if request.args.get('complete') == 'true':
        prog.is_completed = True
        prog.completed_at = datetime.now(timezone.utc)
        db.session.flush()
        enrollment = _recalculate_subject_enrollment(current_user.id, subject)
        flash(f'Marked "{lesson.title}" as completed!', 'success')

    db.session.commit()

    lang = request.args.get('lang', 'all')
    if lang not in ('all', 'en', 'hi'):
        lang = 'all'

    all_lesson_videos = lesson.videos.filter_by(is_available=True).order_by(BptVideoLecture.order_num).all()
    filtered_videos = [v for v in all_lesson_videos if lang == 'all' or v.language == lang]
    if not filtered_videos:
        filtered_videos = all_lesson_videos

    # Allow selecting specific video_id via query param
    req_vid_id = request.args.get('v')
    active_video = None
    if req_vid_id:
        active_video = next((v for v in filtered_videos if v.video_id == req_vid_id), None)
    if not active_video and filtered_videos:
        active_video = filtered_videos[0]

    # Chapter related videos
    chapter_videos = []
    seen_ch_vids = set()
    for sibling in lesson.unit.lessons:
        for sv in sibling.videos.filter_by(is_available=True):
            if sv.video_id not in seen_ch_vids:
                seen_ch_vids.add(sv.video_id)
                chapter_videos.append(sv)

    # Lesson Prev/Next navigation
    ordered_lessons = subject.all_ordered_lessons()
    idx = next((i for i, l in enumerate(ordered_lessons) if l.id == lesson.id), 0)
    prev_lesson = ordered_lessons[idx - 1] if idx > 0 else None
    next_lesson = ordered_lessons[idx + 1] if idx < len(ordered_lessons) - 1 else None

    # Video Prev/Next within active playlist
    vid_idx = next((i for i, v in enumerate(filtered_videos) if active_video and v.id == active_video.id), 0)
    prev_video = filtered_videos[vid_idx - 1] if vid_idx > 0 else None
    next_video = filtered_videos[vid_idx + 1] if vid_idx < len(filtered_videos) - 1 else None

    completed_ids = {
        p.lesson_id for p in BptStudentProgress.query.filter_by(
            user_id=current_user.id, subject_id=subject.id, is_completed=True
        ).all()
    }
    is_bookmarked = BptBookmark.query.filter_by(
        user_id=current_user.id, lesson_id=lesson.id
    ).first() is not None

    quizzes = lesson.quizzes.order_by(BptQuiz.order_num).all()
    latest_quiz_result = BptQuizResult.query.filter_by(
        user_id=current_user.id, lesson_id=lesson.id
    ).order_by(BptQuizResult.submitted_at.desc()).first()

    return render_template(
        'bpt/lesson_player.html',
        subject=subject,
        lesson=lesson,
        enrollment=enrollment,
        progress_row=prog,
        current_lang=lang,
        filtered_videos=filtered_videos,
        all_lesson_videos=all_lesson_videos,
        active_video=active_video,
        prev_video=prev_video,
        next_video=next_video,
        chapter_videos=chapter_videos[:8],
        ordered_lessons=ordered_lessons,
        prev_lesson=prev_lesson,
        next_lesson=next_lesson,
        completed_ids=completed_ids,
        is_bookmarked=is_bookmarked,
        quizzes=quizzes,
        latest_quiz_result=latest_quiz_result,
        study_time_label=_format_study_time(prog.study_seconds),
    )


@bpt_bp.route('/practicals')
def practicals_index():
    category = request.args.get('category', 'all')
    q = BptPracticalModule.query.order_by(BptPracticalModule.order_num)
    if category != 'all':
        q = q.filter_by(category=category)
    modules = q.all()
    categories = sorted(list({m.category for m in BptPracticalModule.query.all()}))
    return render_template('bpt/practicals.html', modules=modules, categories=categories, current_category=category)


@bpt_bp.route('/practicals/<slug>')
def practical_detail(slug):
    module = BptPracticalModule.query.filter_by(slug=slug).first_or_404()
    all_modules = BptPracticalModule.query.order_by(BptPracticalModule.order_num).all()
    lang = request.args.get('lang', 'all')
    videos = module.videos.filter_by(is_available=True).order_by(BptVideoLecture.order_num).all()
    if lang in ('en', 'hi'):
        lang_vids = [v for v in videos if v.language == lang]
        if lang_vids:
            videos = lang_vids
    active_video = videos[0] if videos else None

    is_bookmarked = False
    if current_user.is_authenticated:
        is_bookmarked = BptBookmark.query.filter_by(
            user_id=current_user.id, practical_id=module.id
        ).first() is not None

    return render_template(
        'bpt/practical_detail.html',
        module=module,
        all_modules=all_modules,
        videos=videos,
        active_video=active_video,
        current_lang=lang,
        is_bookmarked=is_bookmarked,
    )


@bpt_bp.route('/videos')
def video_library():
    q = request.args.get('q', '').strip()
    lang = request.args.get('lang', 'all')
    results = BptVideoService.search_videos(q or 'anatomy', lang=lang, limit=30) if q else [
        v.to_dict() for v in (
            BptVideoLecture.query.filter_by(is_available=True)
            .filter(BptVideoLecture.language == lang if lang in ('en', 'hi') else True)
            .filter(BptVideoLecture.subject_id.isnot(None))
            .limit(36).all()
        )
    ]
    return render_template('bpt/videos.html', videos=results, search_q=q, current_lang=lang)


# ==============================================================================
# REST API ENDPOINTS (/bpt/api/...)
# ==============================================================================

@bpt_bp.route('/api/curriculum', methods=['GET'])
def api_curriculum():
    years = BptAcademicYear.query.order_by(BptAcademicYear.year_number).all()
    payload = []
    for yr in years:
        sems_out = []
        for sem in yr.semesters.order_by(BptSemester.semester_number).all():
            subjs_out = [{
                'id': s.id,
                'code': s.code,
                'slug': s.slug,
                'title': s.title,
                'category': s.category,
                'credits': s.credits,
                'lessons_count': s.total_lessons(),
                'playlist_en_id': s.playlist_en_id,
                'playlist_hi_id': s.playlist_hi_id,
            } for s in sem.subjects.order_by(BptSubject.code).all()]
            sems_out.append({
                'semester_number': sem.semester_number,
                'title': sem.title,
                'focus_area': sem.focus_area,
                'university_note': sem.university_note,
                'subjects': subjs_out,
            })
        payload.append({
            'year_number': yr.year_number,
            'title': yr.title,
            'subtitle': yr.subtitle,
            'total_credits': yr.total_credits,
            'semesters': sems_out,
        })
    return jsonify({'success': True, 'curriculum': payload})


@bpt_bp.route('/api/subjects', methods=['GET'])
def api_subjects():
    sem = request.args.get('semester', type=int)
    cat = request.args.get('category', '').strip()
    q = request.args.get('q', '').strip()

    query = BptSubject.query.join(BptSemester)
    if sem:
        query = query.filter(BptSemester.semester_number == sem)
    if cat and cat != 'all':
        query = query.filter(BptSubject.category.ilike(f"%{cat}%"))
    if q:
        pat = f"%{q}%"
        query = query.filter((BptSubject.title.ilike(pat)) | (BptSubject.code.ilike(pat)) | (BptSubject.introduction.ilike(pat)))

    items = [{
        'id': s.id,
        'code': s.code,
        'slug': s.slug,
        'title': s.title,
        'category': s.category,
        'semester_number': s.semester.semester_number,
        'credits': s.credits,
        'lessons_count': s.total_lessons(),
    } for s in query.order_by(BptSemester.semester_number, BptSubject.code).all()]
    return jsonify({'success': True, 'count': len(items), 'subjects': items})


@bpt_bp.route('/api/enroll', methods=['POST'])
@login_required
def api_enroll():
    data = request.get_json(silent=True) or request.form or {}
    try:
        subject_id = int(data.get('subject_id'))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Valid subject_id is required'}), 400

    subject = BptSubject.query.get(subject_id)
    if not subject:
        return jsonify({'success': False, 'error': 'BPT subject not found'}), 404

    university_board = (data.get('university_board') or session.get('bpt_university') or 'UGC / NCAHP Standard Framework')[:100]
    enr = BptEnrollment.query.filter_by(user_id=current_user.id, subject_id=subject.id).first()
    if not enr:
        enr = BptEnrollment(
            user_id=current_user.id,
            subject_id=subject.id,
            university_board=university_board,
            progress_percent=0.0,
        )
        db.session.add(enr)
        db.session.commit()
    return jsonify({
        'success': True,
        'subject_id': subject.id,
        'subject_title': subject.title,
        'progress_percent': enr.progress_percent,
    })


@bpt_bp.route('/api/progress/lesson', methods=['POST'])
@login_required
def api_lesson_progress():
    data = request.get_json(silent=True) or {}
    lesson_id = data.get('lesson_id')
    if not lesson_id:
        return jsonify({'success': False, 'error': 'lesson_id is required'}), 400

    lesson = BptLesson.query.get(int(lesson_id))
    if not lesson:
        return jsonify({'success': False, 'error': 'Lesson not found'}), 404

    subject = lesson.unit.subject
    prog = BptStudentProgress.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()
    if not prog:
        prog = BptStudentProgress(user_id=current_user.id, lesson_id=lesson.id, subject_id=subject.id)
        db.session.add(prog)

    if 'is_completed' in data:
        prog.is_completed = bool(data['is_completed'])
        if prog.is_completed and not prog.completed_at:
            prog.completed_at = datetime.now(timezone.utc)

    add_secs = int(data.get('add_study_seconds') or 0)
    if 0 < add_secs <= 3600:
        prog.study_seconds = (prog.study_seconds or 0) + add_secs

    if data.get('last_video_id'):
        prog.last_video_id = str(data['last_video_id'])[:40]

    db.session.flush()
    enr = _recalculate_subject_enrollment(current_user.id, subject)
    db.session.commit()

    return jsonify({
        'success': True,
        'lesson_id': lesson.id,
        'is_completed': prog.is_completed,
        'study_seconds': prog.study_seconds,
        'study_time_label': _format_study_time(prog.study_seconds),
        'subject_progress_percent': enr.progress_percent,
    })


@bpt_bp.route('/api/progress/video-watch', methods=['POST'])
@login_required
def api_video_watch():
    data = request.get_json(silent=True) or {}
    video_id = str(data.get('video_id', '')).strip()
    if not video_id:
        return jsonify({'success': False, 'error': 'video_id is required'}), 400

    lesson_id = data.get('lesson_id')
    subject_id = data.get('subject_id')
    title = str(data.get('title', 'BPT Video Lecture'))[:290]
    channel = str(data.get('channel_name', 'Verified Medical Faculty'))[:170]
    language = str(data.get('language', 'en'))[:15]
    watch_seconds = max(0, min(3600, int(data.get('watch_seconds') or 10)))

    vid_row = BptVideoLecture.query.filter_by(video_id=video_id).first()
    hist = BptVideoHistory(
        user_id=current_user.id,
        video_lecture_id=vid_row.id if vid_row else None,
        video_id=video_id,
        video_title=vid_row.title if vid_row else title,
        channel_name=vid_row.channel_name if vid_row else channel,
        language=vid_row.language if vid_row else language,
        subject_id=int(subject_id) if subject_id else None,
        lesson_id=int(lesson_id) if lesson_id else None,
        watch_seconds=watch_seconds,
    )
    db.session.add(hist)

    if lesson_id and subject_id:
        prog = BptStudentProgress.query.filter_by(user_id=current_user.id, lesson_id=int(lesson_id)).first()
        if prog:
            prog.last_video_id = video_id[:40]
            prog.study_seconds = (prog.study_seconds or 0) + watch_seconds

    db.session.commit()
    return jsonify({'success': True, 'history_id': hist.id})


@bpt_bp.route('/api/quiz/submit', methods=['POST'])
@login_required
def api_quiz_submit():
    data = request.get_json(silent=True) or {}
    lesson_id = data.get('lesson_id')
    answers = data.get('answers') or {}
    if not lesson_id or not isinstance(answers, dict):
        return jsonify({'success': False, 'error': 'lesson_id and answers dictionary are required'}), 400

    lesson = BptLesson.query.get(int(lesson_id))
    if not lesson:
        return jsonify({'success': False, 'error': 'Lesson not found'}), 404

    quizzes = lesson.quizzes.order_by(BptQuiz.order_num).all()
    if not quizzes:
        return jsonify({'success': False, 'error': 'No quizzes found for this lesson'}), 404

    score = 0
    breakdown = []
    for q in quizzes:
        chosen = str(answers.get(str(q.id), '')).strip().upper()
        is_correct = (chosen == q.correct_option.strip().upper())
        if is_correct:
            score += 1
        breakdown.append({
            'quiz_id': q.id,
            'chosen': chosen,
            'correct': q.correct_option,
            'is_correct': is_correct,
            'explanation': q.explanation,
        })

    total = len(quizzes)
    pct = round((score / total) * 100.0, 1)

    res = BptQuizResult(
        user_id=current_user.id,
        lesson_id=lesson.id,
        subject_id=lesson.unit.subject_id,
        score=score,
        total_questions=total,
        percentage=pct,
        answers_json=json.dumps(answers),
    )
    db.session.add(res)
    db.session.commit()

    return jsonify({
        'success': True,
        'score': score,
        'total_questions': total,
        'percentage': pct,
        'breakdown': breakdown,
    })


@bpt_bp.route('/api/bookmark/toggle', methods=['POST'])
@login_required
def api_bookmark_toggle():
    data = request.get_json(silent=True) or request.form
    item_type = str(data.get('item_type', 'lesson'))[:30]
    title = str(data.get('title', 'BPT Resource'))[:250]
    link = str(data.get('link', '/bpt/'))[:340]
    lesson_id = data.get('lesson_id')
    practical_id = data.get('practical_id')
    subject_id = data.get('subject_id')

    existing = BptBookmark.query.filter_by(user_id=current_user.id, item_type=item_type, title=title).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'success': True, 'bookmarked': False})

    bm = BptBookmark(
        user_id=current_user.id,
        item_type=item_type,
        title=title,
        link=link,
        lesson_id=int(lesson_id) if lesson_id else None,
        practical_id=int(practical_id) if practical_id else None,
        subject_id=int(subject_id) if subject_id else None,
    )
    db.session.add(bm)
    db.session.commit()
    return jsonify({'success': True, 'bookmarked': True})


@bpt_bp.route('/api/videos/search', methods=['GET'])
def api_videos_search():
    q = request.args.get('q', '').strip()
    lang = request.args.get('lang', 'all')
    if lang not in ('all', 'en', 'hi'):
        lang = 'all'
    videos = BptVideoService.search_videos(q, lang=lang, limit=24)
    return jsonify({'success': True, 'count': len(videos), 'videos': videos})


@bpt_bp.route('/api/verify-video', methods=['GET'])
def api_verify_video():
    video_id = request.args.get('video_id', '').strip()
    if not video_id:
        return jsonify({'valid': False, 'error': 'video_id parameter required'}), 400
    status = BptVideoService.verify_and_update_db_video(video_id)
    return jsonify(status)


@bpt_bp.route('/api/ai-assist', methods=['POST'])
@login_required
def api_ai_assist():
    data = request.get_json(silent=True) or {}
    question = str(data.get('question', '')).strip()
    action = str(data.get('action', 'ask_question')).strip()
    language = str(data.get('language', 'en')).strip()
    lesson_id = data.get('lesson_id')

    lesson_title = str(data.get('lesson_title', '')).strip()
    subject_title = str(data.get('subject_title', '')).strip()
    lesson_context = ''
    definitions = []

    if lesson_id:
        lesson = BptLesson.query.get(int(lesson_id))
        if lesson:
            lesson_title = lesson.title
            subject_title = lesson.unit.subject.title
            lesson_context = f"{lesson.learning_objectives}\n{lesson.detailed_explanation}\n{lesson.clinical_examples or ''}"
            definitions = lesson.get_definitions()

    if not question and action == 'ask_question':
        return jsonify({'success': False, 'error': 'Please enter a question or select a quick AI action.'}), 400

    reply, source = AIService.generate_bpt_response(
        question=question,
        action=action,
        language=language,
        lesson_title=lesson_title,
        subject_title=subject_title,
        lesson_context=lesson_context,
        definitions=definitions,
    )
    return jsonify({'success': True, 'reply': reply, 'source': source})


@bpt_bp.route('/api/dashboard-stats', methods=['GET'])
@login_required
def api_dashboard_stats():
    enrollments = BptEnrollment.query.filter_by(user_id=current_user.id).all()
    completed_cnt = BptStudentProgress.query.filter_by(user_id=current_user.id, is_completed=True).count()
    total_sec = sum(p.study_seconds or 0 for p in BptStudentProgress.query.filter_by(user_id=current_user.id).all())
    quiz_results = BptQuizResult.query.filter_by(user_id=current_user.id).all()
    avg_score = round(sum(r.percentage for r in quiz_results) / len(quiz_results), 1) if quiz_results else 0.0
    return jsonify({
        'success': True,
        'enrolled_subjects': len(enrollments),
        'completed_lessons': completed_cnt,
        'study_seconds': total_sec,
        'study_time_formatted': _format_study_time(total_sec),
        'quizzes_taken': len(quiz_results),
        'average_quiz_score': avg_score,
        'bookmarks_count': BptBookmark.query.filter_by(user_id=current_user.id).count(),
        'watched_videos_count': BptVideoHistory.query.filter_by(user_id=current_user.id).count(),
    })
