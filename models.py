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
    google_id = db.Column(db.String(128), nullable=True, unique=True)
    auth_provider = db.Column(db.String(20), default='local')  # 'local', 'google'
    selected_class = db.Column(db.String(20), nullable=True)   # '11', '12'
    selected_board = db.Column(db.String(60), default='CBSE')
    selected_stream = db.Column(db.String(40), nullable=True)  # 'Science', 'Commerce', 'Arts'
    selected_medium = db.Column(db.String(20), default='English')
    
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
    recipient_name = db.Column(db.String(150), nullable=True)
    founder_name = db.Column(db.String(100), default='KRISHNA TIWARI')
    exam_attempt_id = db.Column(db.Integer, nullable=True)
    download_count = db.Column(db.Integer, default=0)
    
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
    image_path = db.Column(db.String(350), nullable=True)  # Uploaded image path for Vision Q&A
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


# ==============================================================================
# BPT (BACHELOR OF PHYSIOTHERAPY) DEGREE LEARNING SYSTEM MODELS
# ==============================================================================

class BptAcademicYear(db.Model):
    __tablename__ = 'bpt_academic_years'

    id = db.Column(db.Integer, primary_key=True)
    year_number = db.Column(db.Integer, unique=True, nullable=False)  # 1, 2, 3, 4, 5 (Internship)
    title = db.Column(db.String(120), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    total_credits = db.Column(db.Integer, default=40)

    semesters = db.relationship(
        'BptSemester', backref='academic_year', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptSemester.semester_number'
    )

    def __repr__(self):
        return f'<BptAcademicYear Y{self.year_number}: {self.title}>'


class BptSemester(db.Model):
    __tablename__ = 'bpt_semesters'

    id = db.Column(db.Integer, primary_key=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey('bpt_academic_years.id', ondelete='CASCADE'), nullable=False)
    semester_number = db.Column(db.Integer, unique=True, nullable=False)  # 1..8, 9=Internship
    title = db.Column(db.String(120), nullable=False)
    focus_area = db.Column(db.String(250), nullable=True)
    university_note = db.Column(db.Text, nullable=True)

    subjects = db.relationship(
        'BptSubject', backref='semester', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptSubject.code'
    )

    def __repr__(self):
        return f'<BptSemester {self.semester_number}: {self.title}>'


class BptSubject(db.Model):
    __tablename__ = 'bpt_subjects'

    id = db.Column(db.Integer, primary_key=True)
    semester_id = db.Column(db.Integer, db.ForeignKey('bpt_semesters.id', ondelete='CASCADE'), nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(220), unique=True, nullable=False, index=True)
    title = db.Column(db.String(220), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # Anatomy, Physiology, Biochemistry, Biomechanics, etc.
    credits = db.Column(db.Integer, default=4)
    theory_hours = db.Column(db.Integer, default=60)
    practical_hours = db.Column(db.Integer, default=40)
    introduction = db.Column(db.Text, nullable=False)
    syllabus_overview = db.Column(db.Text, nullable=False)
    university_curriculum_tags = db.Column(db.String(300), default='UGC Allied Health, RGUHS, MUHS, KUHS, GGSIPU')
    playlist_en_id = db.Column(db.String(120), nullable=True)
    playlist_hi_id = db.Column(db.String(120), nullable=True)
    is_internship = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    units = db.relationship(
        'BptUnit', backref='subject', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptUnit.unit_number'
    )
    videos = db.relationship(
        'BptVideoLecture', backref='subject', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptVideoLecture.order_num'
    )
    enrollments = db.relationship(
        'BptEnrollment', backref='subject', lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def total_lessons(self):
        return sum(u.lessons.count() for u in self.units)

    def total_videos(self):
        cnt = sum(l.videos.count() for u in self.units for l in u.lessons)
        return cnt

    def all_ordered_lessons(self):
        ordered = []
        for u in self.units:
            for l in u.lessons:
                ordered.append(l)
        return ordered

    def __repr__(self):
        return f'<BptSubject {self.code}: {self.title}>'


class BptUnit(db.Model):
    __tablename__ = 'bpt_units'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=False)
    unit_number = db.Column(db.Integer, default=1)
    title = db.Column(db.String(220), nullable=False)
    overview = db.Column(db.Text, nullable=True)
    learning_objectives = db.Column(db.Text, nullable=True)

    lessons = db.relationship(
        'BptLesson', backref='unit', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptLesson.order_num'
    )

    def __repr__(self):
        return f'<BptUnit U{self.unit_number}: {self.title}>'


class BptLesson(db.Model):
    __tablename__ = 'bpt_lessons'

    id = db.Column(db.Integer, primary_key=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('bpt_units.id', ondelete='CASCADE'), nullable=False)
    order_num = db.Column(db.Integer, default=1)
    title = db.Column(db.String(240), nullable=False)
    slug = db.Column(db.String(240), nullable=False, index=True)
    duration_mins = db.Column(db.Integer, default=25)
    learning_objectives = db.Column(db.Text, nullable=False)
    detailed_explanation = db.Column(db.Text, nullable=False)
    important_definitions = db.Column(db.Text, nullable=True)  # JSON list [{term, definition, hindi_term}]
    clinical_examples = db.Column(db.Text, nullable=True)
    practical_applications = db.Column(db.Text, nullable=True)
    short_answer_questions = db.Column(db.Text, nullable=True)  # JSON list [{q, a}]
    long_answer_questions = db.Column(db.Text, nullable=True)   # JSON list [{q, outline}]
    previous_exam_questions = db.Column(db.Text, nullable=True) # JSON list [{question, marks, university}]
    revision_notes = db.Column(db.Text, nullable=True)
    is_practical = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    videos = db.relationship(
        'BptVideoLecture', backref='lesson', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptVideoLecture.order_num'
    )
    quizzes = db.relationship(
        'BptQuiz', backref='lesson', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptQuiz.order_num'
    )

    def _safe_json(self, field_val):
        try:
            return json.loads(field_val) if field_val else []
        except Exception:
            return []

    def get_definitions(self):
        return self._safe_json(self.important_definitions)

    def get_short_questions(self):
        return self._safe_json(self.short_answer_questions)

    def get_long_questions(self):
        return self._safe_json(self.long_answer_questions)

    def get_prev_exam_questions(self):
        return self._safe_json(self.previous_exam_questions)

    def get_videos_by_lang(self, lang='all'):
        q = self.videos.filter_by(is_available=True)
        if lang in ('en', 'hi'):
            filtered = q.filter_by(language=lang).all()
            if filtered:
                return filtered
        return q.all()

    def get_primary_video(self, lang='all'):
        vids = self.get_videos_by_lang(lang=lang)
        return vids[0] if vids else None

    def __repr__(self):
        return f'<BptLesson {self.title}>'


class BptPracticalModule(db.Model):
    __tablename__ = 'bpt_practical_modules'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    title = db.Column(db.String(220), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    clinical_area = db.Column(db.String(150), nullable=False)
    safety_disclaimer = db.Column(db.Text, nullable=False)
    indications = db.Column(db.Text, nullable=True)
    contraindications = db.Column(db.Text, nullable=True)
    equipment_needed = db.Column(db.Text, nullable=True)
    step_by_step_protocol = db.Column(db.Text, nullable=False)  # JSON list of {step, title, detail}
    normal_values_reference = db.Column(db.Text, nullable=True)
    clinical_notes = db.Column(db.Text, nullable=True)
    diagram_svg_key = db.Column(db.String(60), default='rom')
    order_num = db.Column(db.Integer, default=1)

    videos = db.relationship(
        'BptVideoLecture', backref='practical_module', lazy='dynamic',
        cascade='all, delete-orphan', order_by='BptVideoLecture.order_num'
    )

    def get_steps(self):
        try:
            return json.loads(self.step_by_step_protocol) if self.step_by_step_protocol else []
        except Exception:
            return []

    def __repr__(self):
        return f'<BptPracticalModule {self.title}>'


class BptVideoLecture(db.Model):
    __tablename__ = 'bpt_video_lectures'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='CASCADE'), nullable=True)
    practical_id = db.Column(db.Integer, db.ForeignKey('bpt_practical_modules.id', ondelete='CASCADE'), nullable=True)
    video_id = db.Column(db.String(40), nullable=False, index=True)
    title = db.Column(db.String(300), nullable=False)
    channel_name = db.Column(db.String(180), nullable=False)
    duration = db.Column(db.String(30), nullable=True)
    language = db.Column(db.String(15), default='en')  # 'en' or 'hi'
    thumbnail_url = db.Column(db.String(500), nullable=True)
    embed_url = db.Column(db.String(500), nullable=False)
    playlist_id = db.Column(db.String(120), nullable=True)
    source = db.Column(db.String(40), default='curated_verified')  # 'youtube_api', 'curated_verified', 'teacher'
    is_verified = db.Column(db.Boolean, default=True)
    is_available = db.Column(db.Boolean, default=True)
    order_num = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'video_id': self.video_id,
            'title': self.title,
            'channel_name': self.channel_name,
            'duration': self.duration or '',
            'language': self.language,
            'thumbnail_url': self.thumbnail_url or f'https://i.ytimg.com/vi/{self.video_id}/hqdefault.jpg',
            'embed_url': self.embed_url,
            'playlist_id': self.playlist_id,
            'source': self.source,
            'is_verified': self.is_verified,
            'is_available': self.is_available,
            'subject_id': self.subject_id,
            'lesson_id': self.lesson_id,
            'practical_id': self.practical_id
        }


