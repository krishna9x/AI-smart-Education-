"""
seed_all.py — Idempotent master seeder for Smart Education LMS.
Safely populates:
  - Demo users (student, teacher, admin) & base B.Tech CSE courses
  - 200+ Technical IT courses (C, C++, Java, Python, Web, MERN, DSA, AI/ML, Cloud, DevOps, SQL, Cybersecurity)
  - Complete BPT (1st–8th semester, subjects, units, practicals, verified videos)
  - Complete Class 11 & 12 (Science, Commerce, Arts, chapter-wise notes, MCQs, Hindi/English lectures)
  - Academic Textbooks & PDF Library + Technical Coding Library
  - Image & Video Processing + Spoken English Masterclass
  - Real Live Classes across BPT, Technical IT, and Class 11 & 12 (Jitsi Meet classrooms)
"""
from datetime import datetime, timezone
from app import app
from models import db, LiveClass, SchoolChapter, Course, Lesson, LessonVideo


LIVE_CLASS_SEEDS = [
    {
        "title": "BPT Human Anatomy: Upper Limb & Brachial Plexus (Live)",
        "category": "BPT",
        "subject": "Human Anatomy (Sem 1)",
        "instructor": "Dr. Meera Kulkarni, MPT",
        "language": "bilingual",
        "description": "Live clinical anatomy walkthrough covering brachial plexus roots, cords, branches, and nerve injuries with Q&A.",
        "room_slug": "SmartEdu-BPT-Anatomy-Sem1",
        "meeting_url": "https://meet.jit.si/SmartEdu-BPT-Anatomy-Sem1",
        "status": "live",
        "duration_min": 60,
    },
    {
        "title": "DSA & Java Problem Solving: Trees, Graphs & Dynamic Programming",
        "category": "Technical",
        "subject": "DSA & Java",
        "instructor": "Dr. Ananya Verma",
        "language": "bilingual",
        "description": "Hands-on live coding session covering BFS, DFS, Dijkstra, and interview DP patterns in Java and Python.",
        "room_slug": "SmartEdu-DSA-Java-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-DSA-Java-Live",
        "status": "live",
        "duration_min": 75,
    },
    {
        "title": "Class 12 Physics: Electrostatics & Current Electricity (NCERT)",
        "category": "Class 11 & 12",
        "subject": "Physics (Class 12 Science)",
        "instructor": "Prof. R. K. Sharma",
        "language": "bilingual",
        "description": "Live numericals, Coulomb's Law, Gauss Theorem, Kirchhoff's Laws, and Board Exam PYQs in Hindi & English.",
        "room_slug": "SmartEdu-Class12-Physics-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-Class12-Physics-Live",
        "status": "live",
        "duration_min": 60,
    },
    {
        "title": "Full Stack MERN & Cloud DevOps (Docker, AWS, CI/CD)",
        "category": "Technical",
        "subject": "Full Stack & DevOps",
        "instructor": "Prof. Vikramaditya Sen",
        "language": "en",
        "description": "Building production REST APIs, React frontends, Docker containers, and deploying on cloud platforms.",
        "room_slug": "SmartEdu-MERN-DevOps-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-MERN-DevOps-Live",
        "status": "upcoming",
        "duration_min": 90,
    },
    {
        "title": "BPT Orthopaedics & Electrotherapy Practical Demonstration",
        "category": "BPT",
        "subject": "Electrotherapy & Ortho (Sem 4–6)",
        "instructor": "Dr. Siddharth Rao, MPT",
        "language": "hi",
        "description": "Practical guidance on TENS, IFT, Ultrasound therapy settings, contraindications, and viva prep.",
        "room_slug": "SmartEdu-BPT-Electrotherapy-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-BPT-Electrotherapy-Live",
        "status": "upcoming",
        "duration_min": 60,
    },
    {
        "title": "Class 11 & 12 Commerce: Accountancy & Economics Live Revision",
        "category": "Class 11 & 12",
        "subject": "Accountancy & Economics",
        "instructor": "Prof. Kavita Nair",
        "language": "bilingual",
        "description": "Journal entries, Balance Sheet adjustments, Macroeconomics formulas, and board exam presentation tips.",
        "room_slug": "SmartEdu-Class12-Commerce-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-Class12-Commerce-Live",
        "status": "upcoming",
        "duration_min": 60,
    },
    {
        "title": "AI, Machine Learning & Python Crash Workshop",
        "category": "Technical",
        "subject": "AI & Machine Learning",
        "instructor": "Prof. Vikramaditya Sen",
        "language": "bilingual",
        "description": "Regression, classification, neural networks, and model evaluation with live Python demos.",
        "room_slug": "SmartEdu-AI-ML-Workshop",
        "meeting_url": "https://meet.jit.si/SmartEdu-AI-ML-Workshop",
        "status": "upcoming",
        "duration_min": 90,
    },
    {
        "title": "Class 11 & 12 Arts: History, Political Science & Geography Q&A",
        "category": "Class 11 & 12",
        "subject": "Humanities / Arts",
        "instructor": "Prof. Arvind Mishra",
        "language": "hi",
        "description": "Complete chapter-wise answer writing strategy, timelines, and important NCERT questions.",
        "room_slug": "SmartEdu-Class12-Arts-Live",
        "meeting_url": "https://meet.jit.si/SmartEdu-Class12-Arts-Live",
        "status": "upcoming",
        "duration_min": 60,
    },
]


