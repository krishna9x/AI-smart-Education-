from flask import Blueprint, render_template, request, flash, redirect, url_for
from models import db, Course, StudyMaterial, Exam, Announcement, Feedback, User

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    featured_courses = Course.query.filter_by(is_published=True).limit(6).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(3).all()
    total_students = User.query.filter_by(role='student').count()
    total_courses = Course.query.count()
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
        courses = Course.query.filter(
            (Course.title.ilike(search_pattern)) | 
            (Course.description.ilike(search_pattern)) |
            (Course.category.ilike(search_pattern))
        ).all()
        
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
