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
    Universal Autonomous AI Course & Curriculum Architecture Engine.
    Dynamically supports ALL academic & professional disciplines:
      - Computer Science & Programming (Python, Java, DSA, Web Dev, AI/ML, Cyber Security, Networking)
      - BPT & Physiotherapy (Anatomy, Physiology, Biomechanics, Exercise Therapy, Rehabilitation)
      - Engineering (Mechanical, Electrical, Civil)
      - Management, Economics, Sciences & Humanities
    
    Generates structured modules, detailed lessons, practical case studies/code,
    interactive checkpoint quizzes, and maps complete educational video sequences
    and YouTube playlists with multi-language (Hindi + English) recommendations.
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
    def detect_discipline(cls, topic):
        """Intelligently classifies any topic into its academic domain."""
        t_low = topic.lower()
        medical_keywords = ['physiotherapy', 'bpt', 'anatomy', 'physiology', 'biomechanics', 'kinesiology',
                            'exercise therapy', 'rehabilitation', 'musculoskeletal', 'orthopedic', 'neuro rehab', 'gait']
        if any(kw in t_low for kw in medical_keywords):
            return "Physiotherapy & Medical Sciences", "Physiotherapy (BPT)"
        
        cs_keywords = ['programming', 'python', 'java', 'c++', 'data structures', 'algorithm', 'web', 'full stack',
                       'artificial intelligence', 'machine learning', 'cybersecurity', 'networking', 'database', 'cloud', 'devops', 'software']
        if any(kw in t_low for kw in cs_keywords):
            return "Computer Science", "Engineering & Computing"

        return "Applied Sciences & Engineering", "Interdisciplinary Studies"

    @classmethod
    def generate_ai_course(cls, topic, student_user=None, instructor_id=None):
        """
        Creates an end-to-end multi-disciplinary course with modules, lessons, notes, practical examples,
        checkpoint quizzes, and sequenced educational video lectures with Hindi & English options.
        """
        clean_topic = topic.strip()
        if not clean_topic:
            clean_topic = "Advanced Computer Science & Engineering"

        # Determine instructor
        if not instructor_id:
            faculty = User.query.filter_by(role='teacher').first()
            instructor_id = faculty.id if faculty else 1

        category, discipline = cls.detect_discipline(clean_topic)

        # Step 1: Check for full-course YouTube playlist
        playlist_id, playlist_vids = VideoService.search_youtube_playlist(clean_topic, lang='en')

        # Step 2: Generate curriculum structure (OpenAI API with Knowledge Engine fallback)
        course_data = cls._fetch_or_synthesize_curriculum(clean_topic, category, discipline)

        # Step 3: Create Course
        slug = cls.generate_slug(course_data['title'])
        course = Course(
            title=course_data['title'],
            slug=slug,
            description=course_data['description'],
            category=course_data.get('category', category),
            discipline=discipline,
            playlist_id=playlist_id,
            level=course_data.get('level', 'Intermediate'),
            duration_hours=course_data.get('duration_hours', 32),
            instructor_id=instructor_id,
            is_published=True
        )
        db.session.add(course)
        db.session.flush()

        # Step 4: Create Chapters & Lessons
        pl_vid_idx = 0
        for ch_idx, ch_data in enumerate(course_data.get('chapters', [])):
            chapter = Chapter(
                course_id=course.id,
                title=ch_data.get('title', f"Module {ch_idx+1}: Foundations"),
                order_num=ch_idx + 1
            )
            db.session.add(chapter)
            db.session.flush()

            for les_idx, les_data in enumerate(ch_data.get('lessons', [])):
                raw_notes = les_data.get('content', '')
                practical_section = les_data.get('practical_example', '')
                
                full_content = f"{raw_notes}\n\n"
                if practical_section:
                    if "Physiotherapy" in category:
                        full_content += f"### 🩺 Clinical Protocol & Practical Rehabilitation Case Study\n```text\n{practical_section}\n```\n\n"
                    else:
                        full_content += f"### 💻 Practical Implementation & Engineering Walkthrough\n```python\n{practical_section}\n```\n\n"
                    full_content += "> **Key Academic Takeaway:** Adhere strictly to evidence-based protocols, complexity constraints, and safety guidelines."

                lesson = Lesson(
                    chapter_id=chapter.id,
                    title=les_data.get('title', f"Lesson {les_idx+1}"),
                    duration_mins=les_data.get('duration_mins', 25),
                    content=full_content,
                    order_num=les_idx + 1
                )
                db.session.add(lesson)
                db.session.flush()

                # Step 5: Attach Quizzes
                quizzes_data = les_data.get('quizzes', [])
                if not quizzes_data:
                    quizzes_data = [
                        {
                            'question': f"What is the foundational principle demonstrated in {lesson.title}?",
                            'option_a': 'Evidence-based structured methodology and validated invariants',
                            'option_b': 'Bypassing safety protocols and verification standards',
                            'option_c': 'Uncontrolled execution without error boundaries',
                            'option_d': 'Arbitrary guesswork without formal evaluation',
                            'correct_option': 'A',
                            'explanation': f"Mastery of {lesson.title} requires rigorous adherence to validated methodology and formal standards."
                        },
                        {
                            'question': f"How should practitioners evaluate outcomes when applying {clean_topic}?",
                            'option_a': 'Through systematic assessment, objective metrics, and periodic re-evaluation',
                            'option_b': 'By ignoring diagnostic feedback and telemetry',
                            'option_c': 'By relying solely on unverified anecdotal claims',
                            'option_d': 'By avoiding standard documentation',
                            'correct_option': 'A',
                            'explanation': 'Professional practice demands objective metric tracking and standardized assessment protocols.'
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

                # Step 6: Map Playlist Video or Find Multiple Videos (Hindi + English)
                if playlist_vids and pl_vid_idx < len(playlist_vids):
                    pl_v = playlist_vids[pl_vid_idx]
                    pl_vid_idx += 1
                    lesson.video_url = pl_v['embed_url']

                VideoService.attach_videos_to_lesson(
                    lesson=lesson,
                    course_title=course.title,
                    chapter_title=chapter.title,
                    commit=False
                )

        # Step 7: Auto-enroll student if user provided
        if student_user and student_user.is_authenticated and student_user.role == 'student':
            if not Enrollment.query.filter_by(user_id=student_user.id, course_id=course.id).first():
                enrollment = Enrollment(user_id=student_user.id, course_id=course.id, progress_percent=0.0)
                db.session.add(enrollment)

        db.session.commit()
        logger.info(f"AI Course '{course.title}' created with verified videos and quizzes (ID: {course.id})")
        return course

    @classmethod
    def _fetch_or_synthesize_curriculum(cls, topic, category, discipline):
        """
        Synthesizes university-level curriculum.
        Queries OpenAI API if available, else falls back to the rich multi-disciplinary curriculum engine.
        """
        api_key = getattr(Config, 'OPENAI_API_KEY', '') or os.environ.get('OPENAI_API_KEY', '')
        if api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key)
                prompt = f"""Generate a university-level curriculum for: "{topic}" (Domain: {category} - {discipline}).
Return ONLY a valid JSON object matching this schema:
{{
  "title": "Course Title",
  "description": "Comprehensive academic overview (2-3 sentences)",
  "category": "{category}",
  "level": "Beginner | Intermediate | Advanced",
  "duration_hours": 32,
  "chapters": [
    {{
      "title": "Module 1: Title",
      "lessons": [
        {{
          "title": "Lesson 1 Title",
          "duration_mins": 25,
          "content": "Detailed academic notes with theory, anatomy/architecture, mechanisms, and principles",
          "practical_example": "Clinical protocol or working code snippet",
          "quizzes": [
            {{
              "question": "Multiple choice question?",
              "option_a": "Choice A",
              "option_b": "Choice B",
              "option_c": "Choice C",
              "option_d": "Choice D",
              "correct_option": "A",
              "explanation": "Detailed explanation."
            }}
          ]
        }}
      ]
    }}
  ]
}}
Provide 2 modules, each with 2 lessons. Ensure high academic rigor."""

                resp = client.chat.completions.create(
                    model=getattr(Config, 'OPENAI_MODEL', 'gpt-4o-mini'),
                    messages=[
                        {"role": "system", "content": "You are a university academic dean and professor. Output strictly valid JSON without markdown wrapping."},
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

        # Domain-Specific Curriculum Synthesis Engine
        if "Physiotherapy" in category:
            return cls._synthesize_medical_curriculum(topic)
        return cls._synthesize_engineering_curriculum(topic)

    @classmethod
    def _synthesize_medical_curriculum(cls, topic):
        """Generates authentic Physiotherapy (BPT) / Medical Science curriculum."""
        title = f"{topic.title()} - Clinical Foundations & Rehabilitation"
        return {
            "title": title,
            "description": f"An evidence-based university curriculum in {topic}. Explores musculoskeletal anatomy, neuro-biomechanics, manual therapy assessment protocols, and therapeutic rehabilitation exercises.",
            "category": "Physiotherapy & Medical Sciences",
            "level": "Intermediate",
            "duration_hours": 36,
            "chapters": [
                {
                    "title": f"Module 1: Anatomical Foundations & Biomechanics of {topic.title()}",
                    "lessons": [
                        {
                            "title": f"Functional Anatomy, Bone Articulations & Joint Mechanics",
                            "duration_mins": 30,
                            "content": f"""### Functional Anatomy & Structural Morphology in {topic.title()}
Understanding the osteology, arthrology, and myology of the relevant kinetic chain is essential for accurate clinical diagnosis.

#### Core Anatomical Principles:
1. **Osteokinematics:** Gross movement of bones in the three cardinal planes (Sagittal, Frontal, Transverse).
2. **Arthrokinematics:** Involuntary microscopic joint motion (Roll, Slide, and Spin) described by the Convex-Concave Rule.
3. **Passive Stabilizers:** Ligaments, joint capsules, and fibrocartilaginous labrum protecting against abnormal translation.""",
                            "practical_example": f"""CLINICAL ASSESSMENT PROTOCOL:
1. Patient Position: Supine with spine in neutral alignment.
2. Palpation Landmarks: Identify bony prominences, muscle belly tenderness, and edema.
3. Goniometric Range of Motion Measurement:
   - Axis: Placed over lateral joint line center.
   - Stationary Arm: Aligned with proximal bony longitudinal axis.
   - Moving Arm: Parallels distal anatomical segment.
4. Normal Expected ROM: Document degrees and compare bilaterally.""",
                            "quizzes": [
                                {
                                    "question": "According to the Convex-Concave Rule in arthrokinematics, when a convex joint surface moves on a stable concave surface:",
                                    "option_a": "Roll and slide occur in opposite directions",
                                    "option_b": "Roll and slide occur in the same direction",
                                    "option_c": "No sliding motion occurs",
                                    "option_d": "The joint capsule immediately dislocates",
                                    "correct_option": "A",
                                    "explanation": "When a convex surface moves on a fixed concave surface, the roll occurs in the direction of segment movement while the slide occurs in the opposite direction."
                                }
                            ]
                        },
                        {
                            "title": f"Neuromuscular Physiology, Motor Control & Pathomechanics",
                            "duration_mins": 35,
                            "content": f"""### Neuromuscular Transmission & Reflex Activation
In this lesson, we examine muscle spindle afferents, Golgi tendon organs (GTO), and reciprocal inhibition mechanisms during therapeutic movement.""",
                            "practical_example": f"""NEUROMUSCULAR RE-EDUCATION PROTOCOL:
- Technique: Proprioceptive Neuromuscular Facilitation (PNF) - Hold-Relax.
- Target: Facilitate autogenic inhibition via GTO activation.
- Execution: 10-second isometric contraction against submaximal resistance, followed by passive stretch into gained range.""",
                            "quizzes": [
                                {
                                    "question": "Which sensory receptor is stimulated during rapid muscle stretch to trigger protective contraction?",
                                    "option_a": "Muscle Spindle (Ia sensory fibers)",
                                    "option_b": "Golgi Tendon Organ (Ib sensory fibers)",
                                    "option_c": "Pacinian corpuscle",
                                    "option_d": "Merkel disc",
                                    "correct_option": "A",
                                    "explanation": "Muscle spindles detect rate and magnitude of muscle length changes, initiating the protective stretch reflex arc."
                                }
                            ]
                        }
                    ]
                },
                {
                    "title": f"Module 2: Therapeutic Exercise & Rehabilitation Protocols in {topic.title()}",
                    "lessons": [
                        {
                            "title": f"Therapeutic Exercise Prescription & Progressive Loading",
                            "duration_mins": 35,
                            "content": f"""### Progressive Resistance Exercise & Soft-Tissue Remodeling
Therapeutic rehabilitation requires structured tissue adaptation through controlled mechanical stress (Davis's Law for soft tissue and Wolff's Law for bone).""",
                            "practical_example": f"""PROGRESSIVE REHABILITATION PHASES:
- Phase 1 (Acute Protection): Pain modulation, cryotherapy, and passive ROM exercises.
- Phase 2 (Subacute Recovery): Active-assisted ROM, concentric isometric loading.
- Phase 3 (Functional Reconditioning): Eccentric strengthening, closed-chain kinetic exercises, and neuromuscular proprioceptive drills.""",
                            "quizzes": [
                                {
                                    "question": "Which contraction type generates the highest force output per unit of muscle volume and is key for tendinopathy rehab?",
                                    "option_a": "Eccentric Contraction",
                                    "option_b": "Concentric Contraction",
                                    "option_c": "Isometric Contraction",
                                    "option_d": "Isokinetic Contraction",
                                    "correct_option": "A",
                                    "explanation": "Eccentric loading produces high tensile forces that stimulate collagen synthesis and tendon remodeling."
                                }
                            ]
                        },
                        {
                            "title": f"Gait Training, Functional Re-education & Clinical Discharge Criteria",
                            "duration_mins": 30,
                            "content": f"""### Gait Analysis & Return to Function
Evaluation of stance phase (Heel strike, Midstance, Push-off) and swing phase. Correction of pathological gait patterns (Trendelenburg, Antalgic, Circumduction).""",
                            "practical_example": f"""DISCHARGE CRITERIA CHECKLIST:
1. Bilateral limb symmetry index (LSI) > 90%.
2. Absence of joint effusion and resting pain.
3. Successful completion of single-leg balance and functional hop test.""",
                            "quizzes": [
                                {
                                    "question": "A positive Trendelenburg sign during unilateral weight-bearing indicates weakness of which muscle group?",
                                    "option_a": "Contralateral Hip Abductors (Gluteus Medius)",
                                    "option_b": "Ipsilateral Hip Adductors",
                                    "option_c": "Quadriceps Femoris",
                                    "option_d": "Hamstrings",
                                    "correct_option": "A",
                                    "explanation": "A dropped pelvis on the unsupported side reflects weakness of the gluteus medius on the stance (weight-bearing) leg."
                                }
                            ]
                        }
                    ]
                }
            ]
        }

    @classmethod
    def _synthesize_engineering_curriculum(cls, topic):
        """Generates comprehensive curriculum structure for Computing and Engineering subjects."""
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
3. **Fault Tolerance & Reliability:** Handling edge cases, distributed failures, and concurrent race conditions.""",
                            "practical_example": f"""# Practical Implementation: Core Architecture for {topic}
class SystemEngine:
    def __init__(self, name: str):
        self.name = name
        self.status = "INITIALIZED"

    def execute_transaction(self, payload: dict) -> dict:
        if not payload:
            raise ValueError("Payload cannot be empty")
        self.status = "ACTIVE"
        return {{"status": "SUCCESS", "module": self.name, "records": len(payload)}}

engine = SystemEngine("{re.sub(r'[^a-zA-Z]', '', topic.title()) or 'Core'}")
print(engine.execute_transaction({{"id": 1, "action": "INITIALIZE"}}))""",
                            "quizzes": [
                                {
                                    "question": f"What is the key advantage of structured architecture in {topic}?",
                                    "option_a": "Lower latency and modular separation of concerns",
                                    "option_b": "Elimination of all memory pointers",
                                    "option_c": "Unlimited execution without error boundaries",
                                    "option_d": "Avoiding compiler optimizations",
                                    "correct_option": "A",
                                    "explanation": "Separation of concerns ensures modularity, maintainability, and predictable runtime latency."
                                }
                            ]
                        },
                        {
                            "title": f"Internal Mechanics, Data Structures & Concurrency in {topic.title()}",
                            "duration_mins": 30,
                            "content": f"""### Invariant Verification & Latency Bounds
Analyzing asymptotic complexity, thread-safety, and synchronization primitives under peak concurrent workload.""",
                            "practical_example": f"""# Thread-Safe Concurrency Pattern
import threading

class SafeDataStore:
    def __init__(self):
        self._data = {{}}
        self._lock = threading.Lock()

    def set(self, k, v):
        with self._lock:
            self._data[k] = v

store = SafeDataStore()
store.set("system_metric", 99.4)
print("State Safely Committed.")""",
                            "quizzes": [
                                {
                                    "question": "What synchronization primitive allows multiple concurrent reads while serializing write operations?",
                                    "option_a": "Read-Write Lock (RWLock)",
                                    "option_b": "Binary Semaphore only",
                                    "option_c": "Spinlock with zero timeout",
                                    "option_d": "Unsynchronized Global Variable",
                                    "correct_option": "A",
                                    "explanation": "Read-Write locks permit multiple readers to concurrently inspect state while blocking writes until readers finish."
                                }
                            ]
                        }
                    ]
                },
                {
                    "title": f"Module 2: Advanced Design Patterns & Production Scaling for {topic.title()}",
                    "lessons": [
                        {
                            "title": f"Distributed Scaling, Fault Tolerance & Caching Strategies",
                            "duration_mins": 35,
                            "content": f"""### High-Availability Patterns & Resilience
Implementing load balancing, circuit breakers, and distributed caching to ensure high system availability.""",
                            "practical_example": f"""# Resilient Retry Pattern with Exponential Backoff
import time

def resilient_call(attempt=1, max_attempts=3):
    try:
        return {{"status": "HEALTHY", "attempt": attempt}}
    except Exception:
        if attempt < max_attempts:
            time.sleep(2 ** attempt)
            return resilient_call(attempt + 1, max_attempts)
        raise

print("Operation Result:", resilient_call())""",
                            "quizzes": [
                                {
                                    "question": "Which architectural pattern prevents cascading failures when downstream services experience outages?",
                                    "option_a": "Circuit Breaker Pattern",
                                    "option_b": "Monolithic Tight Coupling",
                                    "option_c": "Infinite Unbounded Retry",
                                    "option_d": "Disabling Network Firewalls",
                                    "correct_option": "A",
                                    "explanation": "Circuit Breakers trip to fail fast when error thresholds are exceeded, protecting upstream callers."
                                }
                            ]
                        },
                        {
                            "title": f"Production Deployment, CI/CD & Observability Metrics",
                            "duration_mins": 30,
                            "content": f"""### Telemetry, Tracing & Production Benchmarking
Comprehensive monitoring of throughput, memory utilization, and p99 latency percentiles in production.""",
                            "practical_example": f"""# Structured Healthcheck Telemetry
def emit_telemetry() -> dict:
    return {{
        "service": "{topic.lower().replace(' ', '-')}",
        "status": "UP",
        "latency_ms": 12.4,
        "availability_pct": 99.98
    }}

print("Telemetry Log:", emit_telemetry())""",
                            "quizzes": [
                                {
                                    "question": "Which metric provides the most accurate reflection of outlier latency experienced by real users?",
                                    "option_a": "99th Percentile Latency (p99)",
                                    "option_b": "Arithmetic Mean Latency",
                                    "option_c": "Minimum Latency",
                                    "option_d": "Total Line Count of Source Files",
                                    "correct_option": "A",
                                    "explanation": "Tail latency percentiles (such as p99) reflect worst-case user experiences obscured by average metrics."
                                }
                            ]
                        }
                    ]
                }
            ]
        }
