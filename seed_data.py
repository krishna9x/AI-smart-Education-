from datetime import datetime, date, timedelta, timezone
from app import app
from models import db, User, Course, Chapter, Lesson, Enrollment, LessonProgress, StudyMaterial, Exam, Question, Assignment, Submission, Attendance, Announcement, Notification

def seed():
    with app.app_context():
        # Clear existing tables
        db.create_all()
        
        # Check if already seeded
        if User.query.filter_by(email='admin@smarteducation.edu').first():
            print("Database already contains seed data.")
            return

        print("Seeding Smart Education LMS database with realistic B.Tech CSE data...")

        # 1. Users (Admin, Teachers, Students)
        admin = User(
            name='Prof. R. K. Sharma',
            email='admin@smarteducation.edu',
            role='admin',
            department='Computer Science & Engineering',
            bio='Dean of Academic Affairs & Systems Administrator. 20+ years of research in distributed computing.'
        )
        admin.set_password('Admin@123')
        db.session.add(admin)

        teacher1 = User(
            name='Dr. Ananya Verma',
            email='teacher@smarteducation.edu',
            role='teacher',
            department='Computer Science & Engineering',
            bio='Associate Professor in Computer Science. Specializes in Algorithms, Data Structures, and Database Systems.'
        )
        teacher1.set_password('Teacher@123')
        db.session.add(teacher1)

        teacher2 = User(
            name='Prof. Vikramaditya Sen',
            email='vikram@smarteducation.edu',
            role='teacher',
            department='Artificial Intelligence & Data Science',
            bio='Assistant Professor in AI/ML and Operating Systems.'
        )
        teacher2.set_password('Teacher@123')
        db.session.add(teacher2)

        student1 = User(
            name='Aryan Mehta',
            email='student@smarteducation.edu',
            role='student',
            enrollment_number='0101CS221045',
            department='Computer Science & Engineering',
            streak_days=7,
            bio='Final Year B.Tech CSE student passionate about Full-Stack Systems, AI, and competitive programming.'
        )
        student1.set_password('Student@123')
        db.session.add(student1)

        student2 = User(
            name='Priya Sharma',
            email='priya@smarteducation.edu',
            role='student',
            enrollment_number='0101CS221088',
            department='Computer Science & Engineering',
            streak_days=12,
            bio='B.Tech CSE student preparing for technical placements.'
        )
        student2.set_password('Student@123')
        db.session.add(student2)

        student3 = User(
            name='Rohan Patel',
            email='rohan@smarteducation.edu',
            role='student',
            enrollment_number='0101CS221102',
            department='Information Technology',
            streak_days=4,
            bio='IT undergrad exploring Cloud Computing and DevOps.'
        )
        student3.set_password('Student@123')
        db.session.add(student3)

        db.session.commit()

        # 2. Courses
        c1 = Course(
            title='Data Structures & Algorithms Masterclass',
            slug='dsa-masterclass',
            description='Master fundamental and advanced data structures and algorithms including Arrays, Linked Lists, Trees, Graphs, Sorting, Dynamic Programming, and System Design patterns in C++ and Python.',
            category='Computer Science',
            level='Intermediate',
            duration_hours=45,
            instructor_id=teacher1.id,
            is_published=True
        )

        c2 = Course(
            title='Full-Stack Modern Web Engineering',
            slug='full-stack-web-engineering',
            description='From responsive frontend design using modern HTML5, CSS3, and JavaScript to robust backend APIs with Python Flask, REST architecture, and database integrations.',
            category='Web Development',
            level='Beginner',
            duration_hours=38,
            instructor_id=teacher1.id,
            is_published=True
        )

        c3 = Course(
            title='Operating Systems & Systems Programming',
            slug='operating-systems',
            description='Comprehensive understanding of CPU scheduling, memory management, virtual memory, paging, concurrency, deadlocks, and Linux kernel fundamentals.',
            category='Computer Science',
            level='Intermediate',
            duration_hours=32,
            instructor_id=teacher2.id,
            is_published=True
        )

        c4 = Course(
            title='Database Management Systems & SQL',
            slug='dbms-sql-mastery',
            description='Relational model, relational algebra, SQL queries, normalization (1NF, 2NF, 3NF, BCNF), indexing, transaction management, ACID properties, and query optimization.',
            category='Database Systems',
            level='Beginner',
            duration_hours=28,
            instructor_id=teacher1.id,
            is_published=True
        )

        c5 = Course(
            title='Artificial Intelligence & Machine Learning',
            slug='ai-machine-learning-fundamentals',
            description='Practical guide to Supervised Learning, Unsupervised Learning, Neural Networks, Natural Language Processing, Retrieval-Augmented Generation (RAG), and LLM Prompt Engineering.',
            category='Artificial Intelligence',
            level='Advanced',
            duration_hours=50,
            instructor_id=teacher2.id,
            is_published=True
        )

        db.session.add_all([c1, c2, c3, c4, c5])
        db.session.commit()

        # 3. Chapters & Lessons for Course 1 (DSA)
        ch1 = Chapter(course_id=c1.id, title='Module 1: Complexity Analysis & Linked Data Structures', order_num=1)
        ch2 = Chapter(course_id=c1.id, title='Module 2: Non-Linear Data Structures: Trees & Graphs', order_num=2)
        ch3 = Chapter(course_id=c1.id, title='Module 3: Dynamic Programming & Greedy Algorithms', order_num=3)
        db.session.add_all([ch1, ch2, ch3])
        db.session.commit()

        l1 = Lesson(
            chapter_id=ch1.id,
            title='Asymptotic Notations: Big-O, Omega, and Theta',
            video_url='https://www.youtube.com/embed/D6xkbGLQesk',
            content='''### Asymptotic Analysis in Algorithms
Asymptotic notations are mathematical tools to describe the running time of an algorithm in terms of the input size $n$.
- **Big-O ($O$):** Upper bound, represents the worst-case scenario.
- **Omega ($\\Omega$):** Lower bound, represents the best-case scenario.
- **Theta ($\\Theta$):** Tight bound, bounds both from above and below.

#### Key Takeaway:
Always measure worst-case $O(f(n))$ to ensure your system behaves predictably under heavy load.''',
            duration_mins=25,
            order_num=1
        )

        l2 = Lesson(
            chapter_id=ch1.id,
            title='Singly and Doubly Linked Lists Implementation',
            video_url='https://www.youtube.com/embed/njTh_OwMljA',
            content='''### Linked List Structures
A linked list is a linear collection of data elements where order is not given by their physical placement in memory. Instead, each element points to the next.

#### Advantages:
1. Dynamic size allocation.
2. Efficient insertion and deletion $O(1)$ at known pointer.
3. No memory wastage from oversized arrays.''',
            duration_mins=30,
            order_num=2
        )

        l3 = Lesson(
            chapter_id=ch2.id,
            title='Binary Search Trees (BST) & Balanced AVL Trees',
            video_url='https://www.youtube.com/embed/pYT9F8_LFTM',
            content='''### Binary Search Trees
A binary tree where the left child is strictly smaller and the right child is strictly greater than the parent node.
- Search Time: $O(\\log n)$ average, $O(n)$ worst-case.
- Inorder traversal yields elements in sorted ascending order.''',
            duration_mins=35,
            order_num=1
        )

        l4 = Lesson(
            chapter_id=ch3.id,
            title='Dynamic Programming: 0/1 Knapsack & Memoization',
            video_url='https://www.youtube.com/embed/8LusJS5-AGo',
            content='''### Dynamic Programming Fundamentals
Dynamic Programming (DP) solves complex problems by breaking them down into simpler subproblems and storing the results of subproblems to avoid repeated work.
- **Optimal Substructure:** Optimal solution contains optimal solutions to subproblems.
- **Overlapping Subproblems:** Subproblems are reused multiple times.''',
            duration_mins=40,
            order_num=1
        )

        db.session.add_all([l1, l2, l3, l4])

        # Lessons for Web Development
        ch_web = Chapter(course_id=c2.id, title='Module 1: Modern HTML5, Responsive CSS & Design Systems', order_num=1)
        db.session.add(ch_web)
        db.session.commit()

        l_web1 = Lesson(
            chapter_id=ch_web.id,
            title='Building High-Conversion Landing Pages with Flexbox and CSS Grid',
            video_url='https://www.youtube.com/embed/1Rs2ND1ryYc',
            content='''### Modern Responsive CSS Architectures
Learn how to use CSS Grid for two-dimensional page layouts and CSS Flexbox for one-dimensional component alignments. Ensure mobile-first media queries for seamless responsiveness across all screen breakpoints.''',
            duration_mins=20,
            order_num=1
        )
        db.session.add(l_web1)
        db.session.commit()

        # 4. Enrollments & Lesson Progress for student Aryan
        enr1 = Enrollment(user_id=student1.id, course_id=c1.id, progress_percent=50.0)
        enr2 = Enrollment(user_id=student1.id, course_id=c2.id, progress_percent=100.0, is_completed=True)
        enr3 = Enrollment(user_id=student1.id, course_id=c3.id, progress_percent=25.0)
        db.session.add_all([enr1, enr2, enr3])
        db.session.commit()

        lp1 = LessonProgress(user_id=student1.id, lesson_id=l1.id, course_id=c1.id, is_completed=True)
        lp2 = LessonProgress(user_id=student1.id, lesson_id=l2.id, course_id=c1.id, is_completed=True)
        lp_web = LessonProgress(user_id=student1.id, lesson_id=l_web1.id, course_id=c2.id, is_completed=True)
        db.session.add_all([lp1, lp2, lp_web])

        # 5. Study Materials (Digital Library)
        m1 = StudyMaterial(
            title='DSA Complete Hand-Written Revision Notes',
            subject='Data Structures & Algorithms',
            category='notes',
            description='Complete revision notes covering Arrays, Linked Lists, Stacks, Queues, Binary Trees, Graphs, Sorting algorithms, and Time Complexity cheat sheet.',
            file_path='dsa_complete_notes.txt',
            file_size_kb=1420,
            uploaded_by=teacher1.id,
            downloads_count=184
        )

        m2 = StudyMaterial(
            title='Operating Systems Previous Year Questions (2020-2025)',
            subject='Operating Systems',
            category='pyq',
            description='Compiled university end-term examination papers with complete solved answers for Deadlocks, Memory Paging, Scheduling, and Semaphores.',
            file_path='os_pyq_solved_papers.txt',
            file_size_kb=2310,
            uploaded_by=teacher2.id,
            downloads_count=295
        )

        m3 = StudyMaterial(
            title='DBMS Normalization & SQL Queries Cheat Sheet',
            subject='Database Management Systems',
            category='cheat_sheet',
            description='Quick reference guide for 1NF, 2NF, 3NF, BCNF decomposition rules, Relational Algebra, and complex SQL joins.',
            file_path='dbms_normalization_cheatsheet.txt',
            file_size_kb=880,
            uploaded_by=teacher1.id,
            downloads_count=412
        )

        m4 = StudyMaterial(
            title='Computer Networks Gate & University Important Questions',
            subject='Computer Networks',
            category='questions',
            description='Top 100 most frequent examination questions covering OSI Model, TCP/IP, Subnetting, Routing algorithms, and DNS.',
            file_path='computer_networks_top100_questions.txt',
            file_size_kb=1750,
            uploaded_by=teacher1.id,
            downloads_count=138
        )

        m5 = StudyMaterial(
            title='Artificial Intelligence & Neural Networks Core Guide',
            subject='Artificial Intelligence',
            category='notes',
            description='Comprehensive notes on Search algorithms (A*, BFS, DFS), Backpropagation in Neural Networks, Transformers, and LLM foundations.',
            file_path='ai_neural_networks_guide.txt',
            file_size_kb=3100,
            uploaded_by=teacher2.id,
            downloads_count=215
        )

        db.session.add_all([m1, m2, m3, m4, m5])

        # 6. Online Examinations & Questions
        ex1 = Exam(
            title='Data Structures & Algorithms Mid-Term Examination',
            subject='Data Structures & Algorithms',
            course_id=c1.id,
            total_marks=20,
            passing_marks=8,
            duration_minutes=20,
            instructions='1. This test contains 4 multiple-choice questions.\n2. Each question carries 5 marks.\n3. Timer will count down continuously.\n4. Click "Submit Examination" once finished.',
            created_by=teacher1.id,
            is_published=True
        )

        ex2 = Exam(
            title='Operating Systems Concept Evaluation',
            subject='Operating Systems',
            course_id=c3.id,
            total_marks=15,
            passing_marks=6,
            duration_minutes=15,
            instructions='1. Answer all questions carefully.\n2. Unanswered questions receive 0 marks.\n3. Automatic submission triggers when timer reaches 00:00.',
            created_by=teacher2.id,
            is_published=True
        )

        db.session.add_all([ex1, ex2])
        db.session.commit()

        # Questions for Exam 1 (DSA)
        q1 = Question(
            exam_id=ex1.id,
            question_text='What is the worst-case time complexity of searching for an element in an un-balanced Binary Search Tree (BST)?',
            option_a='O(1)',
            option_b='O(log n)',
            option_c='O(n)',
            option_d='O(n log n)',
            correct_option='C',
            explanation='In the worst-case, an un-balanced BST degrades into a skewed linked list where all elements are arranged on one side, requiring O(n) traversals.',
            marks=5
        )

        q2 = Question(
            exam_id=ex1.id,
            question_text='Which data structure is primarily utilized for implementing Breadth-First Search (BFS) traversal of a graph?',
            option_a='Stack',
            option_b='Queue',
            option_c='Priority Queue',
            option_d='Binary Heap',
            correct_option='B',
            explanation='BFS explores neighbor nodes layer-by-layer in First-In-First-Out (FIFO) sequence, which is inherently provided by a Queue data structure.',
            marks=5
        )

        q3 = Question(
            exam_id=ex1.id,
            question_text='Which of the following sorting algorithms offers an optimal worst-case time complexity of O(n log n) and is stable?',
            option_a='Quick Sort',
            option_b='Heap Sort',
            option_c='Merge Sort',
            option_d='Selection Sort',
            correct_option='C',
            explanation='Merge Sort consistently performs at O(n log n) across best, average, and worst cases, and preserves the relative order of equal keys (stable).',
            marks=5
        )

        q4 = Question(
            exam_id=ex1.id,
            question_text='What is the minimum number of stacks required to simulate a FIFO Queue efficiently?',
            option_a='1',
            option_b='2',
            option_c='3',
            option_d='4',
            correct_option='B',
            explanation='Two stacks are required: one for enqueue operations and a second to invert the order for dequeue operations.',
            marks=5
        )

        # Questions for Exam 2 (OS)
        q5 = Question(
            exam_id=ex2.id,
            question_text='Which of the following is NOT one of the 4 necessary Coffman conditions for a Deadlock?',
            option_a='Mutual Exclusion',
            option_b='Hold and Wait',
            option_c='Circular Wait',
            option_d='Voluntary Preemption',
            correct_option='D',
            explanation='The Coffman condition is "No Preemption" (resources cannot be preempted forcibly). Allowing voluntary preemption prevents deadlocks.',
            marks=5
        )

        q6 = Question(
            exam_id=ex2.id,
            question_text='Belady’s Anomaly occurs in which page replacement algorithm where increasing page frames leads to more page faults?',
            option_a='Optimal Page Replacement',
            option_b='Least Recently Used (LRU)',
            option_c='First-In-First-Out (FIFO)',
            option_d='Least Frequently Used (LFU)',
            correct_option='C',
            explanation='Belady’s Anomaly is a known flaw in the FIFO page replacement algorithm where allocating additional frames can paradoxically cause more page faults.',
            marks=5
        )

        q7 = Question(
            exam_id=ex2.id,
            question_text='Which scheduling algorithm is non-preemptive and selects the process with the shortest execution burst?',
            option_a='Round Robin (RR)',
            option_b='Shortest Job First (SJF)',
            option_c='Shortest Remaining Time First (SRTF)',
            option_d='Multi-level Feedback Queue',
            correct_option='B',
            explanation='Non-preemptive Shortest Job First (SJF) selects the waiting job with the minimum estimated CPU burst time and executes it to completion.',
            marks=5
        )

        db.session.add_all([q1, q2, q3, q4, q5, q6, q7])

        # 7. Assignments
        due1 = datetime.now(timezone.utc) + timedelta(days=5)
        due2 = datetime.now(timezone.utc) + timedelta(days=12)

        a1 = Assignment(
            course_id=c1.id,
            title='Lab Assignment 1: Dijkstra Shortest Path Algorithm',
            description='Implement Dijkstra’s Algorithm using an adjacency list representation and a Min-Heap / Priority Queue in C++ or Python. Provide time complexity breakdown and test with a minimum 6-node weighted graph.',
            max_marks=50,
            due_date=due1,
            created_by=teacher1.id
        )

        a2 = Assignment(
            course_id=c4.id,
            title='Project Milestone: University Portal Relational Database Schema',
            description='Design an Entity-Relationship (ER) diagram for a University Management System. Convert the ER diagram into relational tables normalized up to Boyce-Codd Normal Form (BCNF). Submit SQL DDL scripts and sample queries.',
            max_marks=100,
            due_date=due2,
            created_by=teacher1.id
        )

        db.session.add_all([a1, a2])
        db.session.commit()

        # Aryan submitted Assignment 1
        sub1 = Submission(
            assignment_id=a1.id,
            student_id=student1.id,
            submission_text='''### Solution: Dijkstra Algorithm in Python
```python
import heapq

def dijkstra(graph, start):
    distances = {node: float('infinity') for node in graph}
    distances[start] = 0
    pq = [(0, start)]
    
    while pq:
        curr_dist, curr_node = heapq.heappop(pq)
        if curr_dist > distances[curr_node]:
            continue
        for neighbor, weight in graph[curr_node]:
            distance = curr_dist + weight
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                heapq.heappush(pq, (distance, neighbor))
    return distances
```
Time Complexity: $O((V + E) \\log V)$ using binary heap.''',
            marks_obtained=48,
            feedback='Excellent implementation Aryan! Time complexity analysis and clean priority queue usage are spot on.',
            status='graded',
            graded_at=datetime.now(timezone.utc)
        )
        db.session.add(sub1)

        # 8. Attendance records for student Aryan
        today = date.today()
        subjects = ['Data Structures & Algorithms', 'Operating Systems', 'Database Management Systems']
        for i in range(14):
            day = today - timedelta(days=i)
            if day.weekday() < 5:  # Monday to Friday
                for subj in subjects:
                    st = 'Present'
                    if (i == 4 and subj == 'Operating Systems') or (i == 9 and subj == 'Database Management Systems'):
                        st = 'Absent'
                    att = Attendance(
                        student_id=student1.id,
                        subject_name=subj,
                        date=day,
                        status=st,
                        marked_by=teacher1.id
                    )
                    db.session.add(att)

        # 9. Campus Announcements
        an1 = Announcement(
            title='Mid-Semester Computer Science Practical Examinations Schedule',
            content='Mid-term laboratory evaluations and coding assessments will commence from next Monday. Please review the syllabus in your course portals and check assigned lab batches.',
            target_role='all',
            posted_by='Prof. R. K. Sharma (Dean)'
        )

        an2 = Announcement(
            title='Smart Education Annual AI Hackathon 2026 Announced!',
            content='Registration is now open for our 36-hour Hackathon on "AI-Powered Learning Systems". Exciting cash prizes, internship opportunities, and certificates for winning teams.',
            target_role='student',
            posted_by='Dr. Ananya Verma'
        )

        db.session.add_all([an1, an2])
        db.session.commit()

        print("Smart Education LMS database seeded successfully!")

if __name__ == '__main__':
    seed()
