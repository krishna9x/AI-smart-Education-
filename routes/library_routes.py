import os
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_from_directory, Response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, StudyMaterial, Course
from services.pdf_service import generate_text_document_pdf

library_bp = Blueprint('library', __name__, url_prefix='/library')

@library_bp.route('/')
def index():
    subject = request.args.get('subject', 'all')
    category = request.args.get('category', 'all')
    search_q = request.args.get('q', '').strip()
    
    query = StudyMaterial.query
    
    if subject != 'all':
        query = query.filter_by(subject=subject)
    if category != 'all':
        query = query.filter_by(category=category)
    if search_q:
        pattern = f"%{search_q}%"
        query = query.filter((StudyMaterial.title.ilike(pattern)) | (StudyMaterial.subject.ilike(pattern)))
        
    materials = query.order_by(StudyMaterial.created_at.desc()).all()
    
    subjects = sorted(list(set([
        'Data Structures & Algorithms',
        'Operating Systems',
        'Database Management Systems',
        'Computer Networks',
        'Artificial Intelligence',
        'Web Development',
        'Digital Image Processing',
        'Computer Vision',
        'Video Processing'
    ] + [s[0] for s in db.session.query(StudyMaterial.subject).distinct().all() if s[0]])))
    
    categories = [
        ('all', 'All Materials'),
        ('notes', 'Lecture Notes (PDF)'),
        ('pyq', 'Previous Year Questions (PYQs)'),
        ('questions', 'Important Questions Bank'),
        ('cheat_sheet', 'Formula & Cheat Sheets')
    ]
    
    return render_template(
        'library/index.html',
        materials=materials,
        subjects=subjects,
        categories=categories,
        current_subject=subject,
        current_category=category,
        search_q=search_q
    )


@library_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    # Only faculty and admins can upload official study materials
    if current_user.role not in ['teacher', 'admin']:
        flash('Only faculty members and administrators can publish materials to the central library.', 'warning')
        return redirect(url_for('library.index'))
        
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subject = request.form.get('subject', '').strip()
        category = request.form.get('category', 'notes')
        description = request.form.get('description', '').strip()
        file = request.files.get('file')
        
        if not title or not subject or not file or file.filename == '':
            flash('Please fill in title, subject, and select a valid document file.', 'warning')
            return render_template('library/upload.html')
            
        filename = secure_filename(file.filename)
        # Ensure unique filename
        unique_filename = f"{int(datetime.now().timestamp())}_{filename}"
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'study_materials')
        os.makedirs(upload_dir, exist_ok=True)
        
        save_path = os.path.join(upload_dir, unique_filename)
        file.save(save_path)
        file_size_kb = max(1, os.path.getsize(save_path) // 1024)
        
        material = StudyMaterial(
            title=title,
            subject=subject,
            category=category,
            description=description,
            file_path=unique_filename,
            file_size_kb=file_size_kb,
            uploaded_by=current_user.id
        )
        db.session.add(material)
        db.session.commit()
        
        flash(f'Study material "{title}" uploaded successfully to Digital Library!', 'success')
        return redirect(url_for('library.index'))
        
    return render_template('library/upload.html')


def _build_material_sections(material):
    """Builds structured study book chapters for any StudyMaterial if no uploaded file exists."""
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'study_materials')
    file_path = os.path.join(upload_dir, material.file_path)
    if os.path.exists(file_path) and material.file_path.lower().endswith('.txt'):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                raw = f.read()
            if len(raw.strip()) > 60:
                return [("Study Notes & Content", raw)]
        except Exception:
            pass

    # Match related course if available for rich syllabus-grounded content
    related_course = Course.query.filter(
        (Course.title.ilike(f"%{material.subject}%")) |
        (Course.category.ilike(f"%{material.subject}%"))
    ).first()

    sections = [
        (
            "1. Overview & Learning Objectives",
            f"Title: {material.title}\nSubject: {material.subject}\nCategory: {material.category.upper()}\n\n"
            f"{material.description or 'Comprehensive study guide and academic reference handbook.'}\n\n"
            "This study book is designed for university-level mastery, combining theoretical foundations, "
            "mathematical formulations, practical engineering implementations, and exam-oriented revision."
        )
    ]

    if related_course:
        for ch in related_course.chapters:
            ch_body = []
            for les in ch.lessons:
                ch_body.append(f"Lesson: {les.title} ({les.duration_mins} mins)\n{les.content or ''}")
            if ch_body:
                sections.append((ch.title, "\n\n".join(ch_body)))
    else:
        sections.extend([
            (
                "2. Core Concepts & Theoretical Foundations",
                f"In {material.subject}, students must master the fundamental principles, algorithmic invariants, "
                "and system design trade-offs. Break down complex problems into modular sub-components, analyze "
                "time and space complexity, and verify boundary conditions."
            ),
            (
                "3. Practical Implementation & Examples",
                f"Apply {material.subject} concepts through hands-on coding exercises, lab simulations, and "
                "real-world case studies. Always benchmark performance and validate edge cases."
            ),
            (
                "4. Exam Revision Checklist & Key Takeaways",
                "1. Review all formal definitions and mathematical equations.\n"
                "2. Practice solving multi-step problems under timed conditions.\n"
                "3. Complete the 20-question Course Quiz and 35-question Final Examination to earn your verified certificate."
            ),
        ])
    return sections


@library_bp.route('/read/<int:id>')
def read(id):
    material = StudyMaterial.query.get_or_404(id)
    sections = _build_material_sections(material)
    return render_template('library/read.html', material=material, sections=sections)


@library_bp.route('/download/<int:id>')
def download(id):
    material = StudyMaterial.query.get_or_404(id)
    material.downloads_count += 1
    db.session.commit()
    
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'study_materials')
    file_path = os.path.join(upload_dir, material.file_path)
    
    # Serve existing physical PDF/file if it is genuinely present and non-empty
    if os.path.exists(file_path) and os.path.getsize(file_path) > 100:
        if material.file_path.lower().endswith('.pdf'):
            with open(file_path, 'rb') as f:
                header = f.read(5)
            if header == b'%PDF-':
                return send_from_directory(upload_dir, material.file_path, as_attachment=True)
        else:
            return send_from_directory(upload_dir, material.file_path, as_attachment=True)

    # Otherwise generate a genuine, valid PDF document on the fly!
    sections = _build_material_sections(material)
    pdf_bytes = generate_text_document_pdf(
        title=material.title,
        subtitle=f"{material.subject} | {material.category.upper()} | Smart Education Digital Library",
        sections=sections
    )
    safe_name = f"{secure_filename(material.title) or 'study_material'}.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{safe_name}"'}
    )
