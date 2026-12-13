"""
services/book_notes_service.py — Builds complete 15-section chapter-wise
bilingual (English & Hindi) supplementary study notes grounded in each course's
syllabus, chapters, lessons, and quizzes.
Clearly labeled as AI-Generated Supplementary Notes (never presented as published books).
"""
from models import AcademicResource, Course


def build_coding_book_chapters(resource, lang="en"):
    """
    Produces a rich 15-section Technical Coding Book in Markdown (English or Hindi)
    covering setup, syntax, working code, output, debugging, projects, and interview Q&A.
    """
    title = resource.title
    subj = resource.subject or resource.category
    low = f"{title} {subj}".lower()

    if "python" in low:
        code_lang = "python"
        sample_code = (
            "def analyze_scores(scores):\n"
            "    avg = sum(scores) / len(scores)\n"
            "    passed = [s for s in scores if s >= 50]\n"
            "    return round(avg, 2), len(passed)\n\n"
            "avg, pass_cnt = analyze_scores([88, 42, 76, 95, 61])\n"
            "print(f'Average: {avg}, Passed: {pass_cnt}')"
        )
        sample_out = "Average: 72.4, Passed: 4"
        setup_cmd = "python --version && pip install virtualenv"
    elif "java" in low and "javascript" not in low:
        code_lang = "java"
        sample_code = (
            "public class Main {\n"
            "    public static int factorial(int n) {\n"
            "        return (n <= 1) ? 1 : n * factorial(n - 1);\n"
            "    }\n"
            "    public static void main(String[] args) {\n"
            "        System.out.println(\"5! = \" + factorial(5));\n"
            "    }\n"
            "}"
        )
        sample_out = "5! = 120"
        setup_cmd = "javac -version && java -version"
    elif "c++" in low:
        code_lang = "cpp"
        sample_code = (
            "#include <iostream>\n#include <vector>\nusing namespace std;\n"
            "int main() {\n"
            "    vector<int> nums = {10, 20, 30};\n"
            "    int sum = 0;\n"
            "    for (int x : nums) sum += x;\n"
            "    cout << \"Sum: \" << sum << endl;\n"
            "    return 0;\n"
            "}"
        )
        sample_out = "Sum: 60"
        setup_cmd = "g++ --version"
    elif "javascript" in low or "react" in low or "node" in low or "express" in low or "mern" in low:
        code_lang = "javascript"
        sample_code = (
            "const fetchUser = async (name) => {\n"
            "  return `Welcome, ${name} to ${'SmartEdu'.toUpperCase()}!`;\n"
            "};\n"
            "fetchUser('Krishna').then(console.log);"
        )
        sample_out = "Welcome, Krishna to SMARTEDU!"
        setup_cmd = "node -v && npm -v"
    elif "sql" in low or "database" in low:
        code_lang = "sql"
        sample_code = (
            "SELECT course_id, COUNT(*) AS total_students\n"
            "FROM enrollments\n"
            "GROUP BY course_id\n"
            "HAVING COUNT(*) >= 5\n"
            "ORDER BY total_students DESC;"
        )
        sample_out = "Returns courses with >= 5 enrolled students sorted descending."
        setup_cmd = "psql --version"
    else:
        code_lang = "html"
        sample_code = (
            "<section class=\"card\">\n"
            "  <h2>Smart Education Coding Lab</h2>\n"
            "  <p>Semantic HTML5 + Modern Responsive Layout</p>\n"
            "</section>"
        )
        sample_out = "Renders a clean semantic card section in the browser."
        setup_cmd = "Install VS Code + Live Server / Browser DevTools"

    if lang == "hi":
        return [
            ("1. संपूर्ण प्रोग्रामिंग पाठ्यक्रम (Complete Syllabus)",
             f"**{subj}** ({title}) के मुख्य मॉड्यूल:\n- **मॉड्यूल 1:** पर्यावरण सेटअप और बेसिक सिंटैक्स\n- **मॉड्यूल 2:** कंट्रोल फ्लो, फंक्शन और डेटा स्ट्रक्चर\n- **मॉड्यूल 3:** ऑब्जेक्ट-ओरिएंटेड डिज़ाइन और एरर हैंडलिंग\n- **मॉड्यूल 4:** रियल-वर्ल्ड प्रोजेक्ट्स, टेस्टिंग और इंटरव्यू तैयारी"),
            ("2. इंस्टॉलेशन और सेटअप (Environment Setup)",
             f"अपने सिस्टम पर डेवलपमेंट टूल जांचने के लिए टर्मिनल में चलाएँ:\n```bash\n{setup_cmd}\n```"),
            ("3. सिंटैक्स और मूल सिद्धांत (Syntax & Fundamentals)",
             f"{subj} में साफ और मॉड्यूलर कोड लिखने के लिए सही डेटा टाइप्स, वेरिएबल स्कोप और फंक्शन का उपयोग आवश्यक है।"),
            ("4. चरण-दर-चरण व्याख्या (Step-by-Step Explanation)",
             f"1. समस्या को छोटे-छोटे फंक्शन्स में बाँटें।\n2. इनपुट डेटा की सीमा और प्रकार की जांच करें।\n3. मुख्य एल्गोरिदम लागू करके आउटपुट प्रिंट करें।"),
            ("5. कार्यशील कोड उदाहरण (Working Code Example)",
             f"```{code_lang}\n{sample_code}\n```"),
            ("6. कोड आउटपुट और व्याख्या (Output & Walkthrough)",
             f"**अपेक्षित आउटपुट:**\n```text\n{sample_out}\n```\nयह प्रोग्राम डेटा को प्रोसेस करके सटीक परिणाम लौटाता है।"),
            ("7. शुरुआती से उन्नत अभ्यास (Beginner to Advanced)",
             "- **Beginner:** लूप्स, कंडीशन और स्ट्रिंग रिवर्सल।\n- **Intermediate:** रिकर्शन, फाइल हैंडलिंग और API कॉल।\n- **Advanced:** कॉनकरेंसी, कैशिंग और स्केलेबल आर्किटेक्चर।"),
            ("8. कोडिंग अभ्यास (Coding Exercises)",
             f"1. दिए गए उदाहरण को संशोधित करें ताकि वह यूजर इनपुट ले सके।\n2. {subj} में समय जटिलता $O(n)$ के साथ एक खोज फंक्शन लिखें।"),
            ("9. डिबगिंग और सामान्य त्रुटियाँ (Debugging & Common Errors)",
             "- **SyntaxError / Compile Error:** ब्रैकेट या सेमीकोलन की जांच करें।\n- **Null / Undefined Reference:** वैल्यू उपयोग करने से पहले जांचें।\n- **Off-by-one Loop Error:** `<=` बनाम `<` इंडेक्स सीमा जांचें।"),
            ("10. असाइनमेंट और कोडिंग चैलेंज (Assignments)",
             "Vision Lab के **Interactive Coding Sandbox** में जाकर कम से कम 3 कोडिंग चैलेंज हल करें और अपना आउटपुट मिलाएँ।"),
            ("11. मिनी प्रोजेक्ट्स (Mini Projects)",
             f"- {subj} का उपयोग करके **Student Grade Calculator CLI / Web Widget** बनाएँ।"),
            ("12. मेजर रियल-वर्ल्ड प्रोजेक्ट्स (Major Projects)",
             f"- {subj} पर आधारित **Full-Stack Task & Learning Analytics Portal** (Authentication + Database + REST API) बनाएँ।"),
            ("13. इंटरव्यू प्रश्न और उत्तर (Interview Q&A)",
             f"**प्र. {subj} में Time और Space Complexity क्यों महत्वपूर्ण है?**\nउ. बड़े डेटा पर प्रोग्राम की गति और मेमोरी प्रदर्शन सुनिश्चित करने के लिए।"),
            ("14. प्रैक्टिस MCQs (4 Options)",
             [{"question": f"{subj} में मॉड्यूलर कोड लिखने का मुख्य लाभ क्या है?", "a": "कोड पुन: उपयोग और आसान डिबगिंग", "b": "अधिक मेमोरी बर्बादी", "c": "धीमा निष्पादन", "d": "कोई नहीं", "correct": "A"}]),
            ("15. अध्याय पुनरावृत्ति नोट्स (Revision Notes)",
             f"✓ `{setup_cmd}` से सेटअप जांचें\n✓ कोड चलाकर आउटपुट सत्यापित करें\n✓ आम त्रुटियों से बचें।"),
        ]

    return [
        ("1. Complete Programming Syllabus",
         f"**{subj}** ({title}) covers:\n- **Module 1:** Environment Setup & Core Syntax\n- **Module 2:** Control Flow, Functions & Data Structures\n- **Module 3:** Modular / Object-Oriented Architecture & Error Handling\n- **Module 4:** Real-World Projects, Testing & Interview Prep"),
        ("2. Installation & Development Environment Setup",
         f"Verify your toolchain in terminal before coding:\n```bash\n{setup_cmd}\n```"),
        ("3. Syntax & Core Fundamentals",
         f"Mastering **{subj}** begins with strong typing/data models, clean control flow, and small single-purpose functions."),
        ("4. Step-by-Step Topic Explanation",
         f"1. Define clear input/output contracts.\n2. Break logic into reusable functions.\n3. Handle edge cases (empty inputs, nulls, boundary limits) explicitly."),
        ("5. Working Code Example",
         f"```{code_lang}\n{sample_code}\n```"),
        ("6. Code Output & Explanation",
         f"**Expected Output:**\n```text\n{sample_out}\n```\nThe code executes deterministically and demonstrates clean data transformation."),
        ("7. Beginner-to-Advanced Program Track",
         "| Level | Focus Area |\n|---|---|\n| Beginner | Variables, Loops, Functions, Arrays/Lists |\n| Intermediate | Recursion, File I/O, OOP, REST APIs |\n| Advanced | Concurrency, Caching, Testing, Production Deployment |"),
        ("8. Real-World Coding Exercises",
         f"1. Extend the example above to validate invalid inputs.\n2. Implement an $O(n)$ algorithm solving a practical problem in **{subj}**."),
        ("9. Debugging & Common Errors",
         "- **Off-by-one errors:** Check `<` vs `<=` loop bounds.\n- **Unhandled exceptions:** Wrap I/O and network calls in `try/catch` or `try/except`.\n- **Mutable shared state:** Avoid mutating inputs unexpectedly."),
        ("10. Assignments & Coding Challenges",
         "Open the **Interactive Coding Practice Sandbox** in Vision Lab to write, run, and verify your solutions against test outputs."),
        ("11. Mini Projects",
         f"- Build a **Student Performance & Grade Analyzer** using {subj}."),
        ("12. Major Real-World Projects",
         f"- Architect a production-grade **REST API & Analytics Dashboard** powered by {subj} with authentication and persistent storage."),
        ("13. Interview Questions & Answers",
         f"**Q: What makes code production-ready in {subj}?**\nA: Clear modularity, input validation, $O(n)$ or optimal algorithmic complexity, automated tests, and zero hardcoded secrets."),
        ("14. Practice MCQs (4 Options)",
         [{"question": f"Which practice best improves maintainability in {subj}?", "a": "Small single-purpose functions with automated tests", "b": "Duplicating logic everywhere", "c": "Ignoring all errors", "d": "Hardcoding credentials", "correct": "A"}]),
        ("15. Chapter Revision Notes",
         f"✓ Verify setup (`{setup_cmd}`)\n✓ Practice writing code without copy-pasting\n✓ Test edge cases in the Coding Sandbox."),
    ]