class BptQuiz(db.Model):
    __tablename__ = 'bpt_quizzes'

    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='CASCADE'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(350), nullable=False)
    option_b = db.Column(db.String(350), nullable=False)
    option_c = db.Column(db.String(350), nullable=False)
    option_d = db.Column(db.String(350), nullable=False)
    correct_option = db.Column(db.String(5), nullable=False)  # 'A', 'B', 'C', 'D'
    explanation = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(40), default='University Exam')
    order_num = db.Column(db.Integer, default=1)


class BptEnrollment(db.Model):
    __tablename__ = 'bpt_enrollments'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=False)
    university_board = db.Column(db.String(100), default='UGC Allied Health / Standard BPT')
    progress_percent = db.Column(db.Float, default=0.0)
    enrolled_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_accessed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('user_id', 'subject_id', name='_bpt_user_subj_uc'),)


class BptStudentProgress(db.Model):
    __tablename__ = 'bpt_student_progress'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=False)
    is_completed = db.Column(db.Boolean, default=False)
    study_seconds = db.Column(db.Integer, default=0)
    last_video_id = db.Column(db.String(40), nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    lesson = db.relationship('BptLesson')
    subject = db.relationship('BptSubject')

    __table_args__ = (db.UniqueConstraint('user_id', 'lesson_id', name='_bpt_user_lesson_uc'),)


class BptVideoHistory(db.Model):
    __tablename__ = 'bpt_video_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    video_lecture_id = db.Column(db.Integer, db.ForeignKey('bpt_video_lectures.id', ondelete='SET NULL'), nullable=True)
    video_id = db.Column(db.String(40), nullable=False)
    video_title = db.Column(db.String(300), nullable=False)
    channel_name = db.Column(db.String(180), nullable=True)
    language = db.Column(db.String(15), default='en')
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='SET NULL'), nullable=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='SET NULL'), nullable=True)
    watch_seconds = db.Column(db.Integer, default=0)
    watched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    subject = db.relationship('BptSubject')
    lesson = db.relationship('BptLesson')


