from app import app
from models import db, User, Course, Exam, StudyMaterial, Assignment
from services.ai_service import AIService
from services.rag_service import RAGService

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

        # Test About, Contact, FAQ, Search
        for route in ['/about', '/contact', '/faq', '/privacy', '/terms', '/search?q=algorithms']:
            res = client.get(route)
            assert res.status_code == 200, f"Route {route} failed with {res.status_code}"
            print(f"✓ Route '{route}' loads with status 200")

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

        print("\nALL BACKEND & SYSTEM CHECKS PASSED PERFECTLY! 🚀")

if __name__ == '__main__':
    run_tests()
