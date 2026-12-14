import os
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_login import LoginManager, current_user
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix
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
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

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
    from routes.vision_routes import vision_bp
    from routes.bpt_routes import bpt_bp
    from routes.school_routes import school_bp
    from routes.live_routes import live_bp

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
    app.register_blueprint(vision_bp)
    app.register_blueprint(bpt_bp)
    app.register_blueprint(school_bp)
    app.register_blueprint(live_bp)

    # Ensure upload directories exist
    upload_folders = ['documents', 'study_materials', 'assignments', 'avatars', 'ai_images']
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

    # Health check endpoint for Render.com
    @app.route('/health', methods=['GET'])
    def health_check():
        try:
            db.session.execute(text('SELECT 1'))
            return jsonify({'status': 'ok', 'service': 'smart-education', 'database': 'connected'}), 200
        except Exception as exc:
            return jsonify({'status': 'error', 'service': 'smart-education', 'database': str(exc)}), 503

    # PWA Manifest, Root-Scoped Service Worker & Offline Fallback
    @app.route('/manifest.json')
    def pwa_manifest():
        resp = send_from_directory(app.static_folder, 'manifest.json', mimetype='application/manifest+json')
        resp.headers['Cache-Control'] = 'public, max-age=86400'
        return resp

    @app.route('/sw.js')
    def pwa_service_worker():
        resp = send_from_directory(app.static_folder, 'sw.js', mimetype='application/javascript')
        resp.headers['Service-Worker-Allowed'] = '/'
        resp.headers['Cache-Control'] = 'no-cache'
        return resp

    @app.route('/offline')
    def pwa_offline():
        return render_template('pages/offline.html')

    # Prevent browser back-button caching of authenticated/protected pages
    # while enabling fast browser caching for static assets
    @app.after_request
    def add_security_cache_headers(response):
        if request.path.startswith('/static/'):
            response.headers['Cache-Control'] = 'public, max-age=604800'
        elif request.path not in ('/sw.js', '/manifest.json'):
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
        origin = request.headers.get('Origin', '').rstrip('/')
        allowed_origins = {'https://localhost', 'capacitor://localhost', 'http://localhost'}
        if app.config.get('RENDER_EXTERNAL_URL'):
            allowed_origins.add(app.config['RENDER_EXTERNAL_URL'])
        allowed_origins.update(app.config.get('ALLOWED_ORIGINS', []))
        if origin and origin in allowed_origins:
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        return response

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
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1' if not Config.IS_PRODUCTION else '0') == '1'
    app.run(host='0.0.0.0', port=port, debug=debug)