class BptBookmark(db.Model):
    __tablename__ = 'bpt_bookmarks'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='CASCADE'), nullable=True)
    practical_id = db.Column(db.Integer, db.ForeignKey('bpt_practical_modules.id', ondelete='CASCADE'), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=True)
    item_type = db.Column(db.String(30), default='lesson')  # 'lesson', 'practical', 'video'
    title = db.Column(db.String(260), nullable=False)
    link = db.Column(db.String(350), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('user_id', 'item_type', 'title', name='_bpt_user_bm_uc'),)


class BptQuizResult(db.Model):
    __tablename__ = 'bpt_quiz_results'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('bpt_lessons.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('bpt_subjects.id', ondelete='CASCADE'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    answers_json = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    lesson = db.relationship('BptLesson')
    subject = db.relationship('BptSubject')


# ==============================================================================
# COURSE-LEVEL 20-QUESTION QUIZ, 35-QUESTION EXAM & VISION LAB MODELS
# ==============================================================================

class CourseQuestionBank(db.Model):
    __tablename__ = 'course_question_bank'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(400), nullable=False)
    option_b = db.Column(db.String(400), nullable=False)
    option_c = db.Column(db.String(400), nullable=False)
    option_d = db.Column(db.String(400), nullable=False)
    correct_option = db.Column(db.String(5), nullable=False)  # 'A', 'B', 'C', 'D'
    explanation = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(20), default='medium')  # 'easy', 'medium', 'hard'
    module_name = db.Column(db.String(200), nullable=True)
    pool_type = db.Column(db.String(20), default='bank')  # 'quiz', 'exam', 'bank'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    course = db.relationship('Course', backref=db.backref('question_bank', lazy='dynamic', cascade='all, delete-orphan'))