def find_matching_resource(course):
    """Finds the best verified AcademicResource textbook/reference for a given Course."""
    text = f"{course.title} {course.category} {course.discipline}".lower()
    keyword_map = [
        (["c++"], "A Tour of C++"),
        (["c programming", "c language"], "The C Programming Language"),
        (["java"], "Think Java"),
        (["python"], "Think Python"),
        (["javascript", "js"], "Eloquent JavaScript"),
        (["react", "mern"], "React Official Documentation"),
        (["node"], "Node.js Official API"),
        (["html", "css", "web", "full stack"], "MDN Web Docs"),
        (["algorithm", "dsa", "data structure"], "Introduction to Algorithms"),
        (["operating system", "os"], "Operating Systems: Three Easy Pieces"),
        (["database", "dbms", "sql"], "Database System Concepts"),
        (["network"], "Computer Networking"),
        (["cyber", "security", "hacking"], "NIST Cybersecurity Framework"),
        (["aws"], "AWS Well-Architected Framework"),
        (["azure"], "Microsoft Azure"),
        (["git", "devops", "docker", "kubernetes"], "Pro Git"),
        (["testing", "qa"], "ISTQB Certified Tester"),
        (["image", "vision", "opencv", "video"], "Digital Image Processing"),
        (["deep learning", "neural", "generative", "diffusion"], "Deep Learning"),
        (["machine learning", "ai", "artificial intelligence"], "Attention Is All You Need"),
        (["data science", "analytics", "statistics"], "An Introduction to Statistical Learning"),
        (["bpt", "physiotherapy", "anatomy", "physiology", "medical"], "Anatomy and Physiology 2e"),
        (["physics"], "University Physics Volume 1"),
        (["chemistry"], "Chemistry 2e"),
        (["biology", "biotech"], "Biology 2e"),
        (["math", "calculus"], "Calculus Volume 1"),
    ]
    for keys, title_frag in keyword_map:
        if any(k in text for k in keys):
            res = AcademicResource.query.filter(AcademicResource.title.ilike(f"%{title_frag}%")).first()
            if res:
                return res
    return AcademicResource.query.filter(AcademicResource.category.ilike(f"%{course.category}%")).first() or AcademicResource.query.first()


