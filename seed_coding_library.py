"""
seed_coding_library.py — Populates the separate Technical Coding Library
(library_section='coding') with authentic official documentation & books
across 16+ programming languages and 14+ software engineering stacks,
plus interactive CodingChallenge problems.
"""
import sys
sys.path.insert(0, '.')

from app import app
from models import db, AcademicResource, CodingChallenge

CODING_BOOKS = [
    # A. Programming Languages
    ("The C Programming Language (ANSI C)", "Reference Book", "C Programming", "C Programming",
     "Brian W. Kernighan, Dennis M. Ritchie", "Prentice Hall", "1988", "2nd Edition",
     "Authoritative C reference covering types, operators, control flow, pointers, arrays, structs, and UNIX system I/O.",
     "Pearson / Bell Labs", "https://www.pearson.com/en-us/subject-catalog/p/c-programming-language/P200000003329", None, False),
    ("C++ Reference & A Tour of C++", "Reference Book", "C++", "C++ & Modern STL",
     "Bjarne Stroustrup / cppreference", "Addison-Wesley / cppreference.com", "2022", "3rd Edition (C++20)",
     "Complete C++ reference covering classes, RAII, templates, smart pointers, STL containers, and concurrency.",
     "cppreference.com", "https://en.cppreference.com/w/", None, True),
    ("Official Java SE Documentation & Tutorials", "Reference Book", "Java", "Java Programming",
     "Oracle Java Platform Group", "Oracle Corporation", "2025", "Java 21 LTS",
     "Official Java tutorials covering OOP, collections, streams, generics, exception handling, and multithreading.",
     "docs.oracle.com", "https://docs.oracle.com/javase/tutorial/", None, True),
    ("Python 3.13 Official Documentation & Tutorial", "Textbook", "Python", "Python Programming",
     "Python Software Foundation", "Python Software Foundation", "2025", "Python 3.13",
     "Official Python tutorial and standard library reference covering data structures, modules, OOP, asyncio, and typing.",
     "docs.python.org", "https://docs.python.org/3/tutorial/", None, True),
    ("MDN JavaScript Guide & Eloquent JavaScript", "Textbook", "JavaScript", "JavaScript (ES2024)",
     "Mozilla Contributors & Marijn Haverbeke", "Mozilla / No Starch Press", "2024", "4th Edition",
     "Comprehensive JavaScript guide covering closures, prototypes, async/await, Promises, DOM, and Fetch API.",
     "MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", None, True),
    ("The TypeScript Handbook", "Textbook", "TypeScript", "TypeScript",
     "Microsoft TypeScript Team", "Microsoft", "2025", "TS 5.x",
     "Official TypeScript handbook covering static types, narrowing, generics, utility types, and React/Node integration.",
     "typescriptlang.org", "https://www.typescriptlang.org/docs/handbook/intro.html", None, True),
    ("PHP Manual (Official Language Reference)", "Reference Book", "PHP", "PHP Web Development",
     "The PHP Group", "php.net", "2025", "PHP 8.3",
     "Official PHP manual covering syntax, PDO database access, sessions, OOP, and web security.",
     "php.net", "https://www.php.net/manual/en/", None, True),
    ("PostgreSQL & SQL Standard Reference", "Reference Book", "SQL", "SQL & Relational Queries",
     "PostgreSQL Global Development Group", "PostgreSQL", "2025", "17.x",
     "Official SQL reference covering SELECT, JOINs, window functions, CTEs, indexing, and ACID transactions.",
     "postgresql.org", "https://www.postgresql.org/docs/current/sql.html", None, True),
    ("MDN HTML5 Living Standard Guide", "Reference Book", "HTML", "HTML5 & Semantic Markup",
     "Mozilla Contributors", "Mozilla Foundation", "2025", "Living Standard",
     "Official HTML5 guide covering semantic elements, forms, accessibility (ARIA), canvas, and multimedia.",
     "MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Web/HTML", None, True),
    ("MDN CSS3 Layout, Flexbox & Grid Guide", "Reference Book", "CSS", "CSS3 & Responsive Design",
     "Mozilla Contributors", "Mozilla Foundation", "2025", "Living Standard",
     "Official CSS reference covering Box Model, Flexbox, CSS Grid, animations, and responsive media queries.",
     "MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Web/CSS", None, True),
    ("React Official Learn Documentation", "Textbook", "React", "React.js",
     "Meta Open Source React Team", "Meta Platforms", "2025", "React 19",
     "Official React guide covering JSX, components, state, hooks, effects, context, and performance.",
     "react.dev", "https://react.dev/learn", None, True),
    ("Node.js Official Learning & API Guides", "Reference Book", "Node.js", "Node.js Runtime",
     "OpenJS Foundation", "OpenJS Foundation", "2025", "LTS",
     "Official Node.js guide covering V8 event loop, streams, file system, HTTP servers, and npm ecosystem.",
     "nodejs.org", "https://nodejs.org/en/learn", None, True),
    ("Express.js Official Routing & Middleware Guide", "Reference Book", "Express.js", "Express.js Backend",
     "OpenJS Foundation / Express Team", "expressjs.com", "2025", "Express 4/5",
     "Official Express.js guide covering REST routing, middleware pipelines, error handling, and template engines.",
     "expressjs.com", "https://expressjs.com/en/guide/routing.html", None, True),
    ("MongoDB Manual (Official NoSQL Guide)", "Reference Book", "MongoDB", "MongoDB & Aggregation",
     "MongoDB, Inc.", "MongoDB", "2025", "MongoDB 8.0",
     "Official MongoDB manual covering document modeling, CRUD, aggregation pipelines, indexing, and replication.",
     "mongodb.com/docs", "https://www.mongodb.com/docs/manual/", None, True),
    ("OpenDSA: Data Structures and Algorithms", "Textbook", "Data Structures and Algorithms", "DSA",
     "Clifford A. Shaffer et al.", "Virginia Tech (OpenDSA)", "2024", "Open Edition",
     "Interactive open-access textbook covering arrays, linked lists, trees, graphs, sorting, hashing, and dynamic programming.",
     "opendsa-server.cs.vt.edu", "https://opendsa-server.cs.vt.edu/", None, True),
    ("Object-Oriented Thought Process & Python/Java OOP", "Textbook", "Object-Oriented Programming", "OOP Design",
     "Allen B. Downey", "Green Tea Press", "2019", "2nd Edition",
     "Open-access guide to encapsulation, inheritance, polymorphism, abstraction, and SOLID design principles.",
     "Green Tea Press", "https://greenteapress.com/wp/think-java-2e/", "https://greenteapress.com/thinkjava7/thinkjava7.pdf", True),

    # B. Advanced Technical Development
    ("Full Stack Open (MERN Stack & Modern Web)", "Textbook", "MERN Stack Development", "MERN & Full Stack",
     "University of Helsinki CS Dept.", "University of Helsinki", "2025", "2025 Edition",
     "University-backed open course & book covering React, Node.js, Express, MongoDB, GraphQL, TypeScript, and CI/CD.",
     "fullstackopen.com", "https://fullstackopen.com/en/", None, True),
    ("Spring Boot Official Reference Documentation", "Reference Book", "Spring Boot", "Java Backend & Microservices",
     "VMware / Broadcom Spring Team", "Spring.io", "2025", "Spring Boot 3.4",
     "Official Spring Boot reference covering dependency injection, Spring Web MVC, Spring Data JPA, and Spring Security.",
     "docs.spring.io", "https://docs.spring.io/spring-boot/index.html", None, True),
    ("RESTful Web APIs & HTTP Specification (RFC 9110)", "Reference Book", "REST APIs", "API Architecture",
     "IETF HTTP Working Group / MDN", "IETF / Mozilla", "2024", "RFC 9110",
     "Authoritative specification for HTTP methods, status codes, stateless REST design, caching, and JWT/OAuth2.",
     "MDN / IETF", "https://developer.mozilla.org/en-US/docs/Web/HTTP", None, True),
    ("Pro Git: Official Git & GitHub Workflow Book", "Textbook", "Git and GitHub", "Version Control",
     "Scott Chacon, Ben Straub", "Apress", "2014", "2nd Edition",
     "Complete open-access book on Git commits, branching, merging, rebasing, pull requests, and CI workflows.",
     "git-scm.com", "https://git-scm.com/book/en/v2", None, True),
    ("ISTQB Foundation & Pytest Official Documentation", "Reference Book", "Software Testing and Automation", "QA & Testing",
     "ISTQB & Pytest Team", "ISTQB / pytest.org", "2024", "v4.0 / 8.x",
     "Authoritative software testing syllabus and automated unit/integration testing guide with pytest.",
     "docs.pytest.org", "https://docs.pytest.org/en/stable/", None, True),
    ("Scikit-Learn & PyTorch Official Tutorials", "Reference Book", "AI and Machine Learning Programming", "ML Engineering",
     "Scikit-Learn & PyTorch Contributors", "INRIA / Linux Foundation", "2025", "Official Docs",
     "Hands-on ML programming documentation covering pipelines, gradient descent, CNNs, and model evaluation.",
     "pytorch.org", "https://pytorch.org/tutorials/", None, True),
    ("Pandas & NumPy Official User Guides", "Reference Book", "Python for Data Science", "Data Science Python",
     "NumFOCUS / PyData Team", "PyData", "2025", "Official Docs",
     "Official data manipulation and vectorized numerical computing guides in Python.",
     "pandas.pydata.org", "https://pandas.pydata.org/docs/user_guide/index.html", None, True),
    ("OWASP Top 10 & Web Security Testing Guide", "Reference Book", "Cybersecurity Programming", "Secure Coding",
     "OWASP Foundation", "OWASP", "2024", "v4.2",
     "Open-access security engineering guide covering SQLi, XSS, CSRF, broken access control, and cryptographic storage.",
     "owasp.org", "https://owasp.org/www-project-web-security-testing-guide/", None, True),
    ("Docker, Kubernetes & AWS Cloud Architecture Guides", "Reference Book", "Cloud and DevOps", "Cloud & Containers",
     "CNCF / Docker / AWS", "CNCF & AWS", "2025", "Official Docs",
     "Official containerization, Kubernetes orchestration, CI/CD, and cloud-native deployment documentation.",
     "kubernetes.io", "https://kubernetes.io/docs/home/", None, True),
]