class CourseQuizAttempt(db.Model):
    __tablename__ = 'course_quiz_attempts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True)
    question_ids_json = db.Column(db.Text, nullable=False)  # JSON list of question IDs used
    option_map_json = db.Column(db.Text, nullable=True)  # JSON map of randomized option orders
    answers_json = db.Column(db.Text, nullable=True)
    score = db.Column(db.Integer, default=0)
    total_questions = db.Column(db.Integer, default=20)
    percentage = db.Column(db.Float, default=0.0)
    is_passed = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default='in_progress')  # 'in_progress', 'submitted'
    time_taken_seconds = db.Column(db.Integer, default=0)
    started_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    submitted_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', backref=db.backref('course_quiz_attempts', lazy='dynamic'))
    course = db.relationship('Course', backref=db.backref('quiz_attempts', lazy='dynamic'))

    def get_question_ids(self):
        try:
            return json.loads(self.question_ids_json) if self.question_ids_json else []
        except Exception:
            return []

    def get_answers(self):
        try:
            return json.loads(self.answers_json) if self.answers_json else {}
        except Exception:
            return {}


class CourseExamAttempt(db.Model):
    __tablename__ = 'course_exam_attempts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True)
    attempt_number = db.Column(db.Integer, default=1)
    question_ids_json = db.Column(db.Text, nullable=False)  # Exactly 35 unique IDs excluding quiz IDs
    option_map_json = db.Column(db.Text, nullable=True)
    answers_json = db.Column(db.Text, nullable=True)
    correct_count = db.Column(db.Integer, default=0)
    incorrect_count = db.Column(db.Integer, default=0)
    unanswered_count = db.Column(db.Integer, default=35)
    total_questions = db.Column(db.Integer, default=35)
    score = db.Column(db.Integer, default=0)
    total_marks = db.Column(db.Integer, default=35)
    percentage = db.Column(db.Float, default=0.0)
    is_passed = db.Column(db.Boolean, default=False)
    duration_minutes = db.Column(db.Integer, default=45)
    time_taken_seconds = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='in_progress')  # 'in_progress', 'submitted'
    started_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    submitted_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', backref=db.backref('course_exam_attempts', lazy='dynamic'))
    course = db.relationship('Course', backref=db.backref('exam_attempts', lazy='dynamic'))

    def get_question_ids(self):
        try:
            return json.loads(self.question_ids_json) if self.question_ids_json else []
        except Exception:
            return []

    def get_answers(self):
        try:
            return json.loads(self.answers_json) if self.answers_json else {}
        except Exception:
            return {}


class VisionLabSession(db.Model):
    __tablename__ = 'vision_lab_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    mode = db.Column(db.String(20), default='image')  # 'image', 'video'
    filter_type = db.Column(db.String(50), nullable=False)
    dimensions = db.Column(db.String(50), nullable=True)
    metrics_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


# ==============================================================================
# PASSWORD RESET, EMAIL LOGS, AUTHENTIC RESOURCE LIBRARY & CLASS 11-12 MODELS
# ==============================================================================

