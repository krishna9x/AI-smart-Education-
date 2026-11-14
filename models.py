import json
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # 'student', 'teacher', 'admin'
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=True)
    verification_token = db.Column(db.String(100), nullable=True)
    profile_image = db.Column(db.String(255), default='default-avatar.png')
    phone = db.Column(db.String(20), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    department = db.Column(db.String(100), default='Computer Science & Engineering')
    enrollment_number = db.Column(db.String(50), nullable=True, unique=True)
    streak_days = db.Column(db.Integer, default=1)
    last_login = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    enrollments = db.relationship('Enrollment', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    submissions = db.relationship('Submission', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    exam_results = db.relationship('ExamResult', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    attendance_records = db.relationship('Attendance', foreign_keys='Attendance.student_id', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    certificates = db.relationship('Certificate', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    conversations = db.relationship('Conversation', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    bookmarks = db.relationship('Bookmark', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    taught_courses = db.relationship('Course', backref='instructor', lazy='dynamic')
    uploaded_materials = db.relationship('StudyMaterial', backref='uploader', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
        
    @property
    def is_student(self):
        return self.role == 'student'
        
    @property
    def is_teacher(self):
        return self.role == 'teacher'
        
    @property
    def is_admin(self):
        return self.role == 'admin'

    def get_attendance_percentage(self):
        total = self.attendance_records.count()
        if total == 0:
            return 100.0  # Default full attendance until marked
        present = self.attendance_records.filter(Attendance.status.in_(['Present', 'Late'])).count()
        return round((present / total) * 100, 1)

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class Course(db.Model):
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), default='Computer Science')
    level = db.Column(db.String(30), default='Beginner')  # Beginner, Intermediate, Advanced
    duration_hours = db.Column(db.Integer, default=20)
    thumbnail = db.Column(db.String(255), default='photo.jpg')
    instructor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    is_published = db.Column(db.Boolean, default=True)
    playlist_id = db.Column(db.String(100), nullable=True)
    discipline = db.Column(db.String(100), default='Computer Science')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    chapters = db.relationship('Chapter', backref='course', lazy='dynamic', cascade='all, delete-orphan', order_by='Chapter.order_num')
    enrollments = db.relationship('Enrollment', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    assignments = db.relationship('Assignment', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    exams = db.relationship('Exam', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    
    def total_lessons(self):
        return sum(chapter.lessons.count() for chapter in self.chapters)
        
    def __repr__(self):
        return f'<Course {self.title}>'


class Chapter(db.Model):
    __tablename__ = 'chapters'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    order_num = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    lessons = db.relationship('Lesson', backref='chapter', lazy='dynamic', cascade='all, delete-orphan', order_by='Lesson.order_num')


class Lesson(db.Model):
    __tablename__ = 'lessons'
    
    id = db.Column(db.Integer, primary_key=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey('chapters.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    video_url = db.Column(db.String(500), nullable=True)  # Teacher or direct video link
    content = db.Column(db.Text, nullable=True)           # Markdown or HTML lecture notes
    duration_mins = db.Column(db.Integer, default=15)
    order_num = db.Column(db.Integer, default=1)
    is_preview = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    progress = db.relationship('LessonProgress', backref='lesson', lazy='dynamic', cascade='all, delete-orphan')
    videos = db.relationship('LessonVideo', backref='lesson', lazy='dynamic', cascade='all, delete-orphan', order_by='LessonVideo.order_num')
    quizzes = db.relationship('LessonQuiz', backref='lesson', lazy='dynamic', cascade='all, delete-orphan', order_by='LessonQuiz.order_num')

    def get_primary_video(self, lang=None):
        if lang:
            v_lang = self.videos.filter_by(language=lang, is_primary=True).first()
            if v_lang:
                return v_lang
            v_any_lang = self.videos.filter_by(language=lang).first()
            if v_any_lang:
                return v_any_lang
        # 1. Primary marked video in DB
        v = self.videos.filter_by(is_primary=True).first()
        if v:
            return v
        # 2. First video recommendation in DB
        first_v = self.videos.first()
        if first_v:
            return first_v
        # 3. Fallback to lesson.video_url if present
        if self.video_url:
            vid_id = self.extract_youtube_id(self.video_url)
            return {
                'id': 0,
                'video_id': vid_id or '',
                'title': self.title,
                'channel_title': 'Faculty Provided Lecture',
                'thumbnail_url': f"https://img.youtube.com/vi/{vid_id}/mqdefault.jpg" if vid_id else None,
                'embed_url': self.video_url if 'embed' in self.video_url else f"https://www.youtube.com/embed/{vid_id}" if vid_id else self.video_url,
                'source': 'teacher',
                'language': 'en',
                'is_primary': True
            }
        return None

    def get_alternate_videos(self, lang=None):
        primary = self.get_primary_video(lang=lang)
        primary_id = primary.id if hasattr(primary, 'id') else 0
        q = self.videos.filter(LessonVideo.id != primary_id)
        if lang:
            lang_vids = q.filter(LessonVideo.language.in_([lang, 'bilingual'])).all()
            if lang_vids:
                return lang_vids
        return q.all()

    def get_available_languages(self):
        langs = set()
        for v in self.videos:
            if v.language:
                langs.add(v.language)
        return sorted(list(langs)) if langs else ['en']

    @staticmethod
    def extract_youtube_id(url):
        if not url:
            return None
        import re
        match = re.search(r'(?:v=|\/embed\/|youtu\.be\/|\/v\/|watch\?v=|\&v=)([a-zA-Z0-9_-]{11})', url)
        return match.group(1) if match else None


class LessonVideo(db.Model):
    __tablename__ = 'lesson_videos'
    
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lessons.id', ondelete='CASCADE'), nullable=False)
    video_id = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    channel_title = db.Column(db.String(200), nullable=True)
    thumbnail_url = db.Column(db.String(500), nullable=True)
    embed_url = db.Column(db.String(500), nullable=False)
    playlist_id = db.Column(db.String(100), nullable=True)
    language = db.Column(db.String(20), default='en')  # 'en', 'hi', 'bilingual'
    is_ai_generated = db.Column(db.Boolean, default=False)
    ai_generation_status = db.Column(db.String(50), nullable=True)  # 'synthesized', 'fallback_youtube'
    ai_script = db.Column(db.Text, nullable=True)
    source = db.Column(db.String(50), default='youtube')  # 'teacher', 'ai_synthesized', 'youtube', 'playlist'
    is_primary = db.Column(db.Boolean, default=False)
    order_num = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<LessonVideo {self.title} [{self.language}]>'


class LessonQuiz(db.Model):
    __tablename__ = 'lesson_quizzes'
    
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lessons.id', ondelete='CASCADE'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(300), nullable=False)
    option_b = db.Column(db.String(300), nullable=False)
    option_c = db.Column(db.String(300), nullable=False)
    option_d = db.Column(db.String(300), nullable=False)
    correct_option = db.Column(db.String(10), nullable=False)  # 'A', 'B', 'C', or 'D'
    explanation = db.Column(db.Text, nullable=True)
    order_num = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<LessonQuiz {self.question[:30]}>'


class Enrollment(db.Model):
    __tablename__ = 'enrollments'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    progress_percent = db.Column(db.Float, default=0.0)
    is_completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime, nullable=True)
    enrolled_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    __table_args__ = (db.UniqueConstraint('user_id', 'course_id', name='_user_course_uc'),)


class LessonProgress(db.Model):
    __tablename__ = 'lesson_progress'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lessons.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    is_completed = db.Column(db.Boolean, default=True)
    completed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    __table_args__ = (db.UniqueConstraint('user_id', 'lesson_id', name='_user_lesson_uc'),)


class Certificate(db.Model):
    __tablename__ = 'certificates'
    
    id = db.Column(db.Integer, primary_key=True)
    certificate_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    issue_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    grade = db.Column(db.String(10), default='A+')
    
    course = db.relationship('Course', backref='certificates')


class StudyMaterial(db.Model):
    __tablename__ = 'study_materials'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(50), default='notes')  # notes, pyq, questions, cheat_sheet
    description = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(300), nullable=False)
    file_size_kb = db.Column(db.Integer, default=500)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    downloads_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Assignment(db.Model):
    __tablename__ = 'assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(250), nullable=False)
    description = db.Column(db.Text, nullable=False)
    max_marks = db.Column(db.Integer, default=100)
    due_date = db.Column(db.DateTime, nullable=False)
    attachment_path = db.Column(db.String(300), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    submissions = db.relationship('Submission', backref='assignment', lazy='dynamic', cascade='all, delete-orphan')


class Submission(db.Model):
    __tablename__ = 'submissions'
    
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignments.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    submission_text = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(300), nullable=True)
    marks_obtained = db.Column(db.Integer, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='submitted')  # submitted, graded
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    graded_at = db.Column(db.DateTime, nullable=True)
    
    __table_args__ = (db.UniqueConstraint('assignment_id', 'student_id', name='_assignment_student_uc'),)


class Exam(db.Model):
    __tablename__ = 'exams'
    
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    total_marks = db.Column(db.Integer, default=50)
    passing_marks = db.Column(db.Integer, default=20)
    duration_minutes = db.Column(db.Integer, default=30)
    instructions = db.Column(db.Text, nullable=True)
    is_published = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    questions = db.relationship('Question', backref='exam', lazy='dynamic', cascade='all, delete-orphan')
    results = db.relationship('ExamResult', backref='exam', lazy='dynamic', cascade='all, delete-orphan')


class Question(db.Model):
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(300), nullable=False)
    option_b = db.Column(db.String(300), nullable=False)
    option_c = db.Column(db.String(300), nullable=False)
    option_d = db.Column(db.String(300), nullable=False)
    correct_option = db.Column(db.String(5), nullable=False)  # 'A', 'B', 'C', 'D'
    explanation = db.Column(db.Text, nullable=True)
    marks = db.Column(db.Integer, default=2)


class ExamResult(db.Model):
    __tablename__ = 'exam_results'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total_marks = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    is_passed = db.Column(db.Boolean, default=False)
    answers_json = db.Column(db.Text, nullable=True)  # JSON dictionary of {q_id: selected_option}
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def get_answers(self):
        try:
            return json.loads(self.answers_json) if self.answers_json else {}
        except Exception:
            return {}


class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=True)
    subject_name = db.Column(db.String(120), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='Present')  # Present, Absent, Late
    marked_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    marker = db.relationship('User', foreign_keys=[marked_by])


class Conversation(db.Model):
    __tablename__ = 'conversations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), default='New Study Chat')
    model = db.Column(db.String(50), default='gpt-4o-mini')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    messages = db.relationship('Message', backref='conversation', lazy='dynamic', cascade='all, delete-orphan', order_by='Message.timestamp')


class Message(db.Model):
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = db.Column(db.Text, nullable=False)
    citations_json = db.Column(db.Text, nullable=True)  # Citations/references for RAG
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def get_citations(self):
        try:
            return json.loads(self.citations_json) if self.citations_json else []
        except Exception:
            return []


class UploadedDocument(db.Model):
    __tablename__ = 'uploaded_documents'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(350), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    page_count = db.Column(db.Integer, default=1)
    extracted_text_preview = db.Column(db.Text, nullable=True)
    chunks_json = db.Column(db.Text, nullable=True)  # Store JSON array of chunks: [{page: int, text: str}]
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    link = db.Column(db.String(255), default='#')
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Announcement(db.Model):
    __tablename__ = 'announcements'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    target_role = db.Column(db.String(20), default='all')  # all, student, teacher
    posted_by = db.Column(db.String(100), default='Admin')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Feedback(db.Model):
    __tablename__ = 'feedbacks'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Bookmark(db.Model):
    __tablename__ = 'bookmarks'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    item_type = db.Column(db.String(50), default='course')  # 'course', 'lesson', 'material'
    item_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(250), nullable=False)
    link = db.Column(db.String(350), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Subject(db.Model):
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    department = db.Column(db.String(100), default='Computer Science & Engineering')
    semester = db.Column(db.Integer, default=5)
    credits = db.Column(db.Integer, default=4)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