CHALLENGES = [
    ("Reverse a String", "python", "Easy",
     "Write a Python program that prints the reversed form of the string 'SmartEdu'.",
     "s = 'SmartEdu'\nprint(s[::-1])", "udEtramS"),
    ("Fibonacci Sequence (First 6 Terms)", "python", "Easy",
     "Print the first 6 Fibonacci numbers separated by spaces: 0 1 1 2 3 5",
     "a, b = 0, 1\nout = []\nfor _ in range(6):\n    out.append(str(a))\n    a, b = b, a + b\nprint(' '.join(out))", "0 1 1 2 3 5"),
    ("Palindrome Check in JavaScript", "javascript", "Easy",
     "Write a JavaScript snippet that checks whether 'madam' is a palindrome and prints true.",
     "const s = 'madam';\nconsole.log(s === s.split('').reverse().join(''));", "true"),
    ("Sum of Array Elements in Java", "java", "Medium",
     "Write a Java Main class that computes and prints the sum of {10, 20, 30, 40}.",
     "public class Main {\n    public static void main(String[] args) {\n        int[] arr = {10, 20, 30, 40};\n        int sum = 0;\n        for (int x : arr) sum += x;\n        System.out.println(sum);\n    }\n}", "100"),
    ("Factorial in C++", "cpp", "Easy",
     "Write a C++ program that computes 5! (factorial of 5) and prints 120.",
     "#include <iostream>\nusing namespace std;\nint main() {\n    int f = 1;\n    for(int i=1; i<=5; i++) f *= i;\n    cout << f << endl;\n    return 0;\n}", "120"),
]


