"""
Database Synchronization & Educational Video Population Script
Ensures all courses (DSA, Web Dev, OS, DBMS, AI/ML) and their lessons
have full syllabus, verified playable educational YouTube videos,
multiple recommendations, and interactive checkpoint quizzes.
"""
from app import app
from models import db, Course, Chapter, Lesson, LessonVideo, LessonQuiz, User
from services.video_service import VideoService

def populate_all_courses_and_videos():
    with app.app_context():
        # Ensure all tables exist in SQLite
        db.create_all()
        print("Synchronizing database tables and educational video lectures...")

        faculty1 = User.query.filter_by(email='teacher@smarteducation.edu').first()
        faculty2 = User.query.filter_by(email='vikram@smarteducation.edu').first() or faculty1

        # Check Course 2 (Web Dev) - add Module 2 & 3 if missing
        c2 = Course.query.filter_by(slug='full-stack-web-engineering').first()
        if c2 and c2.chapters.count() < 2:
            ch_js = Chapter(course_id=c2.id, title='Module 2: Modern JavaScript ES6+, DOM & Async/Await', order_num=2)
            ch_backend = Chapter(course_id=c2.id, title='Module 3: Full-Stack Backend APIs with Python Flask', order_num=3)
            db.session.add_all([ch_js, ch_backend])
            db.session.commit()

            l_js = Lesson(
                chapter_id=ch_js.id,
                title='JavaScript Event Loop, Promises, and Async/Await Mechanics',
                duration_mins=30,
                order_num=1,
                content="""### JavaScript Asynchronous Concurrency
JavaScript operates on a single-threaded event loop architecture with non-blocking I/O operations.

#### Core Asynchronous Concepts:
1. **Call Stack:** Executes synchronous instructions in LIFO order.
2. **Web APIs & Task Queue:** Handles browser timers, DOM events, and fetch requests.
3. **Microtask Queue:** Highest priority queue dedicated to Promise callbacks and MutationObservers.
4. **Event Loop:** Monitors the call stack and transfers pending microtasks once the stack is clear.

#### Engineering Best Practice:
Always handle rejected Promises using `try/catch` blocks within `async/await` functions to prevent uncaught runtime exceptions."""
            )
            l_backend = Lesson(
                chapter_id=ch_backend.id,
                title='RESTful API Architecture & Secure Session Management in Flask',
                duration_mins=35,
                order_num=1,
                content="""### RESTful API Architecture
Building scalable, secure RESTful web services in Python Flask using Blueprint modularization and database ORM abstraction.

#### Principles of REST:
- **Stateless Communication:** Every request contains all necessary context and authentication credentials.
- **Resource Identification:** Predictable URIs identifying domain entities.
- **Uniform Interface:** Standard HTTP verbs (`GET`, `POST`, `PUT`, `DELETE`).
- **Defensive Security:** CSRF protection, input sanitation, and HTTP-only session cookies."""
            )
            db.session.add_all([l_js, l_backend])
            db.session.commit()

        # Check Course 3 (Operating Systems)
        c3 = Course.query.filter_by(slug='operating-systems').first()
        if c3 and c3.chapters.count() == 0:
            ch_os1 = Chapter(course_id=c3.id, title='Module 1: Process Management & CPU Scheduling', order_num=1)
            ch_os2 = Chapter(course_id=c3.id, title='Module 2: Concurrency, Synchronization & Deadlocks', order_num=2)
            ch_os3 = Chapter(course_id=c3.id, title='Module 3: Virtual Memory, Paging & Storage', order_num=3)
            db.session.add_all([ch_os1, ch_os2, ch_os3])
            db.session.commit()

            l_os1 = Lesson(
                chapter_id=ch_os1.id,
                title='Process Lifecycle, PCB, and CPU Scheduling (FCFS, SJF, Round Robin)',
                duration_mins=30,
                order_num=1,
                content="""### Process Control Block & CPU Scheduling
An operating system process represents a program in execution. The kernel tracks every process using a Process Control Block (PCB).

#### Common Scheduling Algorithms:
- **First-Come, First-Served (FCFS):** Simple FIFO queue, prone to the Convoy Effect.
- **Shortest Job First (SJF):** Provably optimal average waiting time; requires burst time estimation.
- **Round Robin (RR):** Preemptive scheduling using fixed time quantum slices for interactive responsiveness."""
            )
            l_os2 = Lesson(
                chapter_id=ch_os2.id,
                title='Deadlocks: Coffman Conditions & Banker’s Algorithm for Avoidance',
                duration_mins=35,
                order_num=1,
                content="""### Deadlock Characterization in Concurrent Systems
A deadlock situation arises when a set of concurrent processes are permanently blocked because each holds a resource while requesting another held by another process.

#### Coffman's 4 Necessary Conditions:
1. Mutual Exclusion
2. Hold and Wait
3. No Preemption
4. Circular Wait

#### Banker's Algorithm:
A deadlock avoidance algorithm that dynamically simulates allocation for predetermined maximum resources to ensure the system never enters an unsafe state."""
            )
            l_os3 = Lesson(
                chapter_id=ch_os3.id,
                title='Virtual Memory: Paging, TLB Translation, and Page Replacement',
                duration_mins=40,
                order_num=1,
                content="""### Virtual Memory & Paging Architecture
Virtual memory provides an illusion of an extremely large, contiguous physical memory space by abstracting physical RAM into discrete pages.

#### Key Memory Hardware Components:
- **Page Table:** Maps virtual page numbers (VPN) to physical frame numbers (PFN).
- **Translation Lookaside Buffer (TLB):** Hardware associative cache for rapid translation.
- **Page Fault Handling:** Triggered when an accessed page is not resident in physical RAM."""
            )
            db.session.add_all([l_os1, l_os2, l_os3])
            db.session.commit()

        # Check Course 4 (DBMS)
        c4 = Course.query.filter_by(slug='dbms-sql-mastery').first()
        if c4 and c4.chapters.count() == 0:
            ch_db1 = Chapter(course_id=c4.id, title='Module 1: Relational Schema Design & Functional Dependencies', order_num=1)
            ch_db2 = Chapter(course_id=c4.id, title='Module 2: Database Normalization (1NF to BCNF)', order_num=2)
            ch_db3 = Chapter(course_id=c4.id, title='Module 3: Transactions, ACID & Concurrency Control', order_num=3)
            db.session.add_all([ch_db1, ch_db2, ch_db3])
            db.session.commit()

            l_db1 = Lesson(
                chapter_id=ch_db1.id,
                title='Relational Algebra, SQL Fundamentals, and Join Operations',
                duration_mins=25,
                order_num=1,
                content=r"""### Relational Algebra & SQL Operations
The mathematical foundation of relational databases relies on relational algebra operations: Select ($\sigma$), Project ($\pi$), Cartesian Product ($\times$), and Joins ($\bowtie$)."""
            )
            l_db2 = Lesson(
                chapter_id=ch_db2.id,
                title='Database Normalization: Decomposing Anomalies into 1NF, 2NF, 3NF & BCNF',
                duration_mins=35,
                order_num=1,
                content="""### Database Normalization Principles
Normalization is the process of organizing attributes in a database to reduce redundancy and eliminate insertion, update, and deletion anomalies.

- **1NF:** Atomic attribute domains (no repeating groups).
- **2NF:** 1NF + no partial functional dependencies on candidate keys.
- **3NF:** 2NF + no transitive functional dependencies.
- **BCNF:** Every determinant functional dependency $X \\rightarrow Y$ must have $X$ as a superkey."""
            )
            l_db3 = Lesson(
                chapter_id=ch_db3.id,
                title='Transaction Management, ACID Guarantees, and Two-Phase Locking (2PL)',
                duration_mins=30,
                order_num=1,
                content="""### Transactions & ACID Guarantees
A database transaction is an atomic unit of program execution that accesses and updates various data items.

- **Atomicity:** All-or-nothing execution.
- **Consistency:** Preserves database invariants.
- **Isolation:** Concurrent transactions execute without mutual interference.
- **Durability:** Committed updates survive system crashes."""
            )
            db.session.add_all([l_db1, l_db2, l_db3])
            db.session.commit()

        # Check Course 5 (AI & ML)
        c5 = Course.query.filter_by(slug='ai-machine-learning-fundamentals').first()
        if c5 and c5.chapters.count() == 0:
            ch_ai1 = Chapter(course_id=c5.id, title='Module 1: Machine Learning Foundations & Supervised Learning', order_num=1)
            ch_ai2 = Chapter(course_id=c5.id, title='Module 2: Deep Learning, Neural Networks & Backpropagation', order_num=2)
            ch_ai3 = Chapter(course_id=c5.id, title='Module 3: Transformers, LLMs & Retrieval-Augmented Generation', order_num=3)
            db.session.add_all([ch_ai1, ch_ai2, ch_ai3])
            db.session.commit()

            l_ai1 = Lesson(
                chapter_id=ch_ai1.id,
                title='Supervised Machine Learning: Cost Functions & Gradient Descent',
                duration_mins=30,
                order_num=1,
                content="""### Supervised Learning & Optimization
Supervised learning algorithms infer a mapping function $f: X \\rightarrow Y$ from labeled training pairs. Optimization is driven by minimizing a loss function via Gradient Descent."""
            )
            l_ai2 = Lesson(
                chapter_id=ch_ai2.id,
                title='Multi-Layer Perceptrons, Activation Functions, and Backpropagation Calculus',
                duration_mins=40,
                order_num=1,
                content="""### Neural Networks & Backpropagation
Artificial neural networks compute hierarchical feature representations across stacked layers. The chain rule of calculus powers backpropagation, propagating gradients backward to adjust synaptic weights."""
            )
            l_ai3 = Lesson(
                chapter_id=ch_ai3.id,
                title='Retrieval-Augmented Generation (RAG) & Vector Embeddings for LLMs',
                duration_mins=35,
                order_num=1,
                content="""### Retrieval-Augmented Generation (RAG) Architecture
RAG combines pre-trained Large Language Models with external semantic knowledge bases to provide grounded, citation-backed answers without costly model retraining."""
            )
            db.session.add_all([l_ai1, l_ai2, l_ai3])
            db.session.commit()

        # Now attach verified educational videos and quizzes to EVERY lesson in the database
        all_lessons = Lesson.query.all()
        print(f"Attaching verified educational videos and checkpoint quizzes to {len(all_lessons)} lessons...")

        for les in all_lessons:
            # 1. Attach verified videos if missing
            course_title = les.chapter.course.title if les.chapter and les.chapter.course else ''
            chapter_title = les.chapter.title if les.chapter else ''
            videos = VideoService.attach_videos_to_lesson(les, course_title, chapter_title, commit=False)
            print(f"  ✓ Lesson '{les.title[:35]}...' -> {len(videos)} verified videos attached")

            # 2. Attach quizzes if missing
            if les.quizzes.count() == 0:
                q1 = LessonQuiz(
                    lesson_id=les.id,
                    question=f"What is the foundational engineering principle demonstrated in {les.title}?",
                    option_a="Modular design, correctness verification, and bounded complexity",
                    option_b="Disabling hardware interrupts during runtime",
                    option_c="Using global mutable state across all functions",
                    option_d="Hardcoding memory addresses directly in application logic",
                    correct_option="A",
                    explanation="Modular architecture and asymptotic analysis ensure software systems remain reliable and maintainable at scale.",
                    order_num=1
                )
                q2 = LessonQuiz(
                    lesson_id=les.id,
                    question="How should system engineers validate algorithmic correctness before production release?",
                    option_a="Via structured unit testing, invariant verification, and edge-case fuzzing",
                    option_b="By deploying directly to production without staging",
                    option_c="By removing logging and monitoring tools",
                    option_d="By running only on local development machines",
                    correct_option="A",
                    explanation="Rigorous software verification requires automated unit tests, invariant checks, and edge-case boundary testing.",
                    order_num=2
                )
                db.session.add_all([q1, q2])

        db.session.commit()
        print("\nALL COURSES, LESSONS, VERIFIED VIDEOS & QUIZZES FULLY SYNCHRONIZED! 🚀")

if __name__ == '__main__':
    populate_all_courses_and_videos()
