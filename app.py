import os
from flask import Flask, render_template
from flask_login import LoginManager, current_user
from config import Config
from models import db, User, Notification

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this feature.'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from routes.main_routes import main_bp
    from routes.auth_routes import auth_bp
    from routes.student_routes import student_bp
    from routes.teacher_routes import teacher_bp
    from routes.admin_routes import admin_bp
    from routes.course_routes import course_bp
    from routes.library_routes import library_bp
    from routes.assignment_routes import assignment_bp
    from routes.exam_routes import exam_bp
    from routes.ai_routes import ai_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(library_bp)
    app.register_blueprint(assignment_bp)
    app.register_blueprint(exam_bp)
    app.register_blueprint(ai_bp)

    # Ensure upload directories exist
    upload_folders = ['documents', 'study_materials', 'assignments', 'avatars']
    for folder in upload_folders:
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], folder), exist_ok=True)

    # Global template context processor
    @app.context_processor
    def inject_global_vars():
        unread_notifications = 0
        if current_user.is_authenticated:
            unread_notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return {
            'app_name': 'Smart Education',
            'unread_notifications': unread_notifications,
            'current_year': 2026
        }

    # Custom error handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('pages/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template('pages/500.html'), 500

    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
