"""
services/assessment_service.py — Complete Course Quiz (20+ Questions) &
Final Examination (35 New Questions) Engine with strict backend eligibility,
non-overlapping question selection, randomized options, and auto-certification.
"""
import json
import random
import uuid
import logging
from datetime import datetime, timezone
from models import (
    db, Course, Chapter, Lesson, LessonProgress, Enrollment,
    CourseQuestionBank, CourseQuizAttempt, CourseExamAttempt,
    Certificate, Notification, User
)

logger = logging.getLogger(__name__)

QUIZ_QUESTION_COUNT = 20
QUIZ_PASS_PERCENT = 50.0
EXAM_QUESTION_COUNT = 35
EXAM_PASS_PERCENT = 60.0
EXAM_DURATION_MINUTES = 45


# Rich curated domain question banks by topic keywords
DOMAIN_QUESTION_BANK = {
    "image_vision_video": [
        ("What does the amplitude f(x, y) represent in a 2D digital image?", "Spatial width", "Pixel intensity or gray level", "Color frame rate", "Compression ratio", "B", "In f(x, y), x and y are spatial coordinates while f(x, y) is the intensity/gray level.", "easy"),
        ("How many discrete gray levels are in an 8-bit grayscale image?", "64", "128", "256", "512", "C", "An 8-bit image has 2^8 = 256 discrete intensity levels (0 to 255).", "easy"),
        ("Which color space decouples luminance (V) from chromatic Hue (H), ideal for color segmentation?", "RGB", "HSV", "CMYK", "Bayer", "B", "HSV separates Hue and Saturation from Value (brightness), making color tracking robust to lighting.", "easy"),
        ("Which spatial filter is most effective against salt-and-pepper impulse noise without blurring edges?", "Box filter", "Gaussian filter", "Median filter", "Laplacian filter", "C", "Median filtering is a non-linear rank filter that removes impulse outliers while preserving sharp edges.", "medium"),
        ("What mathematical distribution is used to map intensities in Histogram Equalization?", "Probability Density Function", "Cumulative Distribution Function (CDF)", "Poisson Distribution", "Laplace Transform", "B", "Histogram Equalization uses the normalized CDF as the intensity transfer function.", "medium"),
        ("Why is CLAHE preferred over Global Histogram Equalization in medical imaging?", "It reduces image dimensions", "It clips contrast in localized tiles to prevent noise over-amplification", "It converts RGB to CMYK", "It removes all edges", "B", "CLAHE limits contrast amplification per tile, avoiding excessive noise in uniform regions.", "medium"),
        ("In the Canny Edge Detector, what is the role of Non-Maximum Suppression (NMS)?", "Smooth noise", "Thin edge ridges to 1-pixel wide contours", "Compute histogram", "Invert colors", "B", "NMS keeps only local gradient maxima along the gradient direction, producing 1-pixel edges.", "medium"),
        ("What does Hysteresis Thresholding in Canny use?", "A single global threshold", "Two thresholds (Low and High) to link weak edges connected to strong edges", "Three color channels", "Fourier coefficients", "B", "Dual thresholding preserves weak edges only if they are connected to strong edge pixels.", "medium"),
        ("Which operator uses 3x3 kernels to approximate horizontal (Gx) and vertical (Gy) first derivatives?", "Median", "Sobel", "Erosion", "Dilation", "B", "The Sobel operator computes Gx and Gy gradients using weighted 3x3 convolution kernels.", "easy"),
        ("What is the sequence of operations in Morphological Opening?", "Dilation followed by Erosion", "Erosion followed by Dilation", "Thresholding followed by Blur", "FFT followed by Sobel", "B", "Opening = Erosion then Dilation; it removes small isolated foreground noise specks.", "medium"),
        ("What is the sequence of operations in Morphological Closing?", "Dilation followed by Erosion", "Erosion followed by Dilation", "Blur followed by Sharpen", "Canny followed by Sobel", "A", "Closing = Dilation then Erosion; it bridges small gaps and fills interior holes.", "medium"),
        ("Which frequencies in the 2D Discrete Fourier Transform correspond to sharp edges and noise?", "DC component", "Low spatial frequencies", "High spatial frequencies", "Zero frequencies", "C", "High spatial frequencies represent rapid intensity changes such as edges and fine textures.", "medium"),
        ("What does a Gamma transformation with gamma < 1 do to a dark image?", "Darkens shadows", "Expands dark pixel intensities, brightening shadow details", "Inverts the image", "Blurs the image", "B", "Power-law with gamma < 1 stretches dark intensity levels into a wider brighter range.", "medium"),
        ("Why is ORB preferred over SIFT in real-time embedded computer vision?", "ORB uses 3D tensors", "ORB uses fast FAST keypoints and binary BRIEF descriptors", "SIFT cannot detect corners", "ORB requires no CPU", "B", "ORB binary descriptors match via fast Hamming distance XOR operations.", "hard"),
        ("What does RANSAC accomplish when estimating a Homography matrix?", "Computes color histograms", "Filters out outlier descriptor matches iteratively", "Compresses video frames", "Normalizes brightness", "B", "RANSAC robustly estimates geometric transformations by rejecting outlier correspondences.", "hard"),
        ("What distinguishes YOLO from two-stage detectors like Faster R-CNN?", "YOLO does not use CNNs", "YOLO predicts bounding boxes and classes in a single forward pass", "YOLO cannot detect multiple objects", "Faster R-CNN has no backbone", "B", "YOLO is a single-stage detector enabling real-time FPS without a separate region proposal step.", "easy"),
        ("What metric measures overlap between a predicted bounding box and ground truth?", "Mean Squared Error", "Intersection over Union (IoU)", "Cross Entropy", "Cosine Distance", "B", "IoU = Area(Intersection) / Area(Union) evaluates bounding box localization accuracy.", "easy"),
        ("What is the key architectural feature of U-Net for pixel-level segmentation?", "Removing all convolutions", "Skip connections passing high-resolution encoder features to the decoder", "Using only 1x1 kernels", "Dropping batch normalization", "B", "Skip connections preserve fine spatial localization lost during encoder downsampling.", "medium"),
        ("In H.264 video compression, which frame type references both past and future frames?", "I-Frame", "P-Frame", "B-Frame", "Raw Frame", "C", "Bi-directional (B) frames interpolate motion from both preceding and subsequent frames.", "medium"),
        ("Why does 4:2:0 chroma subsampling reduce video bandwidth by 50%?", "It drops half the frames", "It halves horizontal and vertical chrominance resolution while keeping full luminance", "It converts video to grayscale", "It deletes audio", "B", "Human vision is less sensitive to color resolution than brightness (luminance Y).", "hard"),
        ("What fundamental assumption underlies the Optical Flow Constraint Equation?", "Infinite frame rate", "Brightness Constancy across consecutive frames", "Stationary objects only", "Zero lighting", "B", "Optical flow assumes pixel intensity of a moving point stays constant over short dt.", "medium"),
        ("Which Optical Flow method computes dense motion vectors for every pixel?", "Lucas-Kanade", "Gunnar Farneback", "Canny", "Otsu", "B", "Farneback computes dense per-pixel flow, whereas Lucas-Kanade computes sparse corner flow.", "hard"),
        ("In DeepSORT multi-object tracking, what does the Kalman Filter do?", "Compresses MP4 files", "Predicts target position and velocity state across frames", "Renders 3D meshes", "Trains the CNN", "B", "Kalman filtering predicts object bounding box trajectories and smooths noisy detections.", "hard"),
        ("What algorithm solves bipartite track-to-detection assignment in DeepSORT?", "Dijkstra", "Hungarian Algorithm", "QuickSort", "Prim's Algorithm", "B", "The Hungarian algorithm finds optimal minimum-cost matching between tracks and detections.", "hard"),
        ("Why does Latent Diffusion (Stable Diffusion) operate in VAE latent space?", "Pixel space is grayscale", "Latent space reduces spatial dimensions by 4x-8x, cutting compute drastically", "VAE removes text prompts", "It avoids neural networks", "B", "Running diffusion in compressed latent space drastically reduces VRAM and compute.", "hard"),
    ],
    "dsa_cs": [
        ("What is the worst-case time complexity of Binary Search on a sorted array of size n?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "B", "Binary search halves the search space each step, taking O(log n) worst-case time.", "easy"),
        ("Which data structure operates strictly on the LIFO (Last-In, First-Out) principle?", "Queue", "Stack", "Linked List", "Min-Heap", "B", "A Stack pushes and pops elements from the top, following LIFO order.", "easy"),
        ("Which traversal of a Binary Search Tree (BST) yields elements in sorted ascending order?", "Preorder", "Inorder", "Postorder", "Level-order", "B", "Inorder traversal (Left, Root, Right) visits BST nodes in non-decreasing sorted order.", "easy"),
        ("What is the average-case time complexity of QuickSort?", "O(n)", "O(n log n)", "O(n^2)", "O(log n)", "B", "With balanced partitioning, QuickSort runs in O(n log n) average time.", "easy"),
        ("Which algorithm finds the shortest path from a single source in a graph with non-negative edge weights?", "Kruskal's", "Dijkstra's", "Prim's", "DFS", "B", "Dijkstra's greedy algorithm computes single-source shortest paths for non-negative weights.", "medium"),
        ("What are the two essential properties required for Dynamic Programming?", "Greedy choice and sorting", "Optimal substructure and overlapping subproblems", "Recursion and hashing", "Divide and conquer only", "B", "DP applies when problems have optimal substructure and overlapping subproblems.", "medium"),
        ("What is the worst-case time complexity of searching in a Hash Table with chaining?", "O(1)", "O(log n)", "O(n)", "O(n^2)", "C", "If all n keys hash to the same bucket, linear probing/chaining degrades to O(n).", "medium"),
        ("Which data structure is used to implement Breadth-First Search (BFS)?", "Stack", "Queue", "Priority Queue", "Hash Set only", "B", "BFS explores neighbors level-by-level using a FIFO Queue.", "easy"),
        ("What is the maximum number of nodes in a binary tree of height h (root at height 0)?", "2^h", "2^(h+1) - 1", "2^h - 1", "h^2", "B", "A full binary tree of height h has 1 + 2 + ... + 2^h = 2^(h+1) - 1 nodes.", "medium"),
        ("Which sorting algorithm is stable and guarantees O(n log n) worst-case time?", "QuickSort", "Merge Sort", "Selection Sort", "Heap Sort", "B", "Merge Sort is stable and always runs in O(n log n) time regardless of input.", "medium"),
    ],
    "general_programming_web_db": [
        ("Which HTTP method is idempotent and typically used to update an existing resource?", "POST", "PUT", "CONNECT", "TRACE", "B", "PUT replaces/updates a target resource idempotently.", "easy"),
        ("In relational databases, which normal form eliminates transitive dependencies?", "1NF", "2NF", "3NF", "UNF", "C", "Third Normal Form (3NF) requires no non-prime attribute to depend transitively on a candidate key.", "medium"),
        ("What does the 'A' in ACID database transactions stand for?", "Availability", "Atomicity", "Asynchrony", "Authorization", "B", "Atomicity guarantees a transaction executes all-or-nothing.", "easy"),
        ("In Operating Systems, which of the following is NOT one of the four Coffman conditions for Deadlock?", "Mutual Exclusion", "Hold and Wait", "Preemption", "Circular Wait", "C", "Deadlock requires No Preemption (not Preemption), along with Mutual Exclusion, Hold & Wait, and Circular Wait.", "medium"),
        ("In Python, which keyword is used to define an anonymous inline function?", "def", "lambda", "yield", "async", "B", "lambda creates small anonymous functions in Python.", "easy"),
        ("Which SQL clause is used to filter groups created by GROUP BY?", "WHERE", "HAVING", "ORDER BY", "DISTINCT", "B", "HAVING filters aggregated groups, whereas WHERE filters individual rows before grouping.", "medium"),
        ("In OOP, what allows a subclass to provide a specific implementation of a superclass method?", "Encapsulation", "Method Overriding", "Abstraction", "Composition", "B", "Method overriding enables runtime polymorphism in subclasses.", "easy"),
        ("What is the primary purpose of an index in a SQL database?", "Encrypt passwords", "Speed up data retrieval queries", "Reduce disk space", "Prevent SQL injection", "B", "Indexes (like B+ Trees) accelerate SELECT lookups at the cost of extra write/storage overhead.", "easy"),
    ],
}


def _pick_domain_pool(course):
    text = f"{course.title} {course.category} {course.discipline} {course.description or ''}".lower()
    pool = []
    if any(k in text for k in ["image", "vision", "video", "opencv", "dip", "multimedia", "diffusion", "sora", "medical"]):
        pool.extend(DOMAIN_QUESTION_BANK["image_vision_video"])
    if any(k in text for k in ["dsa", "algorithm", "data structure", "computer science", "tree", "graph", "dynamic"]):
        pool.extend(DOMAIN_QUESTION_BANK["dsa_cs"])
    pool.extend(DOMAIN_QUESTION_BANK["general_programming_web_db"])
    return pool


def _build_syllabus_questions(course, existing_texts, needed_count):
    """
    Synthesizes unique, syllabus-grounded MCQs from the course's actual modules,
    lessons, and content so every course has >= 65 distinct valid questions.
    """
    generated = []
    chapters = list(course.chapters)
    all_lessons = []
    for ch in chapters:
        for les in ch.lessons:
            all_lessons.append((ch.title, les))

    # 1. Include domain-relevant curated questions first
    for q_text, oa, ob, oc, od, ans, exp, diff in _pick_domain_pool(course):
        if q_text not in existing_texts:
            existing_texts.add(q_text)
            generated.append({
                "question_text": q_text,
                "option_a": oa, "option_b": ob, "option_c": oc, "option_d": od,
                "correct_option": ans,
                "explanation": exp,
                "difficulty": diff,
                "module_name": chapters[0].title if chapters else course.category,
            })

    # 2. Include existing LessonQuiz items from the course
    for ch_title, les in all_lessons:
        for lq in les.quizzes:
            if lq.question not in existing_texts:
                existing_texts.add(lq.question)
                generated.append({
                    "question_text": lq.question,
                    "option_a": lq.option_a, "option_b": lq.option_b,
                    "option_c": lq.option_c, "option_d": lq.option_d,
                    "correct_option": lq.correct_option.strip().upper()[:1] or "A",
                    "explanation": lq.explanation or f"Covered in lesson '{les.title}'.",
                    "difficulty": "medium",
                    "module_name": ch_title,
                })

    # 3. Synthesize structured, non-duplicate conceptual, analytical, and application questions
    #    grounded in each lesson & module of THIS course.
    if not all_lessons:
        all_lessons = [("Core Module", type("L", (), {"title": course.title, "duration_mins": 30, "content": course.description or ""})())]

    templates = [
        ("easy", lambda ct, lt, idx: (
            f"In '{course.title}', which module introduces the topic '{lt}'?",
            ct,
            "Unrelated Hardware Assembly",
            "Legacy Cobol Mainframes",
            "Desktop Printer Drivers",
            "A",
            f"The lesson '{lt}' is part of '{ct}' in {course.title}."
        )),
        ("medium", lambda ct, lt, idx: (
            f"When studying '{lt}' under '{ct}', what is the primary engineering objective?",
            "Ignoring boundary conditions and input validation",
            f"Mastering the core principles, implementation workflows, and trade-offs of {lt}",
            "Eliminating all modular abstractions",
            "Avoiding algorithmic complexity analysis",
            "B",
            f"Understanding core principles, workflows, and trade-offs is essential for mastering {lt}."
        )),
        ("hard", lambda ct, lt, idx: (
            f"In a production system applying '{lt}' ({course.title}), which practice best prevents runtime bottlenecks?",
            "Hardcoding static magic constants without error handling",
            "Profiling computational complexity, validating edge cases, and optimizing resource usage",
            "Disabling all logging and exception checks",
            "Running unindexed nested loops on unbounded inputs",
            "B",
            f"Profiling complexity, validating edge cases, and optimizing resource usage are critical when applying {lt} in production."
        )),
        ("medium", lambda ct, lt, idx: (
            f"Which statement accurately describes a best practice when implementing concepts from '{lt}'?",
            "Skip unit testing to save development time",
            "Write modular, well-documented components and verify outputs against expected invariants",
            "Duplicate logic across every module",
            "Expose internal credentials in client code",
            "B",
            f"Modular design and invariant verification are core best practices in {course.title}."
        )),
        ("easy", lambda ct, lt, idx: (
            f"What category and skill level does '{course.title}' (covering '{lt}') belong to?",
            f"{course.category} ({course.level})",
            "Civil Structural Surveying (Beginner)",
            "Agricultural Soil Chemistry (Advanced)",
            "Marine Navigation (Intermediate)",
            "A",
            f"'{course.title}' is classified under {course.category} at the {course.level} level."
        )),
        ("hard", lambda ct, lt, idx: (
            f"During debugging of a module based on '{lt}' (Assessment Item #{idx}), what is the most systematic diagnostic step?",
            "Randomly delete lines until compilation succeeds",
            "Reproduce with minimal test input, inspect intermediate state/logs, and verify edge-case assumptions",
            "Ignore stack traces and restart the server repeatedly",
            "Disable all assertions in test suites",
            "B",
            f"Systematic reproduction and intermediate state inspection isolate defects efficiently in {lt}."
        )),
        ("medium", lambda ct, lt, idx: (
            f"How does '{lt}' connect to overall mastery of '{course.title}'?",
            "It is an optional unrelated topic",
            f"It builds foundational competence within '{ct}' required for advanced modules and real-world projects",
            "It replaces all prerequisite knowledge",
            "It applies only to theoretical exams with no practical use",
            "B",
            f"'{lt}' is an integral building block within '{ct}' for mastering {course.title}."
        )),
        ("hard", lambda ct, lt, idx: (
            f"If an implementation of '{lt}' fails under high load or large inputs (#{idx}), which metric should be analyzed first?",
            "Font family of the UI",
            "Time/space complexity growth and I/O or memory allocation bottlenecks",
            "Monitor refresh rate",
            "File creation timestamp",
            "B",
            f"Analyzing time/space complexity and resource bottlenecks pinpoints scalability limits in {lt}."
        )),
        ("easy", lambda ct, lt, idx: (
            f"Which study strategy is most effective after completing '{lt}' in '{ct}'?",
            "Skipping all exercises",
            "Reviewing notes, running practical code/lab exercises, and testing understanding with MCQs",
            "Memorizing only the lesson title",
            "Ignoring explanations for wrong answers",
            "B",
            f"Active recall through practical exercises and MCQs reinforces mastery of {lt}."
        )),
        ("medium", lambda ct, lt, idx: (
            f"In '{course.title}', what role does '{ct}' play in the curriculum (#{idx})?",
            "Provides structured progression of concepts culminating in practical mastery",
            "Acts as a placeholder with no learning outcomes",
            "Restricts students from taking assessments",
            "Replaces database persistence",
            "A",
            f"'{ct}' structures key lessons including '{lt}' into a progressive learning path."
        )),
    ]

    variant_idx = 1
    while len(generated) < needed_count and variant_idx < 500:
        ch_title, les = all_lessons[(variant_idx - 1) % len(all_lessons)]
        diff, builder = templates[(variant_idx - 1) % len(templates)]
        q_text, oa, ob, oc, od, ans, exp = builder(ch_title, les.title, variant_idx)
        if q_text not in existing_texts:
            existing_texts.add(q_text)
            generated.append({
                "question_text": q_text,
                "option_a": oa[:390], "option_b": ob[:390],
                "option_c": oc[:390], "option_d": od[:390],
                "correct_option": ans,
                "explanation": exp,
                "difficulty": diff,
                "module_name": ch_title[:190],
            })
        variant_idx += 1

    return generated


def ensure_course_question_bank(course, min_questions=70):
    """
    Ensures the given course has at least `min_questions` unique MCQs in CourseQuestionBank
    so that 20 quiz questions + 35 non-overlapping exam questions (and fresh sets on retakes)
    are always available.
    """
    existing = CourseQuestionBank.query.filter_by(course_id=course.id).all()
    if len(existing) >= min_questions:
        return existing

    existing_texts = {q.question_text for q in existing}
    needed = min_questions - len(existing)
    new_items = _build_syllabus_questions(course, existing_texts, needed)

    for item in new_items:
        q = CourseQuestionBank(
            course_id=course.id,
            question_text=item["question_text"],
            option_a=item["option_a"],
            option_b=item["option_b"],
            option_c=item["option_c"],
            option_d=item["option_d"],
            correct_option=item["correct_option"],
            explanation=item["explanation"],
            difficulty=item["difficulty"],
            module_name=item["module_name"],
            pool_type="bank",
        )
        db.session.add(q)

    db.session.commit()
    return CourseQuestionBank.query.filter_by(course_id=course.id).all()


def get_course_workflow_status(user_id, course):
    """
    Backend source-of-truth for Course -> 20-Q Quiz -> 35-Q Exam -> Certificate eligibility.
    """
    total_lessons = course.total_lessons()
    completed_lessons = LessonProgress.query.filter_by(
        user_id=user_id, course_id=course.id, is_completed=True
    ).count()
    lessons_pct = round((completed_lessons / total_lessons * 100), 1) if total_lessons > 0 else 0.0
    lessons_done = (total_lessons > 0 and completed_lessons >= total_lessons)

    quiz_attempts = CourseQuizAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, status='submitted'
    ).order_by(CourseQuizAttempt.submitted_at.desc()).all()
    quiz_passed = any(a.is_passed for a in quiz_attempts)

    exam_attempts = CourseExamAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, status='submitted'
    ).order_by(CourseExamAttempt.submitted_at.desc()).all()
    exam_passed = any(a.is_passed for a in exam_attempts)

    certificate = Certificate.query.filter_by(user_id=user_id, course_id=course.id).first()

    return {
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "lessons_pct": lessons_pct,
        "lessons_done": lessons_done,
        "quiz_unlocked": lessons_done,
        "quiz_attempts": quiz_attempts,
        "latest_quiz": quiz_attempts[0] if quiz_attempts else None,
        "quiz_passed": quiz_passed,
        "exam_unlocked": lessons_done and quiz_passed,
        "exam_attempts": exam_attempts,
        "latest_exam": exam_attempts[0] if exam_attempts else None,
        "exam_passed": exam_passed,
        "certificate": certificate,
        "certificate_unlocked": exam_passed and certificate is not None,
    }


