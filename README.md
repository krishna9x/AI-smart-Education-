# Smart Education — Advanced AI-Powered Learning Management System (LMS)

> **Final-Year B.Tech Computer Science & Engineering Major Project**  
> *Developed with Python Flask, SQLAlchemy, OpenAI SDK, RAG Architecture, HTML5/CSS3/JavaScript, and Responsive UI.*

---

## 📌 Executive Summary & Abstract
**Smart Education** is an enterprise-grade, comprehensive academic Learning Management System (LMS) designed to modernize engineering education. Unlike traditional static portals, Smart Education integrates real-time curriculum management, automated online MCQ examination with countdown timers, subject-wise attendance analytics, and an authentic **AI Study Assistant** powered by the official OpenAI API and a Retrieval-Augmented Generation (RAG) document pipeline.

### Core Architecture
```
┌────────────────────────────────────────────────────────────────────────┐
│                        CLIENT / USER INTERFACE                         │
│  HTML5 + CSS3 Variables (Dark/Light) + Vanilla JS + FontAwesome + KaTeX │
└──────────────────────────────┬─────────────────────────────────────────┘
                               │ HTTPS / REST APIs
┌──────────────────────────────▼─────────────────────────────────────────┐
│                          PYTHON FLASK BACKEND                          │
│  ├─ Auth Blueprints (Role-Based: Student, Faculty, Administrator)     │
│  ├─ Course & Lesson Progression Engine (Auto Certificate Generation)   │
│  ├─ Online Examination System (Countdown Timer + Score Engine)        │
│  ├─ Assignment Evaluation & Attendance Tracking Engine                 │
│  └─ AI & RAG Subsystem (OpenAI API + pypdf Document Extractor)         │
└──────────────────────────────┬─────────────────────────────────────────┘
                               │ ORM Abstraction
┌──────────────────────────────▼─────────────────────────────────────────┐
│                            DATABASE LAYER                              │
│         SQLite (Local Development) / PostgreSQL (Production)           │
│  Users, Courses, Chapters, Lessons, Enrollments, Certificates,         │
│  Assignments, Submissions, Exams, Questions, Attendance, RAG Documents │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Key Modules & Capabilities

### 1. Role-Based Authentication & Authorization
- **Student Portal:** Personalized dashboard, greeting, course enrollments, progress bars, assignments, attendance logs, exam history, certificates, leaderboard with streaks.
- **Faculty Portal:** Course creator, chapter/video syllabus manager, assignment publisher, gradebook with feedback modal, online MCQ test creator, attendance register.
- **Admin Console:** System KPIs, user directory with toggle-activation controls, course oversight, broadcast campus announcements, OpenAI environment status check.
- **Security:** Hashed passwords (`werkzeug.security`), session hijacking defense, password reveal toggles, remember-me cookies, CSRF protection.

### 2. Autonomous AI Course Architecture & Video Discovery System
- **On-Demand AI Course Generation (`/courses/generate-ai`):** Students can enter any technical topic (e.g. Distributed Systems, Kubernetes, Compiler Design, Cyber Security) and the AI synthesizes an entire B.Tech curriculum with modules, lessons, notes, and practical code examples.
- **Automated Video Search & Embeddability Verification:**
  - **Priority 1:** Teacher-provided videos take first precedence.
  - **Priority 2:** Official YouTube Data API v3 integration with safeSearch and embeddability flags.
  - **Priority 3:** High-yield educational video registry covering premier institutions (MIT OCW, Harvard CS50, freeCodeCamp, Abdul Bari, Gate Smashers, etc.).
  - **Live oEmbed Verification:** Confirms video accessibility and third-party embedding permissions before storage.
- **In-Platform Embedded Player:** Students play, seek, adjust volume, and view in fullscreen without leaving the LMS.
- **Multi-Video Recommendation Switcher:** Every lesson includes 2-4 verified alternate video lectures with instant 1-click player switching and database persistence (`/courses/api/switch-video`).
- **Interactive Checkpoint Quizzes:** Every lesson features conceptual MCQs with instant feedback and detailed explanations.
- **Graceful Fallback:** Displays a dedicated "Video currently unavailable" card if a video cannot be embedded, avoiding broken or misleading players.

### 3. Course Management & Certification
- Full curriculum organized into Modules (Chapters) and Video Lessons with lecture notes.
- Lesson completion tracking with dynamic percentage calculation.
- **Automatic Certificate of Completion:** Awarded instantly upon 100% course completion with unique verification code, dean and instructor signatures, and printable layout.

### 3. Online Examination System
- Timed assessments with live countdown timer.
- Dynamic Question Navigation Palette (Answered: Green, Marked for Review: Yellow, Unattempted: Grey).
- Next, Previous, Clear Response, and Mark for Review controls.
- **Automatic submission on timer expiry.**
- Instant result computation with percentage, Pass/Fail status, and **detailed question-by-question review with conceptual explanations**.

### 4. Assignment Management & Gradebook
- Faculty publishes problem statements with deadlines and maximum marks.
- Students submit written code or attach solution files.
- Faculty evaluates submissions through a dedicated grading modal, awarding marks and written critique.

### 5. Attendance Management & 75% Regulatory Threshold
- Faculty marks daily student attendance (Present, Absent, Late).
- System computes subject-wise and overall aggregate percentages.
- **Automated Eligibility Alert:** Prominently warns students whose attendance drops below 75% for exam eligibility.

### 6. Working AI Study Assistant & Document RAG
- **Real OpenAI Integration:** Connects to OpenAI (`gpt-4o-mini`) using the official Python SDK with the API key stored securely in server `.env`.
- **Bilingual Support:** Responds seamlessly in English, Hindi, and Hinglish.
- **Programming & Math Engine:** Provides commented code in Python, C, C++, Java, HTML/CSS/JS, explains time/space complexities, and renders step-by-step mathematical solutions.
- **Voice & Accessibility:** Voice input (Web Speech-to-Text) and text-to-speech audio playback.
- **Document Q&A (RAG):** Upload textbooks or lecture notes (`.pdf`, `.txt`). The server parses text page-by-page using `pypdf`, builds semantic text chunks, and answers student questions citing exact page numbers (e.g., `[Ref: Page 2]`).

---

## 🔑 Pre-Seeded Academic Credentials

The system includes realistic sample data ready for project demonstration and university evaluations:

| Role | Email Address | Password | Name / Designation |
|---|---|---|---|
| **Administrator** | `admin@smarteducation.edu` | `Admin@123` | Prof. R. K. Sharma (Dean) |
| **Faculty Member** | `teacher@smarteducation.edu` | `Teacher@123` | Dr. Ananya Verma (CSE) |
| **Student Scholar** | `student@smarteducation.edu` | `Student@123` | Aryan Mehta (Roll: 0101CS221045) |

---

## 🛠️ Installation & Setup Guide

### Prerequisites
- Python 3.10+ (Tested on Python 3.14)
- Pip package manager

### 1. Clone & Enter Project Directory
```bash
cd "c:\Users\HP\OneDrive\Desktop\PP.Landing Page"
```

### 2. Install Required Python Packages
```bash
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
# Add your official OpenAI API Key in .env for live GPT-4o completions:
OPENAI_API_KEY=your-actual-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
```
*(Note: If no API key is provided, the platform automatically activates its built-in SmartEdu Knowledge Engine so testing and viva demonstrations never fail!)*

### 4. Seed the Database
```bash
python seed_data.py
```

### 5. Start the Web Server
```bash
python app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🎓 Viva & Major Project Defense Reference

**Q1: How does the application handle state and security for multiple roles?**  
*Answer:* Flask-Login manages user sessions via HTTP-only session cookies. The `User` model encapsulates a role attribute (`student`, `teacher`, `admin`), and route blueprints utilize pre-request authentication hooks (`@login_required` and role-checking decorators) to restrict access.

**Q2: How is the RAG (Retrieval-Augmented Generation) pipeline architected?**  
*Answer:* When a document is uploaded, `pypdf` extracts text per page. The `RAGService` breaks this text into normalized semantic windows preserving source page numbers. When a query is executed, keyword and term-frequency scoring retrieves the top relevant chunks, which are injected into the system context for the LLM to ground its response with exact citations.

**Q3: How is the online exam timer made tamper-resistant?**  
*Answer:* The timer runs on the client to provide interactive feedback, but submission timestamps are verified server-side against the exam's recorded start time. When the client countdown reaches zero, automatic DOM form submission is invoked.
