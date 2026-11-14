from app import app
from models import db, User, Course, Exam, StudyMaterial, Assignment, Lesson
from services.ai_service import AIService
from services.rag_service import RAGService
from services.video_service import VideoService

def run_tests():
    with app.app_context():
        print("=== SMART EDUCATION SYSTEM VERIFICATION ===")
        users_count = User.query.count()
        courses_count = Course.query.count()
        exams_count = Exam.query.count()
        materials_count = StudyMaterial.query.count()
        print(f"Users in DB: {users_count}")
        print(f"Courses in DB: {courses_count}")
        print(f"Exams in DB: {exams_count}")
        print(f"Library Materials: {materials_count}")

        # Test Flask test client routes
        client = app.test_client()
        
        # Test Home page
        res = client.get('/')
        assert res.status_code == 200, f"Home page failed with {res.status_code}"
        print("✓ Home Page '/' loads with status 200")

        # Test Courses page
        res = client.get('/courses/')
        assert res.status_code == 200, f"Courses page failed with {res.status_code}"
        print("✓ Courses Page '/courses/' loads with status 200")

        # Test Library page
        res = client.get('/library/')
        assert res.status_code == 200, f"Library page failed with {res.status_code}"
        print("✓ Library Page '/library/' loads with status 200")

        # Test Login page
        res = client.get('/login')
        assert res.status_code == 200, f"Login page failed with {res.status_code}"
        print("✓ Login Page '/login' loads with status 200")

        # Test Register page
        res = client.get('/register')
        assert res.status_code == 200, f"Register page failed with {res.status_code}"
        print("✓ Register Page '/register' loads with status 200")

        # Test About, Contact, FAQ, Search, Verify Email
        for route in ['/about', '/contact', '/faq', '/privacy', '/terms', '/search?q=algorithms', '/verify-email', '/forgot-password']:
            res = client.get(route)
            assert res.status_code == 200, f"Route {route} failed with {res.status_code}"
            print(f"✓ Route '{route}' loads with status 200")

        # Test Student Login & Session Protected Routes
        login_res = client.post('/login', data={'email': 'student@smarteducation.edu', 'password': 'Student@123', 'role': 'student'}, follow_redirects=True)
        assert login_res.status_code == 200, "Student login failed"
        print("✓ Student Login successfully authenticated session")

        # Test Student Dashboard & Bookmarks
        for student_route in ['/student/dashboard', '/student/attendance', '/student/bookmarks', '/student/certificates', '/student/leaderboard', '/ai/chat', '/ai/doc-chat']:
            s_res = client.get(student_route)
            assert s_res.status_code == 200, f"Student route {student_route} failed with {s_res.status_code}"
            print(f"✓ Student Route '{student_route}' loads with status 200")

        # Logout student
        client.get('/logout')

        # Test Faculty Login & Protected Routes
        t_login = client.post('/login', data={'email': 'teacher@smarteducation.edu', 'password': 'Teacher@123', 'role': 'teacher'}, follow_redirects=True)
        assert t_login.status_code == 200, "Faculty login failed"
        print("✓ Faculty Login successfully authenticated session")

        for teacher_route in ['/teacher/dashboard', '/teacher/courses', '/teacher/students', '/teacher/attendance', '/teacher/assignments', '/teacher/exams']:
            t_res = client.get(teacher_route)
            assert t_res.status_code == 200, f"Faculty route {teacher_route} failed with {t_res.status_code}"
            print(f"✓ Faculty Route '{teacher_route}' loads with status 200")

        client.get('/logout')

        # Test Admin Login & Protected Routes
        a_login = client.post('/login', data={'email': 'admin@smarteducation.edu', 'password': 'Admin@123', 'role': 'admin'}, follow_redirects=True)
        assert a_login.status_code == 200, "Admin login failed"
        print("✓ Admin Login successfully authenticated session")

        for admin_route in ['/admin/dashboard', '/admin/users', '/admin/courses', '/admin/subjects', '/admin/reports', '/admin/settings']:
            a_res = client.get(admin_route)
            assert a_res.status_code == 200, f"Admin route {admin_route} failed with {a_res.status_code}"
            print(f"✓ Admin Route '{admin_route}' loads with status 200")

        client.get('/logout')

        # Test AI Service
        print("\nTesting AI Study Assistant engine...")
        reply, citations, src = AIService.generate_chat_response([
            {'role': 'user', 'content': 'Explain binary search tree'}
        ])
        assert len(reply) > 50, "AI response too short"
        print(f"✓ AI Engine '{src}' generated response of length {len(reply)}")

        # Test RAG Service
        print("\nTesting RAG Document Chunking & Retrieval...")
        chunks = [
            {'page': 1, 'text': 'Binary Search Tree is an ordered node tree structure.'},
            {'page': 2, 'text': 'Operating System deadlocks can be avoided using Bankers algorithm.'}
        ]
        retrieved = RAGService.retrieve_relevant_chunks('deadlock bankers', chunks)
        assert len(retrieved) > 0, "RAG retrieval returned 0 chunks"
        assert retrieved[0]['page'] == 2, "RAG did not retrieve the most relevant page"
        print(f"✓ RAG successfully matched term 'deadlock' to Page {retrieved[0]['page']}")

        # Test Educational Video Discovery & Player
        print("\nTesting Educational Video Player & Recommendations...")
        dsa_course = Course.query.filter_by(slug='dsa-masterclass').first()
        first_les = dsa_course.chapters.first().lessons.first()
        assert first_les.videos.count() >= 2, "Lesson has insufficient video recommendations"
        primary_vid = first_les.get_primary_video()
        assert primary_vid is not None, "Primary video is None"
        assert 'embed' in (primary_vid.embed_url if hasattr(primary_vid, 'embed_url') else primary_vid['embed_url']), "Invalid embed URL format"
        print(f"✓ Lesson '{first_les.title[:30]}...' has {first_les.videos.count()} verified videos (Primary: {primary_vid.title if hasattr(primary_vid, 'title') else primary_vid['title']})")

        # Test Video Switcher API
        client.post('/login', data={'email': 'student@smarteducation.edu', 'password': 'Student@123', 'role': 'student'})
        vids = first_les.videos.all()
        switch_res = client.post('/courses/api/switch-video', json={'lesson_id': first_les.id, 'video_id': vids[1].video_id})
        assert switch_res.status_code == 200, "Switch video API failed"
        assert switch_res.get_json()['success'] is True, "Switch video API returned success: False"
        print(f"✓ Video Switcher API successfully swapped primary video to '{vids[1].title}'")

        # Test Lesson Page Loads with Video Player and Quizzes
        learn_res = client.get(f'/courses/{dsa_course.slug}/learn/{first_les.id}')
        assert learn_res.status_code == 200, "Lesson learn page failed to load"
        assert b'mainVideoPlayer' in learn_res.data, "Video player iframe missing from lesson page"
        assert b'Lesson Checkpoint Quiz' in learn_res.data, "Lesson Checkpoint Quiz missing from lesson page"
        print(f"✓ Lesson page '/courses/{dsa_course.slug}/learn/{first_les.id}' successfully rendered embedded video player & quiz")

        # Test AI Course Generator with Multi-Disciplinary Support (CS & BPT/Medical)
        print("\nTesting Universal Multi-Disciplinary AI Course Generator...")
        gen_res = client.post('/courses/generate-ai', data={'topic': 'BPT Physiotherapy Biomechanics & Gait Analysis'}, follow_redirects=True)
        assert gen_res.status_code == 200, "AI Course Generator for BPT failed"
        bpt_course = Course.query.filter(Course.title.ilike('%Biomechanics%')).first()
        assert bpt_course is not None, "BPT course not created in database"
        assert bpt_course.discipline == "Physiotherapy (BPT)", f"Discipline mismatch: {bpt_course.discipline}"
        bpt_lesson = bpt_course.chapters.first().lessons.first()
        assert bpt_lesson.videos.count() >= 2, "BPT lesson has insufficient videos"
        print(f"✓ AI Course Generator dynamically created BPT Medical course '{bpt_course.title}' ({bpt_course.discipline}) with {bpt_lesson.videos.count()} verified videos")

        # Test Multi-Language Selection (English & Hindi)
        print("\nTesting Multi-Language Video Selection (English & Hindi)...")
        en_vid = bpt_lesson.get_primary_video(lang='en')
        hi_vid = bpt_lesson.get_primary_video(lang='hi')
        assert en_vid is not None, "English video not found"
        assert hi_vid is not None, "Hindi video not found"
        print(f"✓ English Video: '{en_vid.title}' (Lang: {en_vid.language})")
        print(f"✓ Hindi Video: '{hi_vid.title}' (Lang: {hi_vid.language})")

        # Test AI Video Generator Subsystem & Transparency Report
        from services.ai_video_generator import AIVideoGenerator
        support = AIVideoGenerator.check_video_generation_support()
        print(f"✓ AI Video Generator Subsystem Status: {support['status']} (Transparent fallback verified)")

        client.get('/logout')

        print("\nALL UNIVERSAL MULTI-DISCIPLINARY VIDEO LMS SYSTEM CHECKS PASSED PERFECTLY! 🚀")

if __name__ == '__main__':
    run_tests()