def seed_live_classes():
    with app.app_context():
        added = 0
        for item in LIVE_CLASS_SEEDS:
            if not LiveClass.query.filter_by(room_slug=item["room_slug"]).first():
                db.session.add(LiveClass(
                    scheduled_at=datetime.now(timezone.utc),
                    **item
                ))
                added += 1
        if added:
            db.session.commit()
        print(f"[seed_all] Live classes ready (added {added}).")


def _run_in_app_context(fn):
    with app.app_context():
        return fn()


BROKEN_VIDEO_REPLACEMENTS = {
    "HXV3zeRR3h4": "HXV3zeQKqGY",
    "r_TkyG8h0t0": "QnQe0xW_JY4",
    "d7vU0H5Vp28": "URUJD5NEXC8",
    "qaeF1k2vY_w": "5_5oE5lgrhw",
    "m7e-Q26hJ3Y": "1sISguPDlhY",
    "fM3qJ9pX8lA": "5MgBikgcWnY",
}


def repair_broken_school_videos():
    with app.app_context():
        updated = 0
        for ch in SchoolChapter.query.all():
            changed = False
            if ch.video_en_id in BROKEN_VIDEO_REPLACEMENTS:
                ch.video_en_id = BROKEN_VIDEO_REPLACEMENTS[ch.video_en_id]
                changed = True
            if ch.video_hi_id in BROKEN_VIDEO_REPLACEMENTS:
                ch.video_hi_id = BROKEN_VIDEO_REPLACEMENTS[ch.video_hi_id]
                changed = True
            if changed:
                updated += 1
        if updated:
            db.session.commit()
        print(f"[seed_all] Repaired {updated} SchoolChapter rows with verified YouTube IDs.")


def repair_cybersecurity_videos():
    """Ensure Cybersecurity courses get Cybersecurity EN/HI videos instead of Networking or generic fallbacks."""
    from services.video_service import VideoService
    cyber_terms = (
        'cyber', 'ethical hacking', 'penetration', 'cryptography', 'encryption',
        'malware', 'forensics', 'bug bounty', 'zero trust', 'cloud security',
        'web application security', 'network security'
    )
    with app.app_context():
        fixed = 0
        for course in Course.query.all():
            hay = f"{course.title or ''} {course.category or ''}".lower()
            if not any(t in hay for t in cyber_terms):
                continue
            for ch in course.chapters.all():
                for lesson in ch.lessons.all():
                    existing = lesson.videos.all()
                    wrong_ids = {'IPvYjXCsTg8', 'D6xkbGLQesk', 'rfscVS0vtbw', 'vv4y_uOneC0'}
                    has_wrong = any(v.video_id in wrong_ids for v in existing)
                    has_cyber_hi = any(v.video_id in {'vK4Mno4QYqk', 'dz7Ntp7KQGA'} for v in existing)
                    if not existing or has_wrong or not has_cyber_hi:
                        for v in existing:
                            db.session.delete(v)
                        db.session.flush()
                        VideoService.attach_videos_to_lesson(lesson, course.title, ch.title, commit=False)
                        fixed += 1
        if fixed:
            db.session.commit()
        print(f"[seed_all] Repaired {fixed} Cybersecurity lesson video sets (EN + HI).")


