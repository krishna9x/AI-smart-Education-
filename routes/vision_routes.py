import os
import json
import base64
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import current_user, login_required
from models import db, Course, StudyMaterial, VisionLabSession, AcademicResource, DigitalBookReadingProgress, Bookmark, CodingChallenge, CodingSubmission
from services.book_notes_service import find_matching_resource, build_15_section_chapter_notes, build_coding_book_chapters

vision_bp = Blueprint('vision', __name__)

@vision_bp.route('/vision-lab')
def index():
    # Fetch related image & video processing courses
    vision_courses = Course.query.filter(
        (Course.category.ilike('%image%')) | 
        (Course.category.ilike('%vision%')) |
        (Course.title.ilike('%image%')) |
        (Course.title.ilike('%opencv%')) |
        (Course.title.ilike('%video%'))
    ).filter_by(is_published=True).limit(4).all()

    vision_materials = StudyMaterial.query.filter(
        (StudyMaterial.subject.ilike('%image%')) |
        (StudyMaterial.subject.ilike('%vision%')) |
        (StudyMaterial.subject.ilike('%video%'))
    ).limit(4).all()

    # 1. THEORY LIBRARY (library_section='theory')
    res_q = request.args.get('rq', '').strip()
    res_cat = request.args.get('rcat', 'all')
    res_type = request.args.get('rtype', 'all')
    rpage = request.args.get('rpage', 1, type=int)
    per_page = 9

    rq_query = AcademicResource.query.filter((AcademicResource.library_section == 'theory') | (AcademicResource.library_section.is_(None)))
    if res_cat != 'all':
        rq_query = rq_query.filter_by(category=res_cat)
    if res_type != 'all':
        rq_query = rq_query.filter_by(resource_type=res_type)
    if res_q:
        pat = f"%{res_q}%"
        rq_query = rq_query.filter(
            (AcademicResource.title.ilike(pat)) |
            (AcademicResource.subject.ilike(pat)) |
            (AcademicResource.authors.ilike(pat)) |
            (AcademicResource.publisher.ilike(pat)) |
            (AcademicResource.description.ilike(pat))
        )

    total_resources = rq_query.count()
    total_rpages = max(1, (total_resources + per_page - 1) // per_page)
    academic_resources = rq_query.order_by(AcademicResource.category.asc(), AcademicResource.title.asc()).offset((rpage - 1) * per_page).limit(per_page).all()

    all_categories = sorted(list(set(
        c[0] for c in db.session.query(AcademicResource.category).filter((AcademicResource.library_section == 'theory') | (AcademicResource.library_section.is_(None))).distinct().all() if c[0]
    )))

    # 2. SEPARATE TECHNICAL CODING LIBRARY (library_section='coding')
    code_q = request.args.get('cq', '').strip()
    code_cat = request.args.get('ccat', 'all')
    cpage = request.args.get('cpage', 1, type=int)
    cq_query = AcademicResource.query.filter_by(library_section='coding')
    if code_cat != 'all':
        cq_query = cq_query.filter_by(category=code_cat)
    if code_q:
        cpat = f"%{code_q}%"
        cq_query = cq_query.filter(
            (AcademicResource.title.ilike(cpat)) |
            (AcademicResource.subject.ilike(cpat)) |
            (AcademicResource.category.ilike(cpat)) |
            (AcademicResource.description.ilike(cpat))
        )
    total_coding_books = cq_query.count()
    total_cpages = max(1, (total_coding_books + per_page - 1) // per_page)
    coding_resources = cq_query.order_by(AcademicResource.category.asc()).offset((cpage - 1) * per_page).limit(per_page).all()
    coding_categories = sorted(list(set(
        c[0] for c in db.session.query(AcademicResource.category).filter_by(library_section='coding').distinct().all() if c[0]
    )))

    # Also expose all platform courses for Vision Lab Course-Mapped Digital Book Reader
    course_q = Course.query.filter_by(is_published=True)
    if res_q:
        pat = f"%{res_q}%"
        course_q = course_q.filter((Course.title.ilike(pat)) | (Course.category.ilike(pat)) | (Course.discipline.ilike(pat)))
    mapped_courses = course_q.order_by(Course.title.asc()).limit(18).all()
    total_courses_count = Course.query.filter_by(is_published=True).count()

    return render_template(
        'vision/lab.html',
        vision_courses=vision_courses,
        vision_materials=vision_materials,
        academic_resources=academic_resources,
        resource_categories=all_categories,
        coding_resources=coding_resources,
        coding_categories=coding_categories,
        total_coding_books=total_coding_books,
        code_q=code_q,
        code_cat=code_cat,
        cpage=cpage,
        total_cpages=total_cpages,
        mapped_courses=mapped_courses,
        total_courses_count=total_courses_count,
        res_q=res_q,
        res_cat=res_cat,
        res_type=res_type,
        rpage=rpage,
        total_rpages=total_rpages,
        total_resources=total_resources
    )


@vision_bp.route('/vision-lab/book/<int:resource_id>')
def read_resource_book(resource_id):
    resource = AcademicResource.query.get_or_404(resource_id)
    lang = request.args.get('lang', 'en')
    ch_idx = request.args.get('ch', 1, type=int)

    # Find matching course for full syllabus & chapters
    related_course = Course.query.filter(
        (Course.title.ilike(f"%{resource.subject}%")) |
        (Course.category.ilike(f"%{resource.category}%"))
    ).first()

    chapters = list(related_course.chapters) if related_course else []
    active_ch = chapters[ch_idx - 1] if (chapters and 1 <= ch_idx <= len(chapters)) else (chapters[0] if chapters else None)
    lesson_titles = [l.title for l in active_ch.lessons] if active_ch else [resource.subject]
    raw_content = "\n\n".join((l.content or '') for l in active_ch.lessons) if active_ch else resource.description
    quiz_items = [
        {"question": q.question, "a": q.option_a, "b": q.option_b, "c": q.option_c, "d": q.option_d, "correct": q.correct_option}
        for l in (active_ch.lessons if active_ch else []) for q in l.quizzes
    ]
    if resource.library_section == 'coding':
        sections = build_coding_book_chapters(resource, lang=lang)
    else:
        sections = build_15_section_chapter_notes(
            resource.title,
            active_ch.title if active_ch else resource.subject,
            lesson_titles,
            raw_content,
            quiz_items,
            lang=lang
        )

    progress_rec = None
    is_bookmarked = False
    if current_user.is_authenticated:
        progress_rec = DigitalBookReadingProgress.query.filter_by(user_id=current_user.id, resource_id=resource.id).first()
        is_bookmarked = Bookmark.query.filter_by(user_id=current_user.id, item_type='book', item_id=resource.id).first() is not None

    return render_template(
        'vision/book_reader.html',
        resource=resource,
        course=related_course,
        chapters=chapters,
        active_ch=active_ch,
        ch_idx=ch_idx,
        sections=sections,
        lang=lang,
        progress_rec=progress_rec,
        is_bookmarked=is_bookmarked
    )


@vision_bp.route('/vision-lab/course-book/<slug>')
def read_course_book(slug):
    course = Course.query.filter_by(slug=slug).first_or_404()
    lang = request.args.get('lang', 'en')
    ch_idx = request.args.get('ch', 1, type=int)
    resource = find_matching_resource(course)

    chapters = list(course.chapters)
    active_ch = chapters[ch_idx - 1] if (chapters and 1 <= ch_idx <= len(chapters)) else (chapters[0] if chapters else None)
    lesson_titles = [l.title for l in active_ch.lessons] if active_ch else [course.title]
    raw_content = "\n\n".join((l.content or '') for l in active_ch.lessons) if active_ch else course.description
    quiz_items = [
        {"question": q.question, "a": q.option_a, "b": q.option_b, "c": q.option_c, "d": q.option_d, "correct": q.correct_option}
        for l in (active_ch.lessons if active_ch else []) for q in l.quizzes
    ]
    sections = build_15_section_chapter_notes(
        course.title,
        active_ch.title if active_ch else course.title,
        lesson_titles,
        raw_content,
        quiz_items,
        lang=lang
    )

    progress_rec = None
    is_bookmarked = False
    if current_user.is_authenticated:
        progress_rec = DigitalBookReadingProgress.query.filter_by(user_id=current_user.id, course_id=course.id).first()
        is_bookmarked = Bookmark.query.filter_by(user_id=current_user.id, item_type='course_book', item_id=course.id).first() is not None

    return render_template(
        'vision/book_reader.html',
        resource=resource,
        course=course,
        chapters=chapters,
        active_ch=active_ch,
        ch_idx=ch_idx,
        sections=sections,
        lang=lang,
        progress_rec=progress_rec,
        is_bookmarked=is_bookmarked
    )


@vision_bp.route('/vision-lab/api/reading-progress', methods=['POST'])
@login_required
def save_reading_progress():
    data = request.get_json() or {}
    resource_id = data.get('resource_id')
    course_id = data.get('course_id')
    last_chapter = int(data.get('last_chapter', 1) or 1)
    total_chapters = max(1, int(data.get('total_chapters', 1) or 1))
    personal_notes = data.get('personal_notes')

    pct = round(min(100.0, (last_chapter / total_chapters) * 100.0), 1)
    rec = None
    if course_id:
        rec = DigitalBookReadingProgress.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    elif resource_id:
        rec = DigitalBookReadingProgress.query.filter_by(user_id=current_user.id, resource_id=resource_id).first()

    if not rec:
        rec = DigitalBookReadingProgress(
            user_id=current_user.id,
            resource_id=resource_id,
            course_id=course_id,
            last_chapter=last_chapter,
            progress_pct=pct,
            personal_notes=personal_notes
        )
        db.session.add(rec)
    else:
        rec.last_chapter = last_chapter
        rec.progress_pct = max(rec.progress_pct or 0.0, pct)
        if personal_notes is not None:
            rec.personal_notes = personal_notes
    db.session.commit()
    return jsonify({'success': True, 'progress_pct': rec.progress_pct})


@vision_bp.route('/vision-lab/api/bookmark', methods=['POST'])
@login_required
def toggle_book_bookmark():
    data = request.get_json() or {}
    item_type = data.get('item_type', 'book')
    item_id = int(data.get('item_id', 0))
    title = (data.get('title') or 'Saved Book')[:240]
    link = (data.get('link') or '/vision-lab')[:340]
    existing = Bookmark.query.filter_by(user_id=current_user.id, item_type=item_type, item_id=item_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'success': True, 'bookmarked': False})
    bm = Bookmark(user_id=current_user.id, item_type=item_type, item_id=item_id, title=title, link=link)
    db.session.add(bm)
    db.session.commit()
    return jsonify({'success': True, 'bookmarked': True})


@vision_bp.route('/vision-lab/coding-practice')
def coding_practice():
    challenges = CodingChallenge.query.order_by(CodingChallenge.id.asc()).all()
    active_id = request.args.get('id', type=int)
    active_challenge = next((c for c in challenges if c.id == active_id), challenges[0] if challenges else None)
    submissions = []
    if current_user.is_authenticated and active_challenge:
        submissions = CodingSubmission.query.filter_by(user_id=current_user.id, challenge_id=active_challenge.id).order_by(CodingSubmission.submitted_at.desc()).limit(5).all()
    return render_template('vision/coding_practice.html', challenges=challenges, active_challenge=active_challenge, submissions=submissions)


@vision_bp.route('/vision-lab/api/run-code', methods=['POST'])
def run_sandboxed_code():
    """
    Executes student code via external Piston Sandboxed Execution API
    (https://emkc.org/api/v2/piston/execute). Never executes untrusted code on the Flask host.
    """
    import urllib.request
    import urllib.error
    data = request.get_json() or {}
    language = (data.get('language') or 'python').lower().strip()
    code = data.get('code') or ''
    challenge_id = data.get('challenge_id')

    piston_langs = {
        'python': ('python', '3.10.0'),
        'javascript': ('javascript', '18.15.0'),
        'java': ('java', '15.0.2'),
        'cpp': ('c++', '10.2.0'),
        'c': ('c', '10.2.0'),
    }
    if language not in piston_langs:
        return jsonify({'error': f'Unsupported sandbox language: {language}'}), 400
    if not code.strip():
        return jsonify({'error': 'Code cannot be empty.'}), 400

    p_lang, p_ver = piston_langs[language]
    payload = {
        'language': p_lang,
        'version': p_ver,
        'files': [{'content': code}]
    }
    try:
        req = urllib.request.Request(
            'https://emkc.org/api/v2/piston/execute',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'User-Agent': 'SmartEducation-Sandbox/1.0'}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            res_data = json.loads(resp.read().decode('utf-8'))

        run_info = res_data.get('run', {})
        compile_info = res_data.get('compile', {})
        stdout = (run_info.get('stdout') or '').strip()
        stderr = (compile_info.get('stderr') or '') + (run_info.get('stderr') or '')
        passed = False

        if challenge_id:
            ch = CodingChallenge.query.get(challenge_id)
            if ch:
                passed = (stdout == ch.expected_output.strip() and not stderr.strip())
                if current_user.is_authenticated:
                    sub = CodingSubmission(
                        user_id=current_user.id,
                        challenge_id=ch.id,
                        language=language,
                        code=code,
                        actual_output=stdout or stderr,
                        passed=passed
                    )
                    db.session.add(sub)
                    db.session.commit()

        return jsonify({
            'success': True,
            'stdout': stdout,
            'stderr': stderr.strip(),
            'passed': passed
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Remote coding sandbox unavailable ({e}). Code was not executed on the main server for security.'
        }), 503


@vision_bp.route('/vision-lab/api/analyze', methods=['POST'])
def analyze():
    """
    Receives image/video processing parameters, logs experiment to VisionLabSession DB,
    and returns computational metrics & production Python OpenCV source code.
    """
    data = request.get_json() or {}
    filter_type = data.get('filter', 'grayscale')
    mode = data.get('mode', 'image')
    width = int(data.get('width', 512) or 512)
    height = int(data.get('height', 512) or 512)
    brightness = data.get('brightness', 0)
    contrast = data.get('contrast', 1.0)
    
    # Generate tailored Python OpenCV snippet
    snippets = {
        'grayscale': """import cv2

# Load image and convert to single-channel Grayscale
img = cv2.imread('input.jpg')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
cv2.imwrite('output_gray.jpg', gray)""",

        'sobel': """import cv2
import numpy as np

# Compute Sobel Gradients along X and Y axes
img = cv2.imread('input.jpg', cv2.IMREAD_GRAYSCALE)
grad_x = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3)
grad_y = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3)
grad_mag = np.sqrt(grad_x**2 + grad_y**2)
grad_mag = np.uint8(np.clip(grad_mag, 0, 255))
cv2.imwrite('output_sobel.jpg', grad_mag)""",

        'canny': """import cv2

# Canny Edge Detection with Hysteresis Thresholding
img = cv2.imread('input.jpg', cv2.IMREAD_GRAYSCALE)
blurred = cv2.GaussianBlur(img, (5, 5), 1.4)
edges = cv2.Canny(blurred, threshold1=50, threshold2=150)
cv2.imwrite('output_canny.jpg', edges)""",

        'gaussian_blur': """import cv2

# Gaussian Blur 2D Convolution Kernel
img = cv2.imread('input.jpg')
ksize = (9, 9) # Kernel dimensions (odd numbers)
blurred = cv2.GaussianBlur(img, ksize, sigmaX=2.0)
cv2.imwrite('output_gaussian.jpg', blurred)""",

        'hist_eq': """import cv2

# Contrast Limited Adaptive Histogram Equalization (CLAHE)
img = cv2.imread('input.jpg', cv2.IMREAD_GRAYSCALE)
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
equalized = clahe.apply(img)
cv2.imwrite('output_clahe.jpg', equalized)""",

        'threshold': """import cv2

# Otsu's Adaptive Thresholding for Binarization
img = cv2.imread('input.jpg', cv2.IMREAD_GRAYSCALE)
_, binary = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
cv2.imwrite('output_binary.jpg', binary)""",

        'morphology': """import cv2
import numpy as np

# Morphological Gradient: Dilation - Erosion
img = cv2.imread('input.jpg', cv2.IMREAD_GRAYSCALE)
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
gradient = cv2.morphologyEx(img, cv2.MORPH_GRADIENT, kernel)
cv2.imwrite('output_morph_gradient.jpg', gradient)""",

        'video_motion': """import cv2

# Real-time Video Stream Motion Detection & Frame Differencing
cap = cv2.VideoCapture(0) # 0 for default webcam
ret, prev_frame = cap.read()
prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
prev_gray = cv2.GaussianBlur(prev_gray, (21, 21), 0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (21, 21), 0)
    
    # Absolute frame difference
    diff = cv2.absdiff(prev_gray, gray)
    thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)[1]
    thresh = cv2.dilate(thresh, None, iterations=2)
    
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        if cv2.contourArea(c) > 500:
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
    cv2.imshow('Motion Tracking', frame)
    prev_gray = gray.copy()
    if cv2.waitKey(1) & 0xFF == ord('q'): break
cap.release()
cv2.destroyAllWindows()"""
    }

    code = snippets.get(filter_type, snippets['grayscale'])
    complexity = 'O(M * N * K^2)' if any(k in filter_type for k in ['blur', 'sobel', 'canny', 'prewitt', 'laplacian', 'sharpen', 'emboss', 'dilation', 'erosion', 'morph']) else 'O(M * N)'

    # Persist experiment session in database
    session_id = None
    try:
        lab_session = VisionLabSession(
            user_id=current_user.id if current_user.is_authenticated else None,
            mode=mode,
            filter_type=filter_type,
            dimensions=f"{width}x{height}",
            metrics_json=json.dumps({
                'pixel_count': width * height,
                'brightness': brightness,
                'contrast': contrast,
                'complexity': complexity
            })
        )
        db.session.add(lab_session)
        db.session.commit()
        session_id = lab_session.id
    except Exception:
        db.session.rollback()

    return jsonify({
        'status': 'success',
        'session_id': session_id,
        'filter': filter_type,
        'dimensions': f"{width}x{height}",
        'pixel_count': width * height,
        'python_code': code,
        'theoretical_complexity': complexity
    })
