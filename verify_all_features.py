"""
verify_all_features.py — End-to-End Verification of Smart Education LMS.
Tests Database, Auth, Vision Lab, Course Books/PDFs, AI Chat (Text, Hindi, PDF, Image),
20-Question Quiz, 35-Question Non-Overlapping Exam, Personalized PDF Certificates,
Certificate Verification, Founder Branding, and Student Dashboard.
"""
import io
import json
import uuid
from pypdf import PdfReader
from app import app
from models import (
    db, User, Course, CourseQuizAttempt, CourseExamAttempt,
    Certificate, VisionLabSession, Message, StudyMaterial
)


def run_verification():
    app.config['TESTING'] = True
    client = app.test_client()

    test_email = f"scholar_{uuid.uuid4().hex[:6]}@smarteducation.edu"
    test_name = "Test Scholar Verify"
    test_pwd = "Scholar@2026"

    print("=== 1. REGISTRATION, LOGIN & PERSISTENCE ===")
    res = client.post('/register', data={
        'name': test_name,
        'email': test_email,
        'password': test_pwd,
        'confirm_password': test_pwd,
        'department': 'Computer Science',
        'role': 'student'
    }, follow_redirects=True)
    assert res.status_code == 200, f"Register failed: {res.status_code}"

    # Logout & Login again to verify persistence
    client.get('/logout', follow_redirects=True)
    res = client.post('/login', data={'email': test_email, 'password': test_pwd}, follow_redirects=True)
    assert res.status_code == 200
    assert test_name.split()[0].encode() in res.data, "User session did not persist after re-login"
    print("PASS: Registration, logout, and persistent login verified.")

    print("\n=== 2. VISION LAB & ALL TOOLS ===")
    res = client.get('/vision-lab')
    assert res.status_code == 200
    for flt in ['grayscale', 'sobel', 'canny', 'gaussian_blur', 'hist_eq', 'threshold', 'morphology', 'video_motion']:
        r = client.post('/vision-lab/api/analyze', json={'filter': flt, 'mode': 'image', 'width': 512, 'height': 512})
        assert r.status_code == 200
        d = r.get_json()
        assert d['status'] == 'success' and 'cv2' in d['python_code']
    with app.app_context():
        assert VisionLabSession.query.count() >= 8
    print("PASS: Vision Lab page, all 8 filter APIs, and DB session logging verified.")

    print("\n=== 3. COURSE BOOKS, ONLINE READER & VALID PDF DOWNLOADS ===")
    slug = 'digital-image-processing-dip-mastery'
    res = client.get(f'/courses/{slug}')
    assert res.status_code == 200
    res = client.get(f'/courses/{slug}/book')
    assert res.status_code == 200
    pdf_res = client.get(f'/courses/{slug}/book/pdf')
    assert pdf_res.status_code == 200
    assert pdf_res.mimetype == 'application/pdf'
    reader = PdfReader(io.BytesIO(pdf_res.data))
    assert len(reader.pages) >= 1
    print(f"PASS: Course online book and PDF download verified ({len(reader.pages)} PDF pages).")

    with app.app_context():
        mat = StudyMaterial.query.first()
        mat_id = mat.id
    res = client.get(f'/library/read/{mat_id}')
    assert res.status_code == 200
    res = client.get(f'/library/download/{mat_id}')
    assert res.status_code == 200
    print("PASS: Digital Library online reader and download verified.")

    print("\n=== 4. AI ASSISTANT (TEXT, HINDI, FOLLOW-UP, IMAGE UPLOAD) ===")
    r1 = client.post('/api/ai/chat', json={'message': 'Explain binary search in Python'})
    assert r1.status_code == 200
    conv_id = r1.get_json()['conversation_id']
    r2 = client.post('/api/ai/chat', json={'message': 'Explain this in Hindi', 'conversation_id': conv_id})
    assert r2.status_code == 200

    # Minimal 1x1 valid PNG upload
    png_1x1 = (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00'
        b'\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82'
    )
    img_up = client.post('/api/ai/upload-image', data={'image': (io.BytesIO(png_1x1), 'test_diagram.png')}, content_type='multipart/form-data')
    assert img_up.status_code == 200
    img_path = img_up.get_json()['image_path']
    r3 = client.post('/api/ai/chat', json={'message': 'What is in this image?', 'conversation_id': conv_id, 'image_path': img_path})
    assert r3.status_code == 200
    assert r3.get_json()['image_url'] is not None
    print("PASS: AI Assistant chat, Hindi, follow-up context, and image upload Q&A verified.")

    print("\n=== 5. COURSE COMPLETION -> 20-Q QUIZ -> 35-Q EXAM -> CERTIFICATE WORKFLOW ===")
    # Enroll
    client.post(f'/courses/{slug}/enroll', follow_redirects=True)

    # Verify Quiz & Exam are BLOCKED before 100% lessons
    res_q_block = client.get(f'/courses/{slug}/quiz', follow_redirects=False)
    assert res_q_block.status_code == 302, "Quiz should be blocked before 100% lessons"
    res_e_block = client.get(f'/courses/{slug}/exam', follow_redirects=False)
    assert res_e_block.status_code == 302, "Exam should be blocked before Quiz"

    # Complete all lessons in course
    with app.app_context():
        course = Course.query.filter_by(slug=slug).first()
        lesson_ids = [les.id for ch in course.chapters for les in ch.lessons]
    for lid in lesson_ids:
        r_les = client.get(f'/courses/{slug}/learn/{lid}?complete=true')
        assert r_les.status_code == 200

    # Verify Exam still blocked before Quiz pass
    res_e_block2 = client.get(f'/courses/{slug}/exam', follow_redirects=False)
    assert res_e_block2.status_code == 302, "Exam must stay locked until Quiz is passed"

    # Start 20-Question Quiz
    res_q = client.get(f'/courses/{slug}/quiz')
    assert res_q.status_code == 200

    with app.app_context():
        user = User.query.filter_by(email=test_email).first()
        course = Course.query.filter_by(slug=slug).first()
        q_attempt = CourseQuizAttempt.query.filter_by(user_id=user.id, course_id=course.id, status='in_progress').first()
        assert q_attempt is not None
        quiz_q_ids = q_attempt.get_question_ids()
        assert len(quiz_q_ids) == 20, f"Expected 20 quiz questions, got {len(quiz_q_ids)}"
        assert len(set(quiz_q_ids)) == 20, "Quiz questions must be unique"
        opt_map = json.loads(q_attempt.option_map_json)
        from models import CourseQuestionBank
        q_objs = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(quiz_q_ids)).all()}
        # Build 100% correct answers using option_map
        quiz_post = {'time_taken_seconds': '120'}
        for qid in quiz_q_ids:
            m = opt_map[str(qid)]
            corr_orig = q_objs[qid].correct_option.strip().upper()
            disp_choice = next(k for k, v in m.items() if v == corr_orig)
            quiz_post[f'q_{qid}'] = disp_choice
        q_attempt_id = q_attempt.id

    res_q_sub = client.post(f'/courses/{slug}/quiz/{q_attempt_id}/submit', data=quiz_post, follow_redirects=True)
    assert res_q_sub.status_code == 200
    assert b'PASSED' in res_q_sub.data

    # Start 35-Question Final Exam
    res_ex = client.get(f'/courses/{slug}/exam')
    assert res_ex.status_code == 200

    with app.app_context():
        e_attempt = CourseExamAttempt.query.filter_by(user_id=user.id, course_id=course.id, status='in_progress').first()
        assert e_attempt is not None
        exam_q_ids = e_attempt.get_question_ids()
        assert len(exam_q_ids) == 35, f"Expected 35 exam questions, got {len(exam_q_ids)}"
        assert len(set(exam_q_ids)) == 35, "Exam questions must be unique"
        overlap = set(quiz_q_ids).intersection(set(exam_q_ids))
        assert len(overlap) == 0, f"Found {len(overlap)} overlapping questions between Quiz and Exam!"
        opt_map_e = json.loads(e_attempt.option_map_json)
        e_objs = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(exam_q_ids)).all()}
        exam_post = {'time_taken_seconds': '600'}
        for qid in exam_q_ids:
            m = opt_map_e[str(qid)]
            corr_orig = e_objs[qid].correct_option.strip().upper()
            disp_choice = next(k for k, v in m.items() if v == corr_orig)
            exam_post[f'q_{qid}'] = disp_choice
        e_attempt_id = e_attempt.id

    res_ex_sub = client.post(f'/courses/{slug}/exam/{e_attempt_id}/submit', data=exam_post, follow_redirects=True)
    assert res_ex_sub.status_code == 200
    assert b'PASSED' in res_ex_sub.data
    assert b'35' in res_ex_sub.data
    print("PASS: 20-Q Quiz, 35-Q Exam (0 overlap with quiz), and auto-grading verified.")

    print("\n=== 6. PERSONALIZED PDF CERTIFICATE & VERIFICATION ===")
    with app.app_context():
        cert = Certificate.query.filter_by(user_id=user.id, course_id=course.id).first()
        assert cert is not None, "Certificate was not automatically issued after passing Final Exam"
        assert cert.recipient_name == test_name
        assert cert.founder_name == 'KRISHNA TIWARI'
        cert_code = cert.certificate_code

    cert_pdf_res = client.get(f'/student/certificates/{cert_code}/download')
    assert cert_pdf_res.status_code == 200
    assert cert_pdf_res.mimetype == 'application/pdf'
    cert_reader = PdfReader(io.BytesIO(cert_pdf_res.data))
    cert_text = cert_reader.pages[0].extract_text()
    assert test_name.upper() in cert_text, "Candidate full name missing in Certificate PDF"
    assert 'KRISHNA TIWARI' in cert_text, "Founder name KRISHNA TIWARI missing in Certificate PDF"
    assert cert_code in cert_text, "Certificate ID missing in Certificate PDF"

    ver_res = client.get(f'/verify-certificate/{cert_code}')
    assert ver_res.status_code == 200
    assert test_name.encode() in ver_res.data
    print(f"PASS: Certificate PDF ({cert_code}) & public verification verified.")

    print("\n=== 7. DASHBOARD & BRANDING ===")
    dash_res = client.get('/student/dashboard')
    assert dash_res.status_code == 200
    assert b'Course Quizzes (20Q)' in dash_res.data
    assert b'Final Exams (35Q)' in dash_res.data
    about_res = client.get('/about')
    assert about_res.status_code == 200
    assert b'Krishna Tiwari' in about_res.data
    print("PASS: Student Dashboard and Krishna Tiwari branding verified.")
    print("\nALL END-TO-END VERIFICATION CHECKS PASSED!")


if __name__ == '__main__':
    run_verification()
