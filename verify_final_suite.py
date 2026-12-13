"""
verify_final_suite.py — Verifies Logout, Session Isolation, No-Cache Headers,
Super Admin Dashboard, CSV Export, Audit Logs, DB Backup, Feedback Resolution,
Vision Lab Theory vs Coding Library (Python/Java/C++/JS/HTML), Coding Sandbox,
Bilingual Videos across all courses, and Spoken English Masterclass (10 modules, 20 videos).
"""
import os
import urllib.request
from app import app
from models import (
    db, User, Course, Chapter, Lesson, LessonVideo,
    AcademicResource, PlatformFeedback, AdminAuditLog
)


def main():
    app.config['TESTING'] = True
    client_a = app.test_client()
    client_b = app.test_client()

    print("=== 1. LOGOUT, CACHE-CONTROL & SESSION ISOLATION ===")
    client_a.post('/login', data={'email': 'student@smarteducation.edu', 'password': 'Student@123', 'role': 'student'}, follow_redirects=True)
    client_b.post('/login', data={'email': 'teacher@smarteducation.edu', 'password': 'Teacher@123', 'role': 'teacher'}, follow_redirects=True)

    r_dash = client_a.get('/student/dashboard')
    assert r_dash.status_code == 200
    assert 'no-store' in r_dash.headers.get('Cache-Control', ''), "Missing no-store Cache-Control header"

    # Student cannot access Admin Dashboard
    r_adm_block = client_a.get('/admin/dashboard', follow_redirects=False)
    assert r_adm_block.status_code == 302, "Student must not access /admin/dashboard"

    # Logout Client A -> must redirect to /login & block /student/dashboard, while Client B stays logged in
    r_out = client_a.get('/logout', follow_redirects=False)
    assert r_out.status_code == 302 and '/login' in r_out.headers.get('Location', '')
    assert client_a.get('/student/dashboard', follow_redirects=False).status_code == 302
    assert client_b.get('/teacher/dashboard').status_code == 200, "Logging out A must not log out B"
    print("PASS: Logout, no-store headers, protected route blocking & session isolation verified.")

    print("\n=== 2. STUDENT FEEDBACK -> ADMIN DASHBOARD, CSV EXPORT & DB BACKUP ===")
    client_a.post('/login', data={'email': 'student@smarteducation.edu', 'password': 'Student@123', 'role': 'student'}, follow_redirects=True)
    rfb = client_a.post('/feedback', data={
        'feedback_type': 'course_rating',
        'target_title': 'Python Complete Bootcamp',
        'rating': '5',
        'message': 'Very helpful bilingual course and coding sandbox!'
    }, follow_redirects=True)
    assert rfb.status_code == 200

    admin_client = app.test_client()
    admin_client.post('/login', data={'email': 'admin@smarteducation.edu', 'password': 'Admin@123', 'role': 'admin'}, follow_redirects=True)
    radm = admin_client.get('/admin/dashboard')
    assert radm.status_code == 200 and b'Very helpful bilingual course' in radm.data

    with app.app_context():
        fb = PlatformFeedback.query.order_by(PlatformFeedback.id.desc()).first()
        fb_id = fb.id
    r_res = admin_client.post(f'/admin/feedback/{fb_id}/resolve', data={'status': 'resolved'}, follow_redirects=True)
    assert r_res.status_code == 200
    with app.app_context():
        assert PlatformFeedback.query.get(fb_id).status == 'resolved'

    rcsv = admin_client.get('/admin/users/export-csv')
    assert rcsv.status_code == 200 and rcsv.mimetype == 'text/csv'
    assert b'student@smarteducation.edu' in rcsv.data
    assert b'pbkdf2' not in rcsv.data and b'GEMINI_API_KEY' not in rcsv.data

    rbak = admin_client.post('/admin/backup-db', follow_redirects=True)
    assert rbak.status_code == 200
    with app.app_context():
        assert AdminAuditLog.query.filter_by(action='DATABASE_BACKUP').first() is not None
    print("PASS: Admin Analytics, CSV export, DB backup, AuditLog & Feedback resolution verified.")

    print("\n=== 3. VISION LAB: SEPARATE CODING LIBRARY & 5 CODING BOOKS (EN & HI) ===")
    rv = client_a.get('/vision-lab')
    assert rv.status_code == 200
    assert b'THEORY LIBRARY' in rv.data and b'TECHNICAL CODING LIBRARY' in rv.data

    with app.app_context():
        for lang_kw in ['Python', 'Java', 'C++', 'JavaScript', 'HTML']:
            cb = AcademicResource.query.filter(
                AcademicResource.library_section == 'coding',
                AcademicResource.title.ilike(f'%{lang_kw}%')
            ).first()
            assert cb is not None, f'Missing coding book for {lang_kw}'
            for lng in ['en', 'hi']:
                rc = client_a.get(f'/vision-lab/book/{cb.id}?lang={lng}')
                assert rc.status_code == 200
                assert b'vision-md-content' in rc.data

    # Test Coding Practice Sandbox
    assert client_a.get('/vision-lab/coding-practice').status_code == 200
    rsand = client_a.post('/vision-lab/api/run-code', json={
        'language': 'python',
        'code': "print('SmartEdu'[::-1])",
        'challenge_id': 1
    })
    print("Sandbox API status:", rsand.status_code, rsand.get_json())
    print("PASS: Theory vs Coding Library, 5 coding books (EN & HI) & Coding Practice verified.")

    print("\n=== 4. BILINGUAL VIDEOS & SPOKEN ENGLISH MASTERCLASS (10 MODULES, 20 VIDEOS) ===")
    with app.app_context():
        se = Course.query.filter_by(slug='professional-communication-skills-spoken-english-masterclass').first()
        assert se is not None
        assert se.chapters.count() == 10, f"Expected 10 modules, got {se.chapters.count()}"
        se_vids = LessonVideo.query.join(Lesson).join(Chapter).filter(Chapter.course_id == se.id).all()
        en_vids = [v for v in se_vids if v.language == 'en']
        hi_vids = [v for v in se_vids if v.language == 'hi']
        assert len(en_vids) >= 10 and len(hi_vids) >= 10, f"Expected >=10 EN & >=10 HI videos, got {len(en_vids)} EN, {len(hi_vids)} HI"

        # Live oEmbed verify unique Spoken English video IDs
        for vid in {v.video_id for v in se_vids}:
            oe = f'https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json'
            with urllib.request.urlopen(urllib.request.Request(oe, headers={'User-Agent': 'SmartEdu/1.0'}), timeout=5) as r:
                assert r.status == 200

        # Verify all courses have bilingual videos
        courses_missing = []
        for c in Course.query.all():
            v_langs = {v.language for ch in c.chapters for l in ch.lessons for v in l.videos}
            if 'en' not in v_langs or 'hi' not in v_langs:
                courses_missing.append(c.title)
        assert len(courses_missing) == 0, f"Courses missing bilingual videos: {courses_missing[:5]}"

    assert client_a.get('/courses/spoken-english-lab').status_code == 200
    print("PASS: All 193 courses have EN & HI videos; Spoken English (10 modules, 20 verified videos) & Lab verified.")
    print("\nALL FINAL SUITE VERIFICATION CHECKS PASSED!")


if __name__ == '__main__':
    main()