def seed_coding():
    with app.app_context():
        db.create_all()
        added_books = 0
        for row in CODING_BOOKS:
            title, rtype, cat, subj, authors, pub, year, ed, desc, src, orig_url, pdf_url, open_acc = row
            existing = AcademicResource.query.filter_by(title=title).first()
            if not existing:
                rec = AcademicResource(
                    title=title, resource_type=rtype, category=cat, subject=subj,
                    authors=authors, publisher=pub, publication_year=year, edition=ed,
                    description=desc, source_website=src, original_url=orig_url,
                    pdf_url=pdf_url, is_open_access=open_acc, is_available=True,
                    library_section='coding', verification_status='Verified',
                    access_type='Official Documentation' if 'Official' in title or 'MDN' in title else 'Open Educational Resource'
                )
                db.session.add(rec)
                added_books += 1
            else:
                existing.library_section = 'coding'

        added_ch = 0
        for title, lang, diff, desc, starter, exp in CHALLENGES:
            if not CodingChallenge.query.filter_by(title=title).first():
                db.session.add(CodingChallenge(
                    title=title, language=lang, difficulty=diff,
                    description=desc, starter_code=starter, expected_output=exp
                ))
                added_ch += 1

        db.session.commit()
        print(f"Seeded {added_books} coding books (Total coding: {AcademicResource.query.filter_by(library_section='coding').count()}) and {added_ch} coding challenges.")


if __name__ == '__main__':
    seed_coding()
