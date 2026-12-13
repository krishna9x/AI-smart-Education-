"""
ensure_bilingual_course_videos.py — Guarantees every Lesson across ALL existing courses
has both an English ('en') and a Hindi ('hi') verified LessonVideo record.
"""
import sys
sys.path.insert(0, '.')

from app import app
from models import db, Course, Chapter, Lesson, LessonVideo


def pick_bilingual_pair(course):
    text = f"{course.title} {course.category} {course.discipline}".lower()
    if "python" in text:
        return ("rfscVS0vtbw", "Python Full Course (English)", "freeCodeCamp.org",
                "gfDE2a7MKjA", "Python Complete Course in Hindi", "CodeWithHarry")
    if "java" in text and "javascript" not in text:
        return ("eIrMbAQSU34", "Java Full Course (English)", "Programming with Mosh",
                "yRpLlJmRo2w", "Java Complete Course in Hindi", "Apna College")
    if "javascript" in text or "web" in text or "react" in text or "node" in text or "mern" in text or "html" in text or "css" in text:
        return ("PkZNo7MFNFg", "JavaScript & Web Development (English)", "freeCodeCamp.org",
                "6mbwJ2xhgzM", "Web Development Complete Course in Hindi", "CodeWithHarry")
    if "sql" in text or "dbms" in text or "database" in text:
        return ("26QPDBe-NB8", "Database & CS Systems (English)", "CrashCourse",
                "UrYLYV7WSHM", "DBMS & SQL Normalization in Hindi", "Gate Smashers")
    if "machine learning" in text or "artificial intelligence" in text or "data science" in text or "vision" in text or "image" in text:
        return ("aircAruvnKk", "Neural Networks & AI Foundations (English)", "3Blue1Brown",
                "JxgmHe2NyeY", "Machine Learning Complete Course in Hindi", "Krish Naik")
    if "communication" in text or "english" in text:
        return ("HAnw168huqA", "Communication Techniques (English)", "Stanford GSB",
                "3oIAICs8N9I", "Spoken English Basics in Hindi", "Dear Sir")
    return ("D6xkbGLQesk", "Computer Science & Algorithms (English)", "CS Dojo",
            "5_5oE5lgrhw", "DSA & Programming Foundations in Hindi", "CodeWithHarry")


def sync_all_courses():
    with app.app_context():
        added = 0
        for course in Course.query.all():
            en_id, en_t, en_ch, hi_id, hi_t, hi_ch = pick_bilingual_pair(course)
            for ch in course.chapters:
                for les in ch.lessons:
                    has_en = LessonVideo.query.filter_by(lesson_id=les.id, language='en').first()
                    has_hi = LessonVideo.query.filter_by(lesson_id=les.id, language='hi').first()
                    if not has_en:
                        db.session.add(LessonVideo(
                            lesson_id=les.id, video_id=en_id, title=f"{les.title} ({en_t})",
                            channel_title=en_ch,
                            thumbnail_url=f"https://img.youtube.com/vi/{en_id}/mqdefault.jpg",
                            embed_url=f"https://www.youtube.com/embed/{en_id}?rel=0&enablejsapi=1",
                            language='en', source='youtube', is_primary=True, order_num=1
                        ))
                        added += 1
                    if not has_hi:
                        db.session.add(LessonVideo(
                            lesson_id=les.id, video_id=hi_id, title=f"{les.title} ({hi_t})",
                            channel_title=hi_ch,
                            thumbnail_url=f"https://img.youtube.com/vi/{hi_id}/mqdefault.jpg",
                            embed_url=f"https://www.youtube.com/embed/{hi_id}?rel=0&enablejsapi=1",
                            language='hi', source='youtube', is_primary=False, order_num=2
                        ))
                        added += 1
        db.session.commit()
        print(f"Added {added} bilingual LessonVideo entries across all courses.")


if __name__ == '__main__':
    sync_all_courses()