def _shuffle_question_options(questions):
    """
    Creates randomized A/B/C/D option mapping for each question ID.
    Returns dict: { str(qid): {'A': orig_letter, 'B': orig_letter, 'C': orig_letter, 'D': orig_letter} }
    """
    option_map = {}
    letters = ['A', 'B', 'C', 'D']
    for q in questions:
        perm = letters[:]
        random.shuffle(perm)
        option_map[str(q.id)] = {
            'A': perm[0],
            'B': perm[1],
            'C': perm[2],
            'D': perm[3],
        }
    return option_map


def format_questions_for_attempt(questions, option_map):
    """Formats question objects with shuffled option text according to option_map."""
    formatted = []
    for q in questions:
        mapping = option_map.get(str(q.id), {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'})
        orig_texts = {
            'A': q.option_a,
            'B': q.option_b,
            'C': q.option_c,
            'D': q.option_d,
        }
        formatted.append({
            'id': q.id,
            'question_text': q.question_text,
            'difficulty': q.difficulty,
            'module_name': q.module_name,
            'option_a': orig_texts[mapping['A']],
            'option_b': orig_texts[mapping['B']],
            'option_c': orig_texts[mapping['C']],
            'option_d': orig_texts[mapping['D']],
        })
    return formatted


def start_course_quiz(user_id, course):
    """
    Creates a new 20-question randomized CourseQuizAttempt after verifying lesson completion.
    """
    status = get_course_workflow_status(user_id, course)
    if not status["quiz_unlocked"]:
        return None, "Complete 100% of course lessons first to unlock the Course Quiz."

    # Reuse existing in-progress attempt if present
    in_prog = CourseQuizAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, status='in_progress'
    ).first()
    if in_prog:
        q_ids = in_prog.get_question_ids()
        q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
        questions = [q_by_id[qid] for qid in q_ids if qid in q_by_id]
        opt_map = json.loads(in_prog.option_map_json) if in_prog.option_map_json else _shuffle_question_options(questions)
        return (in_prog, format_questions_for_attempt(questions, opt_map)), None

    bank = ensure_course_question_bank(course, min_questions=70)
    selected = random.sample(bank, min(QUIZ_QUESTION_COUNT, len(bank)))
    random.shuffle(selected)
    opt_map = _shuffle_question_options(selected)

    attempt = CourseQuizAttempt(
        user_id=user_id,
        course_id=course.id,
        question_ids_json=json.dumps([q.id for q in selected]),
        option_map_json=json.dumps(opt_map),
        total_questions=len(selected),
        status='in_progress',
    )
    db.session.add(attempt)
    db.session.commit()
    return (attempt, format_questions_for_attempt(selected, opt_map)), None


def submit_course_quiz(attempt, form_data, time_taken_seconds=0):
    """Grades a 20-question CourseQuizAttempt and prevents duplicate submission."""
    if attempt.status == 'submitted':
        return attempt, False  # Already submitted

    q_ids = attempt.get_question_ids()
    q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
    opt_map = json.loads(attempt.option_map_json) if attempt.option_map_json else {}

    score = 0
    answers = {}
    for qid in q_ids:
        q = q_by_id.get(qid)
        if not q:
            continue
        chosen_disp = str(form_data.get(f"q_{qid}", "")).strip().upper()
        answers[str(qid)] = chosen_disp
        mapping = opt_map.get(str(qid), {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'})
        chosen_orig = mapping.get(chosen_disp, "")
        if chosen_orig and chosen_orig == q.correct_option.strip().upper():
            score += 1

    total = len(q_ids) or 1
    pct = round((score / total) * 100.0, 1)
    passed = pct >= QUIZ_PASS_PERCENT

    attempt.answers_json = json.dumps(answers)
    attempt.score = score
    attempt.total_questions = total
    attempt.percentage = pct
    attempt.is_passed = passed
    attempt.time_taken_seconds = max(0, int(time_taken_seconds or 0))
    attempt.status = 'submitted'
    attempt.submitted_at = datetime.now(timezone.utc)

    note = Notification(
        user_id=attempt.user_id,
        title=f"Course Quiz {'Passed' if passed else 'Completed'}: {attempt.course.title}",
        message=f"You scored {score}/{total} ({pct}%). {'Final Examination (35 Questions) is now unlocked!' if passed else 'Score 50%+ to unlock the Final Examination.'}",
        link=f"/courses/{attempt.course.slug}"
    )
    db.session.add(note)
    db.session.commit()
    return attempt, True


def start_course_exam(user_id, course):
    """
    Starts a 35-question Final Examination:
    1. Verifies 100% lesson completion AND passed 20-question Quiz.
    2. Excludes ALL question IDs used in any quiz attempt for this course.
    3. Ensures different attempts generate different question sets where pool allows.
    """
    status = get_course_workflow_status(user_id, course)
    if not status["exam_unlocked"]:
        return None, "You must complete all lessons and pass the 20-question Course Quiz before taking the Final Examination."

    # Reuse existing in-progress exam attempt
    in_prog = CourseExamAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, status='in_progress'
    ).first()
    if in_prog:
        q_ids = in_prog.get_question_ids()
        q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
        questions = [q_by_id[qid] for qid in q_ids if qid in q_by_id]
        opt_map = json.loads(in_prog.option_map_json) if in_prog.option_map_json else _shuffle_question_options(questions)
        return (in_prog, format_questions_for_attempt(questions, opt_map)), None

    # Gather all quiz question IDs to EXCLUDE
    quiz_q_ids = set()
    for qa in CourseQuizAttempt.query.filter_by(user_id=user_id, course_id=course.id).all():
        quiz_q_ids.update(qa.get_question_ids())

    # Gather previous exam question IDs to prefer fresh questions on retakes
    prev_exam_attempts = CourseExamAttempt.query.filter_by(
        user_id=user_id, course_id=course.id, status='submitted'
    ).order_by(CourseExamAttempt.submitted_at.desc()).all()
    last_exam_q_ids = set(prev_exam_attempts[0].get_question_ids()) if prev_exam_attempts else set()

    # Ensure bank has enough questions so at least 35 non-quiz questions exist (and extra for retakes)
    min_needed = len(quiz_q_ids) + EXAM_QUESTION_COUNT + 25
    bank = ensure_course_question_bank(course, min_questions=max(75, min_needed))

    eligible = [q for q in bank if q.id not in quiz_q_ids]
    fresh_eligible = [q for q in eligible if q.id not in last_exam_q_ids]

    if len(fresh_eligible) >= EXAM_QUESTION_COUNT:
        candidate_pool = fresh_eligible
    else:
        # Mix fresh ones first, then top up from remaining non-quiz eligible questions
        candidate_pool = fresh_eligible + [q for q in eligible if q.id in last_exam_q_ids]

    # Balanced difficulty selection (easy, medium, hard)
    easy_q = [q for q in candidate_pool if q.difficulty == 'easy']
    med_q = [q for q in candidate_pool if q.difficulty == 'medium']
    hard_q = [q for q in candidate_pool if q.difficulty == 'hard']
    random.shuffle(easy_q)
    random.shuffle(med_q)
    random.shuffle(hard_q)

    selected = []
    selected.extend(easy_q[:10])
    selected.extend(med_q[:15])
    selected.extend(hard_q[:10])

    selected_ids = {q.id for q in selected}
    if len(selected) < EXAM_QUESTION_COUNT:
        remaining = [q for q in candidate_pool if q.id not in selected_ids]
        random.shuffle(remaining)
        selected.extend(remaining[:EXAM_QUESTION_COUNT - len(selected)])

    selected = selected[:EXAM_QUESTION_COUNT]
    random.shuffle(selected)
    opt_map = _shuffle_question_options(selected)

    attempt = CourseExamAttempt(
        user_id=user_id,
        course_id=course.id,
        attempt_number=len(prev_exam_attempts) + 1,
        question_ids_json=json.dumps([q.id for q in selected]),
        option_map_json=json.dumps(opt_map),
        total_questions=len(selected),
        total_marks=len(selected),
        unanswered_count=len(selected),
        duration_minutes=EXAM_DURATION_MINUTES,
        status='in_progress',
    )
    db.session.add(attempt)
    db.session.commit()
    return (attempt, format_questions_for_attempt(selected, opt_map)), None


def submit_course_exam(attempt, form_data, time_taken_seconds=0):
    """
    Evaluates a 35-question CourseExamAttempt, prevents duplicate submissions,
    marks course complete on pass, and issues personalized Certificate with
    Krishna Tiwari's signature.
    """
    if attempt.status == 'submitted':
        return attempt, False

    q_ids = attempt.get_question_ids()
    q_by_id = {q.id: q for q in CourseQuestionBank.query.filter(CourseQuestionBank.id.in_(q_ids)).all()}
    opt_map = json.loads(attempt.option_map_json) if attempt.option_map_json else {}

    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    answers = {}

    for qid in q_ids:
        q = q_by_id.get(qid)
        if not q:
            continue
        chosen_disp = str(form_data.get(f"q_{qid}", "")).strip().upper()
        answers[str(qid)] = chosen_disp
        if not chosen_disp:
            unanswered_count += 1
        else:
            mapping = opt_map.get(str(qid), {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'})
            chosen_orig = mapping.get(chosen_disp, "")
            if chosen_orig == q.correct_option.strip().upper():
                correct_count += 1
            else:
                incorrect_count += 1

    total = len(q_ids) or 35
    pct = round((correct_count / total) * 100.0, 1)
    passed = pct >= EXAM_PASS_PERCENT

    attempt.answers_json = json.dumps(answers)
    attempt.correct_count = correct_count
    attempt.incorrect_count = incorrect_count
    attempt.unanswered_count = unanswered_count
    attempt.total_questions = total
    attempt.score = correct_count
    attempt.total_marks = total
    attempt.percentage = pct
    attempt.is_passed = passed
    attempt.time_taken_seconds = max(0, int(time_taken_seconds or 0))
    attempt.status = 'submitted'
    attempt.submitted_at = datetime.now(timezone.utc)

    # On pass: mark Enrollment completed & generate personalized Certificate
    if passed:
        enrollment = Enrollment.query.filter_by(
            user_id=attempt.user_id, course_id=attempt.course_id
        ).first()
        if enrollment:
            enrollment.is_completed = True
            enrollment.completed_at = datetime.now(timezone.utc)

        user = User.query.get(attempt.user_id)
        existing_cert = Certificate.query.filter_by(
            user_id=attempt.user_id, course_id=attempt.course_id
        ).first()
        if not existing_cert:
            grade = "A+" if pct >= 85 else ("A" if pct >= 75 else "B+")
            cert_code = f"SE-{attempt.course_id:03d}-{uuid.uuid4().hex[:8].upper()}"
            cert = Certificate(
                certificate_code=cert_code,
                user_id=attempt.user_id,
                course_id=attempt.course_id,
                grade=grade,
                recipient_name=user.name if user else "Student",
                founder_name="KRISHNA TIWARI",
                exam_attempt_id=attempt.id,
            )
            db.session.add(cert)

        note = Notification(
            user_id=attempt.user_id,
            title=f"Final Exam Passed & Certificate Issued: {attempt.course.title}",
            message=f"Congratulations! You scored {correct_count}/{total} ({pct}%). Your official Certificate is ready to download.",
            link="/student/certificates"
        )
        db.session.add(note)
    else:
        note = Notification(
            user_id=attempt.user_id,
            title=f"Final Exam Result: {attempt.course.title}",
            message=f"You scored {correct_count}/{total} ({pct}%). Minimum {EXAM_PASS_PERCENT}% required to earn certificate. You can retake with a fresh question set.",
            link=f"/courses/{attempt.course.slug}"
        )
        db.session.add(note)

    db.session.commit()
    return attempt, True