class PasswordResetToken(db.Model):
    __tablename__ = 'password_reset_tokens'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    token = db.Column(db.String(128), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', backref=db.backref('reset_tokens', lazy='dynamic'))


class EmailLog(db.Model):
    __tablename__ = 'email_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    recipient_email = db.Column(db.String(150), nullable=False)
    event_type = db.Column(db.String(50), nullable=False)  # 'registration', 'login_alert', 'google_login', 'password_reset', 'password_changed', 'enrollment', 'completion'
    subject = db.Column(db.String(250), nullable=False)
    status = db.Column(db.String(30), default='not_configured')  # 'sent', 'not_configured', 'failed'
    provider_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class AcademicResource(db.Model):
    __tablename__ = 'academic_resources'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    resource_type = db.Column(db.String(40), nullable=False)  # 'Textbook', 'Reference Book', 'Research Paper', 'Academic Journal'
    category = db.Column(db.String(120), nullable=False, index=True)
    subject = db.Column(db.String(120), nullable=False)
    authors = db.Column(db.String(250), nullable=False)
    publisher = db.Column(db.String(200), nullable=False)
    publication_year = db.Column(db.String(20), nullable=False)
    edition = db.Column(db.String(80), nullable=True)
    description = db.Column(db.Text, nullable=False)
    source_website = db.Column(db.String(150), nullable=False)
    original_url = db.Column(db.String(500), nullable=False)
    pdf_url = db.Column(db.String(500), nullable=True)
    is_open_access = db.Column(db.Boolean, default=True)
    is_available = db.Column(db.Boolean, default=True)
    verification_status = db.Column(db.String(40), default='Verified')
    access_type = db.Column(db.String(60), default='Open Educational Resource')
    syllabus_version = db.Column(db.String(120), nullable=True)
    table_of_contents_json = db.Column(db.Text, nullable=True)
    library_section = db.Column(db.String(20), default='theory', index=True)  # 'theory' or 'coding'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class DigitalBookReadingProgress(db.Model):
    __tablename__ = 'digital_book_reading_progress'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    resource_id = db.Column(db.Integer, db.ForeignKey('academic_resources.id', ondelete='CASCADE'), nullable=True, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=True, index=True)
    last_chapter = db.Column(db.Integer, default=1)
    progress_pct = db.Column(db.Float, default=0.0)
    personal_notes = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class SchoolSubject(db.Model):
    __tablename__ = 'school_subjects'

    id = db.Column(db.Integer, primary_key=True)
    class_level = db.Column(db.String(10), nullable=False, index=True)  # '11', '12'
    board = db.Column(db.String(60), nullable=False, default='CBSE', index=True)
    stream = db.Column(db.String(40), nullable=False, index=True)  # 'Science', 'Commerce', 'Arts'
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(150), unique=True, nullable=False, index=True)
    medium_support = db.Column(db.String(60), default='English & Hindi')
    syllabus_overview = db.Column(db.Text, nullable=False)
    official_syllabus_url = db.Column(db.String(400), nullable=True)
    pyq_url = db.Column(db.String(400), nullable=True)
    textbook_url = db.Column(db.String(400), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    chapters = db.relationship('SchoolChapter', backref='subject', lazy='dynamic', order_by='SchoolChapter.chapter_number', cascade='all, delete-orphan')


class SchoolChapter(db.Model):
    __tablename__ = 'school_chapters'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('school_subjects.id', ondelete='CASCADE'), nullable=False, index=True)
    chapter_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(220), nullable=False)
    title_hi = db.Column(db.String(220), nullable=True)
    explanation = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=False)
    solved_examples = db.Column(db.Text, nullable=False)
    important_qa = db.Column(db.Text, nullable=False)
    practice_exercises = db.Column(db.Text, nullable=False)
    revision_notes = db.Column(db.Text, nullable=False)
    mcqs_json = db.Column(db.Text, nullable=False)  # JSON list of {question, a, b, c, d, correct, explanation}
    video_en_id = db.Column(db.String(40), nullable=True)
    video_en_title = db.Column(db.String(220), nullable=True)
    video_en_channel = db.Column(db.String(120), nullable=True)
    video_hi_id = db.Column(db.String(40), nullable=True)
    video_hi_title = db.Column(db.String(220), nullable=True)
    video_hi_channel = db.Column(db.String(120), nullable=True)

    def get_mcqs(self):
        try:
            return json.loads(self.mcqs_json) if self.mcqs_json else []
        except Exception:
            return []


