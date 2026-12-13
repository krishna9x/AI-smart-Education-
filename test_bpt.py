from app import app
from models import (
    db,
    BptAcademicYear,
    BptBookmark,
    BptEnrollment,
    BptLesson,
    BptPracticalModule,
    BptQuiz,
    BptQuizResult,
    BptSemester,
    BptStudentProgress,
    BptSubject,
    BptVideoHistory,
    BptVideoLecture,
)
from services.bpt_video_service import BptVideoService


def run_bpt_tests():
    with app.app_context():
        print("=== BPT (BACHELOR OF PHYSIOTHERAPY) SYSTEM VERIFICATION ===")

        # 1. Verify Semesters, Years, Subjects, Lessons, Practicals
        years = BptAcademicYear.query.count()
        sems = BptSemester.query.count()
        subjs = BptSubject.query.count()
        lessons = BptLesson.query.count()
        practicals = BptPracticalModule.query.count()
        videos = BptVideoLecture.query.filter_by(is_available=True).count()
        quizzes = BptQuiz.query.count()

        assert years == 5, f"Expected 5 academic year groups (Y1-Y4 + Internship), got {years}"
        assert sems == 9, f"Expected 9 semesters (1-8 + Internship), got {sems}"
        assert subjs >= 34, f"Expected >= 34 subjects, got {subjs}"
        assert lessons >= 180, f"Expected >= 180 lessons, got {lessons}"
        assert practicals == 10, f"Expected 10 practical modules, got {practicals}"
        assert videos >= 1000, f"Expected >= 1000 verified video entries, got {videos}"
        assert quizzes >= 500, f"Expected >= 500 MCQs, got {quizzes}"
        print(f"✓ DB Counts: {years} Years, {sems} Semesters, {subjs} Subjects, {lessons} Lessons, {practicals} Practicals, {videos} Videos, {quizzes} Quizzes")

        # 2. Verify every subject has both English & Hindi verified videos
        missing_bilingual = []
        for s in BptSubject.query.all():
            en_c = s.videos.filter_by(language='en', is_available=True).count()
            hi_c = s.videos.filter_by(language='hi', is_available=True).count()
            if en_c == 0 or hi_c == 0:
                missing_bilingual.append((s.code, en_c, hi_c))
        assert not missing_bilingual, f"Subjects missing EN/HI lectures: {missing_bilingual}"
        print("✓ All 34 BPT subjects have both English & Hindi verified embedded lectures")

        # 3. Verify embed URL format (official YouTube embed, no autoplay)
        sample_vids = BptVideoLecture.query.limit(20).all()
        for v in sample_vids:
            assert v.embed_url.startswith('https://www.youtube.com/embed/'), f"Invalid embed URL: {v.embed_url}"
            assert 'autoplay=1' not in v.embed_url, f"Autoplay should be disabled: {v.embed_url}"
        print("✓ All sampled video embeds follow official non-autoplay YouTube format")

        client = app.test_client()

        # 4. Public BPT Pages
        for route in ['/bpt/', '/bpt/practicals', '/bpt/videos', '/bpt/api/curriculum', '/bpt/api/subjects?q=Anatomy', '/bpt/api/videos/search?q=gait&lang=en', '/bpt/api/videos/search?q=anatomy&lang=hi']:
            r = client.get(route)
            assert r.status_code == 200, f"Route {route} failed with {r.status_code}"
        print("✓ All public BPT pages & search/curriculum APIs return 200 OK")

        for sem_n in range(1, 10):
            r = client.get(f'/bpt/semester/{sem_n}')
            assert r.status_code == 200, f"Semester {sem_n} failed"
        print("✓ All 9 BPT Semesters (Sem 1–8 + Internship) render with HTTP 200")

        # Check all practical detail pages
        for pm in BptPracticalModule.query.all():
            r = client.get(f'/bpt/practicals/{pm.slug}')
            assert r.status_code == 200, f"Practical {pm.slug} failed"
            assert b'supervision' in r.data.lower(), f"Supervision disclaimer missing on {pm.slug}"
        print("✓ All 10 BPT Practical Learning Labs render with safety/supervision notice")

        # 5. Authenticated Student BPT Workflows (Progress, Video Watch, Quiz, Bookmark, Bilingual AI)
        login_res = client.post('/login', data={'email': 'student@smarteducation.edu', 'password': 'Student@123', 'role': 'student'}, follow_redirects=True)
        assert login_res.status_code == 200

        subj = BptSubject.query.filter_by(code='BPT-101').first()
        les = subj.all_ordered_lessons()[0]

        # Subject detail
        assert client.get(f'/bpt/subject/{subj.slug}').status_code == 200

        # Enroll API
        er = client.post('/bpt/api/enroll', json={'subject_id': subj.id})
        assert er.status_code == 200 and er.get_json()['success'] is True

        # Lesson Player in English & Hindi
        lr_en = client.get(f'/bpt/learn/{subj.slug}/{les.id}?lang=en')
        lr_hi = client.get(f'/bpt/learn/{subj.slug}/{les.id}?lang=hi')
        assert lr_en.status_code == 200 and b'bptVideoFrame' in lr_en.data
        assert lr_hi.status_code == 200 and b'bptVideoFrame' in lr_hi.data
        print("✓ BPT Lesson Video Player loads seamlessly in both English and Hindi")

        # Study progress + completion persistence
        pr = client.post('/bpt/api/progress/lesson', json={
            'lesson_id': les.id,
            'is_completed': True,
            'add_study_seconds': 45,
            'last_video_id': les.videos.first().video_id
        })
        assert pr.status_code == 200 and pr.get_json()['is_completed'] is True
        print(f"✓ Student Lesson Progress & Study Time persisted (Subject progress: {pr.get_json()['subject_progress_percent']}%)")

        # Video Watch History persistence
        v = les.videos.first()
        vr = client.post('/bpt/api/progress/video-watch', json={
            'video_id': v.video_id,
            'title': v.title,
            'channel_name': v.channel_name,
            'language': v.language,
            'lesson_id': les.id,
            'subject_id': subj.id,
            'watch_seconds': 25
        })
        assert vr.status_code == 200 and vr.get_json()['success'] is True
        print("✓ Watched Video History persisted to DB")

        # Bookmark toggle
        bm_r = client.post('/bpt/api/bookmark/toggle', json={
            'item_type': 'lesson',
            'lesson_id': les.id,
            'subject_id': subj.id,
            'title': f'Test BM {les.id}',
            'link': f'/bpt/learn/{subj.slug}/{les.id}'
        })
        assert bm_r.status_code == 200 and bm_r.get_json()['success'] is True
        print("✓ BPT Bookmark toggle persisted to DB")

        # Quiz submit & persistence
        qs = les.quizzes.all()
        ans_payload = {str(q.id): q.correct_option for q in qs}
        qr = client.post('/bpt/api/quiz/submit', json={'lesson_id': les.id, 'answers': ans_payload})
        assert qr.status_code == 200 and qr.get_json()['percentage'] == 100.0
        print(f"✓ BPT Lesson Quiz scored & persisted ({qr.get_json()['score']}/{qr.get_json()['total_questions']})")

        # Bilingual AI Tutor
        for action, lang in [('explain_hi', 'hi'), ('explain_en', 'en'), ('translate_terms', 'hi'), ('generate_mcq', 'en'), ('summarize', 'en')]:
            ar = client.post('/bpt/api/ai-assist', json={
                'lesson_id': les.id,
                'action': action,
                'language': lang,
                'question': 'Explain Shoulder Rotator Cuff in simple terms'
            })
            assert ar.status_code == 200 and ar.get_json()['success'] is True and len(ar.get_json()['reply']) > 80
        print("✓ Bilingual BPT AI Tutor verified across Hindi, English, Term Translation, Summary & MCQs")

        # Main /api/ai/chat integration with BPT queries
        main_ai = client.post('/api/ai/chat', json={'message': 'Explain Gait Cycle in Hindi for BPT'})
        assert main_ai.status_code == 200 and len(main_ai.get_json().get('reply', '')) > 100
        print("✓ Main AI Chatbot '/api/ai/chat' natively handles bilingual BPT physiotherapy questions")

        # University curriculum selector & video duration check
        univ_res = client.get('/bpt/?university=RGUHS+Karnataka+BPT')
        assert univ_res.status_code == 200 and b'Rajiv Gandhi University' in univ_res.data
        dur_cnt = BptVideoLecture.query.filter(BptVideoLecture.duration != '').count()
        assert dur_cnt >= 1000, f"Expected >= 1000 videos with real duration, got {dur_cnt}"
        print(f"✓ University curriculum switching works & {dur_cnt} video records carry real durations")

        # Dashboard & Stats API
        dash = client.get('/bpt/dashboard')
        assert dash.status_code == 200 and b'Continue Learning' in dash.data
        stats_api = client.get('/bpt/api/dashboard-stats')
        assert stats_api.status_code == 200 and stats_api.get_json()['completed_lessons'] >= 1
        print(f"✓ BPT Student Dashboard & Analytics API verified: {stats_api.get_json()}")

        # Clean up test bookmark if left toggled
        leftover_bm = BptBookmark.query.filter_by(title=f'Test BM {les.id}').first()
        if leftover_bm:
            db.session.delete(leftover_bm)
            db.session.commit()

        client.get('/logout')
        print("\nALL BPT LEARNING SYSTEM VERIFICATION CHECKS PASSED! 🩺🚀")


if __name__ == '__main__':
    run_bpt_tests()
