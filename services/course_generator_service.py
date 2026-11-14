import os
import re
import json
import logging
from datetime import datetime, timezone
from config import Config
from models import db, Course, Chapter, Lesson, LessonQuiz, Enrollment, User
from services.video_service import VideoService

logger = logging.getLogger(__name__)

class CourseGeneratorService:
    """
    Automated AI Course & Curriculum Architecture Engine.
    Generates comprehensive B.Tech curriculum modules, lecture notes, practical code examples,
    checkpoint quizzes, and automatically attaches verified, playable educational videos.
    """

    @classmethod
    def generate_slug(cls, title):
        slug = re.sub(r'[^a-zA-Z0-9\s-]', '', title.lower()).strip()
        slug = re.sub(r'[\s-]+', '-', slug)
        base_slug = slug
        count = 1
        while Course.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{count}"
            count += 1
        return slug

    @classmethod
    def generate_ai_course(cls, topic, student_user=None, instructor_id=None):
        """
        Creates an end-to-end course on `topic` with modules, lessons, notes, practical examples,
        interactive checkpoint quizzes, and verified playable YouTube educational videos.
        """
        clean_topic = topic.strip()
        if not clean_topic:
            clean_topic = "Advanced Computer Science Engineering"

        # Determine instructor
        if not instructor_id:
            faculty = User.query.filter_by(role='teacher').first()
            instructor_id = faculty.id if faculty else 1

        # Generate curriculum structure (OpenAI API with Knowledge Engine fallback)
        course_data = cls._fetch_or_synthesize_curriculum(clean_topic)

        # 1. Create Course
        slug = cls.generate_slug(course_data['title'])
        course = Course(
            title=course_data['title'],
            slug=slug,
            description=course_data['description'],
            category=course_data.get('category', 'Computer Science'),
            level=course_data.get('level', 'Intermediate'),
            duration_hours=course_data.get('duration_hours', 30),
            instructor_id=instructor_id,
            is_published=True
        )
        db.session.add(course)
        db.session.flush()

        # 2. Create Chapters & Lessons
        for ch_idx, ch_data in enumerate(course_data.get('chapters', [])):
            chapter = Chapter(
                course_id=course.id,
                title=ch_data.get('title', f"Module {ch_idx+1}: Core Principles"),
                order_num=ch_idx + 1
            )
            db.session.add(chapter)
            db.session.flush()

            for les_idx, les_data in enumerate(ch_data.get('lessons', [])):
                # Prepare lecture content with notes & practical code example
                raw_notes = les_data.get('content', '')
                practical_code = les_data.get('practical_example', '')
                
                full_content = f"{raw_notes}\n\n"
                if practical_code:
                    full_content += f"### 💻 Practical Implementation & Engineering Walkthrough\n```python\n{practical_code}\n```\n\n"
                    full_content += "> **Key Engineering Insight:** Analyze edge cases, ensure bounded time/space complexity, and follow clean coding standards."

                lesson = Lesson(
                    chapter_id=chapter.id,
                    title=les_data.get('title', f"Lesson {les_idx+1}"),
                    duration_mins=les_data.get('duration_mins', 20),
                    content=full_content,
                    order_num=les_idx + 1
                )
                db.session.add(lesson)
                db.session.flush()

                # 3. Attach Quizzes
                quizzes_data = les_data.get('quizzes', [])
                if not quizzes_data:
                    # Default checkpoint questions if none supplied
                    quizzes_data = [
                        {
                            'question': f"What is the primary architectural objective of {lesson.title}?",
                            'option_a': 'Maximizing asymptotic computational complexity',
                            'option_b': 'Ensuring deterministic, reliable, and scalable system execution',
                            'option_c': 'Bypassing memory allocation and processor registers',
                            'option_d': 'Eliminating operating system abstraction barriers',
                            'correct_option': 'B',
                            'explanation': f"The foundation of {lesson.title} centers on predictable performance, resource isolation, and scalability."
                        },
                        {
                            'question': f"In real-world deployment, how should edge cases in {clean_topic} be handled?",
                            'option_a': 'Through structured error handling and boundary validation',
                            'option_b': 'By ignoring memory leaks during peak traffic',
                            'option_c': 'By disabling CPU context switching',
                            'option_d': 'By omitting unit testing and invariant verification',
                            'correct_option': 'A',
                            'explanation': 'Production engineering requires resilient defensive programming, input validation, and bounded invariants.'
                        }
                    ]

                for q_idx, q in enumerate(quizzes_data):
                    lq = LessonQuiz(
                        lesson_id=lesson.id,
                        question=q.get('question', ''),
                        option_a=q.get('option_a', 'Option A'),
                        option_b=q.get('option_b', 'Option B'),
                        option_c=q.get('option_c', 'Option C'),
                        option_d=q.get('option_d', 'Option D'),
                        correct_option=q.get('correct_option', 'A').strip().upper()[:1],
                        explanation=q.get('explanation', 'Review the lecture notes above for conceptual clarity.'),
                        order_num=q_idx + 1
                    )
                    db.session.add(lq)

                # 4. Find & Attach Verified Educational Videos
                VideoService.attach_videos_to_lesson(
                    lesson=lesson,
                    course_title=course.title,
                    chapter_title=chapter.title,
                    commit=False
                )

        # 5. Auto-enroll student if user provided
        if student_user and student_user.is_authenticated and student_user.role == 'student':
            if not Enrollment.query.filter_by(user_id=student_user.id, course_id=course.id).first():
                enrollment = Enrollment(user_id=student_user.id, course_id=course.id, progress_percent=0.0)
                db.session.add(enrollment)

        db.session.commit()
        logger.info(f"AI Course '{course.title}' created with verified videos and quizzes (ID: {course.id})")
        return course

    @classmethod
    def _fetch_or_synthesize_curriculum(cls, topic):
        """
        Attempts to call OpenAI API for a dynamic curriculum,
        falling back to the comprehensive offline Academic Course Generator.
        """
        api_key = getattr(Config, 'OPENAI_API_KEY', '') or os.environ.get('OPENAI_API_KEY', '')
        if api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key)
                prompt = f"""Generate a university-level computer science course curriculum for the topic: "{topic}".
Return ONLY a valid JSON object with this exact schema:
{{
  "title": "Course Title",
  "description": "Comprehensive course description (2-3 sentences)",
  "category": "Computer Science | Web Development | Artificial Intelligence | Database Systems | Cloud & DevOps",
  "level": "Beginner | Intermediate | Advanced",
  "duration_hours": 30,
  "chapters": [
    {{
      "title": "Module 1: Title",
      "lessons": [
        {{
          "title": "Lesson 1 Title",
          "duration_mins": 25,
          "content": "Detailed academic notes with concepts, definitions, and theory",
          "practical_example": "# Working Python/C++ code snippet with comments",
          "quizzes": [
            {{
              "question": "Clear multiple choice question?",
              "option_a": "Choice A",
              "option_b": "Choice B",
              "option_c": "Choice C",
              "option_d": "Choice D",
              "correct_option": "A",
              "explanation": "Detailed explanation of why choice is correct."
            }}
          ]
        }}
      ]
    }}
  ]
}}
Provide 2 modules, each with 2 lessons. Ensure high academic quality and realistic code examples."""

                resp = client.chat.completions.create(
                    model=getattr(Config, 'OPENAI_MODEL', 'gpt-4o-mini'),
                    messages=[
                        {"role": "system", "content": "You are a distinguished Professor of Computer Science. Output strictly valid JSON without markdown wrapping."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7
                )
                raw_json = resp.choices[0].message.content.strip()
                if raw_json.startswith('```'):
                    raw_json = re.sub(r'^```json\s*', '', raw_json)
                    raw_json = re.sub(r'^```\s*', '', raw_json)
                    raw_json = re.sub(r'\s*```$', '', raw_json)
                parsed = json.loads(raw_json)
                if 'title' in parsed and 'chapters' in parsed:
                    return parsed
            except Exception as e:
                logger.warning(f"OpenAI course generation fallback triggered: {e}")

        # Resilient Academic Course Knowledge Engine
        return cls._synthesize_offline_curriculum(topic)

    @classmethod
    def _synthesize_offline_curriculum(cls, topic):
        """Generates comprehensive curriculum structure when OpenAI is unavailable."""
        title = f"{topic.title()} Engineering & Architecture"
        return {
            "title": title,
            "description": f"An in-depth, rigorous academic curriculum exploring {topic}. Covers fundamental principles, architectural paradigms, practical implementations, and performance benchmarks.",
            "category": "Computer Science",
            "level": "Intermediate",
            "duration_hours": 36,
            "chapters": [
                {
                    "title": f"Module 1: Foundations & Core Architecture of {topic.title()}",
                    "lessons": [
                        {
                            "title": f"Introduction, Principles & Theoretical Background of {topic.title()}",
                            "duration_mins": 25,
                            "content": f"""### Fundamentals of {topic.title()}
{topic.title()} constitutes a pivotal pillar in modern computer science and software systems. 

#### Core Architectural Pillars:
1. **Mathematical & Formal Foundations:** Abstraction barriers that guarantee correctness, invariants, and deterministic behavior.
2. **Resource Management:** Memory allocation, CPU context isolation, and bounded algorithmic latency.
3. **Fault Tolerance & Reliability:** Handling edge cases, distributed failures, and concurrent race conditions.

#### Real-World Engineering Applications:
High-throughput web servers, microservice orchestrators, real-time data pipelines, and mission-critical enterprise systems.""",
                            "practical_example": f"""# Practical Implementation: Basic Pipeline for {topic}
class {re.sub(r'[^a-zA-Z]', '', topic.title()) or 'CoreSystem'}:
    def __init__(self, name: str):
        self.name = name
        self.state = "INITIALIZED"
        self.metrics = {{}}

    def execute_operation(self, payload: dict) -> dict:
        \"\"\"Executes a bounded, safe operational transform.\"\"\"
        if not payload:
            raise ValueError("Empty operational payload")
        self.state = "RUNNING"
        # Simulate processing invariant
        result = {{
            "status": "SUCCESS",
            "module": self.name,
            "processed_items": len(payload),
            "state": self.state
        }}
        return result

# Demonstration
system = {re.sub(r'[^a-zA-Z]', '', topic.title()) or 'CoreSystem'}("Core-Engine-v1")
res = system.execute_operation({{"task_id": 101, "priority": "HIGH"}})
print(f"System Response: {{res}}")""",
                            "quizzes": [
                                {
                                    "question": f"What is the key advantage of structured architecture in {topic}?",
                                    "option_a": "Lower latency and modular separation of concerns",
                                    "option_b": "Elimination of all memory pointers",
                                    "option_c": "Unlimited execution without error boundaries",
                                    "option_d": "Avoiding compiler optimizations",
                                    "correct_option": "A",
                                    "explanation": "Separation of concerns ensures modularity, maintainability, and predictable runtime latency."
                                },
                                {
                                    "question": f"When scaling {topic} in production environments, what is the primary metric to monitor?",
                                    "option_a": "Throughput and p99 latency percentiles",
                                    "option_b": "Number of source code comments",
                                    "option_c": "Total physical monitor size",
                                    "option_d": "Hard drive manufacturer brand",
                                    "correct_option": "A",
                                    "explanation": "Production systems are benchmarked on throughput (requests/sec) and tail latency (p95/p99)."
                                }
                            ]
                        },
                        {
                            "title": f"Algorithmic Mechanics, Data Flow & Invariants in {topic.title()}",
                            "duration_mins": 30,
                            "content": f"""### Internal Data Structures and Latency Analysis
In this lesson, we dissect the internal mechanisms governing {topic.title()}.

#### Complexity Analysis:
- **Best Case Running Time:** $\\Omega(1)$ for cached lookups.
- **Average Case Running Time:** $\\Theta(n \\log n)$ for hierarchical index traversals.
- **Worst Case Running Time:** $O(n)$ with linear fallback strategies.

Understanding these algorithmic constraints enables engineers to optimize critical paths and prevent performance bottlenecks.""",
                            "practical_example": f"""# Algorithmic Data Flow Demonstration
def process_data_stream(items: list) -> list:
    \"\"\"Filters and transforms data stream with O(n log n) efficiency.\"\"\"
    # Step 1: Filter null and invalid values
    cleaned = [x for x in items if x is not None]
    # Step 2: Sort based on priority
    cleaned.sort(reverse=True)
    return cleaned

sample_stream = [42, 18, None, 99, 3, None, 75]
print("Processed Stream:", process_data_stream(sample_stream))""",
                            "quizzes": [
                                {
                                    "question": "Why is asymptotic analysis essential before system deployment?",
                                    "option_a": "It predicts how algorithmic performance scales with increasing input size n",
                                    "option_b": "It proves that hardware never fails",
                                    "option_c": "It converts interpreted scripts directly to binary silicon",
                                    "option_d": "It replaces the need for database indexing",
                                    "correct_option": "A",
                                    "explanation": "Asymptotic analysis gives rigorous bounds on how CPU and memory consumption grow as n approaches infinity."
                                }
                            ]
                        }
                    ]
                },
                {
                    "title": f"Module 2: Advanced Design Patterns & Production Scaling for {topic.title()}",
                    "lessons": [
                        {
                            "title": f"Concurrency, Thread Safety & Scalability in {topic.title()}",
                            "duration_mins": 35,
                            "content": f"""### High-Concurrency Patterns & Thread Synchronization
When operating under high concurrent load, {topic.title()} architectures must protect shared state against race conditions, deadlocks, and starvation.

#### Key Synchronization Primitives:
- **Mutexes & Spinlocks:** Enforcing mutual exclusion across critical sections.
- **Read-Write Locks:** Allowing concurrent non-blocking reads while serializing write operations.
- **Optimistic Concurrency Control (OCC):** Verifying state validity before atomic commit operations.""",
                            "practical_example": f"""# Concurrency & Thread-Safe Pattern
import threading
import time

class ThreadSafeCounter:
    def __init__(self):
        self._value = 0
        self._lock = threading.Lock()

    def increment(self):
        with self._lock:
            self._value += 1
            return self._value

counter = ThreadSafeCounter()
threads = [threading.Thread(target=counter.increment) for _ in range(5)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(f"Final Synchronized Counter: {{counter._value}}")""",
                            "quizzes": [
                                {
                                    "question": "What is the primary cause of race conditions in concurrent systems?",
                                    "option_a": "Multiple threads reading and writing shared memory without synchronization",
                                    "option_b": "Too many comments in source code",
                                    "option_c": "Using dynamic typing instead of static typing",
                                    "option_d": "Running on solid-state drives",
                                    "correct_option": "A",
                                    "explanation": "Race conditions emerge when non-atomic concurrent accesses mutate shared state simultaneously."
                                }
                            ]
                        },
                        {
                            "title": f"Production Deployment, Monitoring & Best Practices in {topic.title()}",
                            "duration_mins": 30,
                            "content": f"""### Deployment Strategies & Observability
Transitioning {topic.title()} systems to production requires enterprise-grade observability, health checks, and CI/CD pipelines.

#### Core Checklist:
- **Structured Logging:** JSON-formatted logs with correlation IDs.
- **Telemetry & Tracing:** OpenTelemetry or Prometheus metrics for CPU, memory, and error rates.
- **Automated Rollbacks:** Blue-green or canary deployments to mitigate regressions.""",
                            "practical_example": f"""# Production Health Check Demonstration
def perform_system_healthcheck() -> dict:
    return {{
        "service": "{topic.lower().replace(' ', '-')}",
        "status": "HEALTHY",
        "cpu_usage_pct": 14.2,
        "memory_mb": 256,
        "active_connections": 48
    }}

print("Health Check:", perform_system_healthcheck())""",
                            "quizzes": [
                                {
                                    "question": "Which deployment technique allows zero-downtime releases by routing traffic between two identical environments?",
                                    "option_a": "Blue-Green Deployment",
                                    "option_b": "Direct In-Place Server Overwrite",
                                    "option_c": "Manual FTP Copy",
                                    "option_d": "Cold Rebooting",
                                    "correct_option": "A",
                                    "explanation": "Blue-Green deployments maintain two identical production environments to enable instant zero-downtime cutovers."
                                }
                            ]
                        }
                    ]
                }
            ]
        }