def build_15_section_chapter_notes(course_title, chapter_title, lesson_titles, raw_content, quiz_items, lang="en"):
    """
    Produces a structured 15-section study chapter in English or Hindi.
    Clearly marked as Supplementary Syllabus Notes.
    """
    topics_list = ", ".join(lesson_titles) if lesson_titles else chapter_title
    clean_raw = (raw_content or "").strip()

    if lang == "hi":
        return [
            ("1. परिचय (Introduction)",
             f"यह अध्याय '{chapter_title}' ({course_title}) के अंतर्गत आता है। इसमें मुख्य विषय शामिल हैं: {topics_list}। यह नोट्स छात्रों की स्वतंत्र पढ़ाई के लिए पाठ्यक्रम के अनुसार तैयार किए गए हैं।"),
            ("2. प्रमुख शब्दावली एवं परिभाषाएँ (Definitions)",
             f"• {chapter_title}: किसी प्रणाली या एल्गोरिदम की मूल संरचना और कार्यप्रणाली को समझाने वाला मुख्य मॉड्यूल।\n"
             f"• मॉड्यूलरीकरण (Modularization): जटिल समस्या को छोटे, स्वतंत्र और पुन: उपयोग योग्य भागों में बाँटना।\n"
             f"• जटिलता विश्लेषण (Complexity): समय (Time) और मेमोरी (Space) की खपत का मापन।"),
            ("3. विस्तृत व्याख्या (Detailed Explanations)",
             clean_raw if clean_raw else f"{chapter_title} में {topics_list} की अवधारणाओं को चरण-दर-चरण समझाया गया है।"),
            ("4. उप-विषय (Subtopics Covered)",
             "\n".join(f"• {lt}" for lt in (lesson_titles or [chapter_title]))),
            ("5. महत्वपूर्ण अवधारणाएँ (Important Concepts)",
             f"• इनपुट डेटा की सही जांच (Validation) और सीमा स्थितियाँ (Edge Cases) संभालना।\n• {chapter_title} के मुख्य सिद्धांतों को कोड व वास्तविक उदाहरणों से जोड़कर समझना।"),
            ("6. सूत्र एवं व्युत्पत्ति (Formulas & Derivations)",
             "• समय जटिलता (Time Complexity): T(n) = O(f(n)) — इनपुट आकार n बढ़ने पर निष्पादन समय की वृद्धि।\n• स्थान जटिलता (Space Complexity): S(n) = O(g(n)) — अतिरिक्त मेमोरी आवश्यकता।"),
            ("7. आरेख एवं प्रवाह (Diagrams & Flow)",
             "[इनपुट / डेटा]  --->  [प्रोसेसिंग मॉड्यूल: " + chapter_title + "]  --->  [सत्यापित आउटपुट]"),
            ("8. हल किए गए उदाहरण (Solved Examples)",
             f"उदाहरण: '{chapter_title}' के सिद्धांत का उपयोग करके एक मानक समस्या को हल करने के लिए पहले इनपुट परिभाषित करें, फिर मुख्य एल्गोरिदम लागू करें, और अंत में आउटपुट को Edge Cases पर जांचें।"),
            ("9. व्यावहारिक अनुप्रयोग (Practical Applications)",
             f"• सॉफ्टवेयर इंजीनियरिंग, वेब सिस्टम, डेटा एनालिटिक्स और एआई पाइपलाइन में {chapter_title} का सीधा उपयोग होता है।"),
            ("10. महत्वपूर्ण परीक्षा प्रश्न (Important Exam Questions)",
             f"1. {chapter_title} के मुख्य सिद्धांत और इसके व्यावहारिक महत्व की व्याख्या करें।\n2. {topics_list} से जुड़े प्रमुख लाभ और सीमाएँ लिखें।"),
            ("11. लघु उत्तरीय प्रश्न (Short-Answer Questions)",
             f"प्र. {chapter_title} का मुख्य उद्देश्य क्या है?\nउ. यह '{course_title}' में समस्याओं को व्यवस्थित, तेज और सुरक्षित तरीके से हल करने का आधार प्रदान करता है।"),
            ("12. दीर्घ उत्तरीय प्रश्न (Long-Answer Questions)",
             f"प्र. {chapter_title} की कार्यप्रणाली को चरण-दर-चरण उदाहरण सहित समझाइए।\nउ. (परिचय -> मुख्य संरचना -> उदाहरण -> जटिलता/लाभ -> निष्कर्ष के रूप में उत्तर लिखें।)"),
            ("13. बहुविकल्पीय प्रश्न (4-Option MCQs)",
             quiz_items if quiz_items else [
                 {"question": f"'{chapter_title}' किस पाठ्यक्रम का भाग है?", "a": course_title, "b": "असंबंधित विषय", "c": "प्राथमिक कला", "d": "कोई नहीं", "correct": "A"}
             ]),
            ("14. अध्याय सारांश (Chapter Summary)",
             f"इस अध्याय में हमने '{chapter_title}' के अंतर्गत {topics_list} की मूल परिभाषाएँ, सिद्धांत, सूत्र और व्यावहारिक उपयोग सीखे।"),
            ("15. त्वरित पुनरावृत्ति बिंदु (Revision Points)",
             f"✓ सभी परिभाषाएँ दोहराएँ\n✓ {chapter_title} के मुख्य सूत्र व कोड लिखकर अभ्यास करें\n✓ अंत में दिए गए MCQs हल करें।"),
        ]

    return [
        ("1. Introduction",
         f"This chapter covers '{chapter_title}' as part of '{course_title}'. Key topics include: {topics_list}. These supplementary notes are structured for independent self-study."),
        ("2. Definitions of Important Terms",
         f"• {chapter_title}: Core module defining key abstractions, workflows, and engineering principles.\n"
         f"• Abstraction & Modularity: Isolating complex implementation details behind clean interfaces.\n"
         f"• Computational Efficiency: Evaluating runtime and memory scaling as input size grows."),
        ("3. Detailed Topic Explanations",
         clean_raw if clean_raw else f"In '{chapter_title}', we examine {topics_list} step by step with theoretical foundations and practical workflows."),
        ("4. Subtopics Covered",
         "\n".join(f"• {lt}" for lt in (lesson_titles or [chapter_title]))),
        ("5. Important Concepts",
         f"• Always validate inputs and boundary conditions before executing core logic in {chapter_title}.\n• Connect theoretical invariants to concrete implementations."),
        ("6. Formulas & Derivations",
         "• Asymptotic Time Complexity: T(n) = O(f(n)) — upper bound on execution steps.\n• Space Complexity: S(n) = O(g(n)) — auxiliary memory footprint."),
        ("7. Diagrams & Architecture Flow",
         "[Input / Raw State]  --->  [Core Processing: " + chapter_title + "]  --->  [Verified Output]"),
        ("8. Solved Examples",
         f"Example: To solve a standard problem in '{chapter_title}', (1) define input constraints, (2) apply the primary algorithm/rule, and (3) verify edge cases and complexity."),
        ("9. Practical Applications",
         f"• Concepts from '{chapter_title}' power production software systems, scalable backends, data pipelines, and real-world engineering applications."),
        ("10. Important Exam Questions",
         f"1. Explain the architecture and core principles of '{chapter_title}'.\n2. Compare key trade-offs, advantages, and limitations in {topics_list}."),
        ("11. Short-Answer Questions",
         f"Q: What is the primary objective of '{chapter_title}'?\nA: It establishes foundational competence in {topics_list} for building reliable, efficient solutions in {course_title}."),
        ("12. Long-Answer Questions",
         f"Q: Describe the complete workflow of '{chapter_title}' with a practical example.\nA: Structure your answer as: Definition -> Step-by-Step Mechanism -> Worked Example -> Complexity/Trade-offs -> Conclusion."),
        ("13. Multiple-Choice Questions (4 Options)",
         quiz_items if quiz_items else [
             {"question": f"Which course curriculum includes '{chapter_title}'?", "a": course_title, "b": "Unrelated Subject", "c": "Primary Drawing", "d": "None", "correct": "A"}
         ]),
        ("14. Chapter Summary",
         f"In this chapter we covered '{chapter_title}' ({topics_list}), including core definitions, step-by-step explanations, formulas, solved examples, and exam questions."),
        ("15. Quick Revision Points",
         f"✓ Review key definitions and formulas\n✓ Trace worked examples by hand\n✓ Complete the chapter MCQs and Course Quiz."),
    ]