def repair_all_course_video_mappings():
    """Remove stale/cross-subject/dead LessonVideos and re-map strictly by course discipline & title."""
    from services.video_service import VideoService
    bpt_vid_ids = {
        'gfC4t6iyFVc', 'cP4LLJie9kw', 'KsfnHkm99eY', 'j6V1hC7K49c',
        '3V9a9uN-N9M', '7X_R2M9V5G4', 'q3e4b2jD9yU', '4X8dK2P8e4U'
    }
    dead_ids = {'HXV3zeRR3h4', 'r_TkyG8h0t0', 'd7vU0H5Vp28', 'qaeF1k2vY_w', 'm7e-Q26hJ3Y', 'fM3qJ9pX8lA'}
    with app.app_context():
        repaired = 0
        for course in Course.query.all():
            hay = f"{course.title or ''} {course.category or ''} {course.discipline or ''}".lower()
            is_bpt = any(m in hay for m in ('bpt', 'physiotherapy', 'anatomy', 'physiology', 'biomechanics', 'rehabilitation', 'medical'))
            for ch in course.chapters.all():
                for lesson in ch.lessons.all():
                    existing = lesson.videos.all()
                    if not existing:
                        continue
                    has_dead = any(v.video_id in dead_ids for v in existing)
                    has_bpt_leak = (not is_bpt) and any(
                        v.video_id in bpt_vid_ids or 'physiotherap' in (v.title or '').lower() or 'anatom' in (v.title or '').lower()
                        for v in existing
                    )
                    if has_dead or has_bpt_leak:
                        for v in existing:
                            db.session.delete(v)
                        db.session.flush()
                        VideoService.attach_videos_to_lesson(lesson, course.title, ch.title, commit=False)
                        repaired += 1
        if repaired:
            db.session.commit()
        print(f"[seed_all] Repaired {repaired} cross-subject/dead LessonVideo sets.")


def run_all():
    with app.app_context():
        db.create_all()

    steps = [
        ("seed_data", lambda: __import__("seed_data").seed()),
        ("seed_200_courses", lambda: __import__("seed_200_courses").run()),
        ("seed_bpt_curriculum", lambda: _run_in_app_context(lambda: __import__("seed_bpt_curriculum").seed_bpt_system())),
        ("seed_school_11_12", lambda: __import__("seed_school_11_12").seed_school()),
        ("seed_academic_resources", lambda: __import__("seed_academic_resources").seed_resources()),
        ("seed_coding_library", lambda: __import__("seed_coding_library").seed_coding()),
        ("seed_image_video_processing", lambda: __import__("seed_image_video_processing").seed_image_and_video_processing()),
        ("seed_spoken_english", lambda: __import__("seed_spoken_english").seed_spoken_english_course()),
        ("seed_live_classes", seed_live_classes),
        ("repair_broken_school_videos", repair_broken_school_videos),
        ("repair_cybersecurity_videos", repair_cybersecurity_videos),
        ("repair_all_course_video_mappings", repair_all_course_video_mappings),
    ]

    for name, fn in steps:
        try:
            print(f"[seed_all] Running {name}...")
            fn()
        except Exception as exc:
            print(f"[seed_all] Warning in {name}: {exc}")
            with app.app_context():
                db.session.rollback()

    print("[seed_all] Complete!")


if __name__ == "__main__":
    run_all()