class SchoolChapterProgress(db.Model):
    __tablename__ = 'school_chapter_progress'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey('school_chapters.id', ondelete='CASCADE'), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('school_subjects.id', ondelete='CASCADE'), nullable=False)
    is_completed = db.Column(db.Boolean, default=True)
    completed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('user_id', 'chapter_id', name='_school_user_chapter_uc'),)


class SchoolVideoProgress(db.Model):
    __tablename__ = 'school_video_progress'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey('school_chapters.id', ondelete='CASCADE'), nullable=False, index=True)
    language = db.Column(db.String(10), default='en')
    last_position_sec = db.Column(db.Float, default=0.0)
    duration_sec = db.Column(db.Float, default=0.0)
    progress_pct = db.Column(db.Float, default=0.0)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('user_id', 'chapter_id', name='_school_user_video_uc'),)


class SchoolChapterQuizAttempt(db.Model):
    __tablename__ = 'school_chapter_quiz_attempts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey('school_chapters.id', ondelete='CASCADE'), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('school_subjects.id', ondelete='CASCADE'), nullable=False)
    score = db.Column(db.Integer, default=0)
    total_questions = db.Column(db.Integer, default=0)
    percentage = db.Column(db.Float, default=0.0)
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


# ==============================================================================
# ADMIN AUDIT LOG, PLATFORM FEEDBACK & CODING PRACTICE MODELS
# ==============================================================================

class AdminAuditLog(db.Model):
    __tablename__ = 'admin_audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    admin_email = db.Column(db.String(150), nullable=False)
    action = db.Column(db.String(80), nullable=False)
    target_type = db.Column(db.String(50), nullable=True)
    target_id = db.Column(db.String(80), nullable=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class PlatformFeedback(db.Model):
    __tablename__ = 'platform_feedback'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    feedback_type = db.Column(db.String(40), nullable=False)  # 'course_rating', 'book_rating', 'broken_video', 'incorrect_content', 'technical_bug', 'suggestion', 'support'
    target_title = db.Column(db.String(220), nullable=True)
    rating = db.Column(db.Integer, nullable=True)  # 1-5 stars
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default='open')  # 'open', 'in_progress', 'resolved'
    admin_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', backref=db.backref('platform_feedbacks', lazy='dynamic'))


class CodingChallenge(db.Model):
    __tablename__ = 'coding_challenges'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    language = db.Column(db.String(40), nullable=False)  # 'python', 'javascript', 'java', 'cpp', 'c'
    difficulty = db.Column(db.String(20), default='Easy')
    description = db.Column(db.Text, nullable=False)
    starter_code = db.Column(db.Text, nullable=False)
    expected_output = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class CodingSubmission(db.Model):
    __tablename__ = 'coding_submissions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('coding_challenges.id', ondelete='CASCADE'), nullable=False)
    language = db.Column(db.String(40), nullable=False)
    code = db.Column(db.Text, nullable=False)
    actual_output = db.Column(db.Text, nullable=True)
    passed = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class LiveClass(db.Model):
    __tablename__ = 'live_classes'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(220), nullable=False)
    category = db.Column(db.String(60), nullable=False, index=True)  # 'BPT', 'Technical', 'Class 11 & 12'
    subject = db.Column(db.String(120), nullable=False)
    instructor = db.Column(db.String(120), nullable=False)
    language = db.Column(db.String(20), default='en')  # 'en', 'hi', 'bilingual'
    description = db.Column(db.Text, nullable=True)
    room_slug = db.Column(db.String(120), nullable=False, unique=True)
    meeting_url = db.Column(db.String(500), nullable=False)
    recording_url = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), default='live')  # 'live', 'upcoming', 'recorded'
    scheduled_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    duration_min = db.Column(db.Integer, default=60)
    join_count = db.Column(db.Integer, default=0)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

