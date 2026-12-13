from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import current_user
from models import db, Course, StudyMaterial, Exam, Announcement, Feedback, User, Certificate, PlatformFeedback

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    _bpt = ['physiotherapy', 'bpt', 'medical', 'anatomy']
    q = Course.query.filter_by(is_published=True)
    for b in _bpt:
        q = q.filter(~Course.category.ilike(f'%{b}%'), ~Course.discipline.ilike(f'%{b}%'))
    featured_courses = q.limit(6).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(3).all()
    total_students = User.query.filter_by(role='student').count()
    total_courses = q.count()
    total_materials = StudyMaterial.query.count()
    
    return render_template(
        'index.html',
        featured_courses=featured_courses,
        announcements=announcements,
        total_students=total_students,
        total_courses=total_courses,
        total_materials=total_materials
    )


@main_bp.route('/about')
def about():
    return render_template('pages/about.html')


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        
        if name and email and message:
            fb = Feedback(name=name, email=email, subject=subject or 'General Inquiry', message=message)
            db.session.add(fb)
            db.session.commit()
            flash('Thank you! Your feedback/message has been received. Our academic team will get back to you shortly.', 'success')
            return redirect(url_for('main.contact'))
        else:
            flash('Please fill in all required fields.', 'warning')
            
    return render_template('pages/contact.html')


@main_bp.route('/faq')
def faq():
    return render_template('pages/faq.html')


@main_bp.route('/privacy')
def privacy():
    return render_template('pages/privacy.html')


@main_bp.route('/terms')
def terms():
    return render_template('pages/terms.html')


@main_bp.route('/search')
def search():
    query = request.args.get('q', '').strip()
    courses = []
    materials = []
    exams = []
    
    if query:
        search_pattern = f"%{query}%"
        _bpt = ['physiotherapy', 'bpt', 'medical', 'anatomy']
        cq = Course.query.filter(
            (Course.title.ilike(search_pattern)) | 
            (Course.description.ilike(search_pattern)) |
            (Course.category.ilike(search_pattern))
        )
        for b in _bpt:
            cq = cq.filter(~Course.category.ilike(f'%{b}%'), ~Course.discipline.ilike(f'%{b}%'))
        courses = cq.all()
        
        materials = StudyMaterial.query.filter(
            (StudyMaterial.title.ilike(search_pattern)) |
            (StudyMaterial.subject.ilike(search_pattern))
        ).all()
        
        exams = Exam.query.filter(
            (Exam.title.ilike(search_pattern)) |
            (Exam.subject.ilike(search_pattern))
        ).all()
        
    return render_template(
        'pages/search.html',
        query=query,
        courses=courses,
        materials=materials,
        exams=exams,
        total_results=len(courses) + len(materials) + len(exams)
    )


@main_bp.route('/verify-certificate', methods=['GET', 'POST'])
@main_bp.route('/verify-certificate/<code>')
def verify_certificate(code=None):
    cert_code = (code or request.args.get('code') or request.form.get('code') or '').strip().upper()
    cert = None
    searched = bool(cert_code)
    if cert_code:
        cert = Certificate.query.filter_by(certificate_code=cert_code).first()
    return render_template('pages/verify_certificate.html', cert_code=cert_code, cert=cert, searched=searched)


@main_bp.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        fb_type = request.form.get('feedback_type', 'suggestion').strip()
        target_title = request.form.get('target_title', '').strip()
        rating = request.form.get('rating', type=int)
        message = request.form.get('message', '').strip()
        if not message:
            flash('Please enter your feedback or issue description.', 'warning')
        else:
            entry = PlatformFeedback(
                user_id=current_user.id if current_user.is_authenticated else None,
                feedback_type=fb_type,
                target_title=target_title[:200] if target_title else None,
                rating=rating if (rating and 1 <= rating <= 5) else None,
                message=message,
                status='open'
            )
            db.session.add(entry)
            db.session.commit()
            flash('Thank you! Your feedback/report has been submitted to the Admin Console.', 'success')
            return redirect(url_for('main.feedback'))
    return render_template('pages/feedback.html')
