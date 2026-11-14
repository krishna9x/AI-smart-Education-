"""
seed_200_courses.py — Populates 200+ technical courses into SmartEdu LMS database.
Run: python seed_200_courses.py
"""
import sys
import re
sys.path.insert(0, '.')

from app import app
from models import db, Course, Chapter, Lesson, User
from datetime import datetime, timezone


def slugify(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')[:100]


# -------------------------------------------------------------------------
# MASTER COURSE LIST: (title, category, discipline, level, hours, description)
# -------------------------------------------------------------------------
COURSES = [
    # ── PROGRAMMING LANGUAGES ────────────────────────────────────────────
    ("C Programming Fundamentals", "Programming Languages", "Computer Science", "Beginner", 25,
     "Learn C from scratch: variables, loops, functions, pointers, structs, file I/O, and memory management with hands-on programs."),
    ("C++ Object-Oriented Programming", "Programming Languages", "Computer Science", "Intermediate", 30,
     "Master C++ OOP: classes, inheritance, polymorphism, templates, STL, smart pointers and modern C++17/20 features."),
    ("Java Complete Bootcamp", "Programming Languages", "Computer Science", "Beginner", 40,
     "Full Java course: OOP, collections, generics, streams, multithreading, JDBC and Spring Boot basics."),
    ("Python for Beginners", "Programming Languages", "Computer Science", "Beginner", 20,
     "Python fundamentals: syntax, data types, control flow, functions, file handling and intro to libraries like NumPy."),
    ("Advanced Python Programming", "Programming Languages", "Computer Science", "Advanced", 30,
     "Advanced Python: decorators, generators, metaclasses, asyncio, type hints, testing and performance optimization."),
    ("JavaScript Essentials", "Programming Languages", "Computer Science", "Beginner", 25,
     "JavaScript from zero: DOM, ES6+, closures, promises, async/await, fetch API and browser APIs."),
    ("TypeScript Masterclass", "Programming Languages", "Computer Science", "Intermediate", 22,
     "TypeScript in depth: type system, interfaces, generics, decorators, modules and TS with React and Node."),
    ("Go Programming Language", "Programming Languages", "Computer Science", "Intermediate", 25,
     "Learn Go: goroutines, channels, interfaces, error handling, standard library and building concurrent web services."),
    ("Rust Systems Programming", "Programming Languages", "Computer Science", "Advanced", 30,
     "Rust from basics to advanced: ownership, borrowing, lifetimes, traits, async Rust and systems-level programming."),
    ("PHP Web Development", "Programming Languages", "Computer Science", "Beginner", 22,
     "PHP fundamentals: syntax, arrays, functions, OOP, MySQLi, PDO, sessions, cookies and building dynamic websites."),
    ("Ruby on Rails", "Programming Languages", "Computer Science", "Intermediate", 28,
     "Build web apps with Ruby on Rails: MVC, ActiveRecord, migrations, RESTful routes, authentication and deployment."),
    ("Swift iOS Development", "Programming Languages", "Computer Science", "Intermediate", 30,
     "iOS development with Swift: UIKit, SwiftUI, Auto Layout, networking, CoreData, and publishing to App Store."),
    ("Kotlin for Android", "Programming Languages", "Computer Science", "Intermediate", 28,
     "Android development with Kotlin: Activities, Fragments, Jetpack Compose, Room, Retrofit and Coroutines."),
    ("Scala Programming", "Programming Languages", "Computer Science", "Advanced", 25,
     "Scala for functional and OOP programming: pattern matching, collections, Akka actors, Spark integration."),
    ("R Programming for Data Science", "Programming Languages", "Computer Science", "Beginner", 20,
     "R programming: vectors, data frames, ggplot2 visualization, statistical modeling and machine learning with caret."),
    ("MATLAB Engineering", "Programming Languages", "Computer Science", "Intermediate", 22,
     "MATLAB for engineers: matrices, plotting, signal processing, Simulink and numerical methods."),
    ("Shell Scripting and Bash", "Programming Languages", "Computer Science", "Beginner", 15,
     "Linux shell scripting: bash syntax, variables, loops, functions, pipes, cron jobs and automation scripts."),
    ("PowerShell Automation", "Programming Languages", "Computer Science", "Intermediate", 18,
     "Windows PowerShell: cmdlets, scripts, pipeline, modules, Active Directory automation and DevOps workflows."),
    ("Assembly Language Programming", "Programming Languages", "Computer Science", "Advanced", 20,
     "x86 assembly: registers, memory addressing, arithmetic, system calls, linking with C and reverse engineering basics."),
    ("Perl Scripting", "Programming Languages", "Computer Science", "Intermediate", 15,
     "Perl for text processing: regular expressions, file I/O, modules, CGI scripts and bioinformatics applications."),

    # ── WEB DEVELOPMENT ──────────────────────────────────────────────────
    ("HTML5 and CSS3 Complete", "Web Development", "Computer Science", "Beginner", 20,
     "Build websites with HTML5 semantic elements and CSS3: Flexbox, Grid, animations, transitions and forms."),
    ("Bootstrap 5 Framework", "Web Development", "Computer Science", "Beginner", 15,
     "Responsive UI with Bootstrap 5: grid, components, utilities, navbar, modals and customizing with Sass."),
    ("Tailwind CSS Masterclass", "Web Development", "Computer Science", "Intermediate", 18,
     "Tailwind CSS utility-first design: responsive layouts, dark mode, animations and creating custom design systems."),
    ("Responsive Web Design", "Web Development", "Computer Science", "Beginner", 15,
     "Build mobile-first responsive websites using CSS media queries, Flexbox, Grid and modern layout techniques."),
    ("React.js Complete Guide", "Web Development", "Computer Science", "Intermediate", 35,
     "React from basics to advanced: hooks, context, Redux, React Router, performance optimization and testing."),
    ("Angular Framework", "Web Development", "Computer Science", "Intermediate", 32,
     "Angular complete: components, services, RxJS, routing, forms, HTTP client, testing and deploying Angular apps."),
    ("Vue.js Development", "Web Development", "Computer Science", "Intermediate", 28,
     "Vue 3 complete: Composition API, Pinia, Vue Router, Vite, component architecture and full-stack integration."),
    ("Next.js Full Stack", "Web Development", "Computer Science", "Intermediate", 30,
     "Next.js: SSR, SSG, ISR, App Router, API routes, authentication, database integration and Vercel deployment."),
    ("Node.js Backend Development", "Web Development", "Computer Science", "Intermediate", 30,
     "Node.js for backend: event loop, streams, fs module, Express, authentication, REST APIs and microservices."),
    ("Express.js API Development", "Web Development", "Computer Science", "Intermediate", 22,
     "Build scalable APIs with Express.js: routing, middleware, error handling, JWT auth, testing and MongoDB integration."),
    ("Django Web Framework", "Web Development", "Computer Science", "Intermediate", 28,
     "Django full-stack: models, views, templates, forms, auth, REST Framework, Celery and deployment on AWS."),
    ("Flask Web Development", "Web Development", "Computer Science", "Intermediate", 22,
     "Flask micro-framework: routing, Jinja2 templates, SQLAlchemy, Blueprints, Flask-Login and deploying with Gunicorn."),
    ("Spring Boot Java", "Web Development", "Computer Science", "Intermediate", 32,
     "Spring Boot: REST APIs, JPA, Security, testing, microservices with Spring Cloud and Docker deployment."),
    ("Laravel PHP Framework", "Web Development", "Computer Science", "Intermediate", 28,
     "Laravel: Eloquent ORM, Blade templates, authentication, queues, broadcasting and building SaaS applications."),
    ("ASP.NET Core", "Web Development", "Computer Science", "Intermediate", 30,
     "ASP.NET Core: MVC, Razor Pages, Entity Framework, Identity, Blazor, SignalR and Azure deployment."),
    ("GraphQL API Design", "Web Development", "Computer Science", "Intermediate", 20,
     "GraphQL: schemas, resolvers, queries, mutations, subscriptions, authentication and Apollo Client integration."),
    ("REST API Development", "Web Development", "Computer Science", "Intermediate", 18,
     "Design and build REST APIs: HTTP methods, status codes, versioning, pagination, security and documentation."),
    ("Progressive Web Apps", "Web Development", "Computer Science", "Intermediate", 18,
     "Build PWAs: service workers, Web App Manifest, push notifications, offline support and performance best practices."),
    ("Web Performance Optimization", "Web Development", "Computer Science", "Advanced", 20,
     "Optimize web performance: Core Web Vitals, lazy loading, code splitting, caching, CDN and Lighthouse audits."),
    ("WebSockets and Real-Time Web", "Web Development", "Computer Science", "Intermediate", 18,
     "Real-time web apps with WebSockets, Socket.IO, server-sent events and building live chat and notification systems."),

    # ── FULL STACK & FRAMEWORKS ───────────────────────────────────────────
    ("MERN Stack Development", "Full Stack Development", "Computer Science", "Intermediate", 45,
     "Complete MERN stack: MongoDB, Express, React and Node.js with JWT auth, Redux, deployment and project building."),
    ("MEAN Stack Development", "Full Stack Development", "Computer Science", "Intermediate", 40,
     "MEAN stack: MongoDB, Express, Angular and Node.js with TypeScript, RxJS, authentication and cloud deployment."),
    ("LAMP Stack Development", "Full Stack Development", "Computer Science", "Beginner", 30,
     "LAMP stack: Linux, Apache, MySQL and PHP — setup, database design, session management and deployment."),
    ("Full Stack with Django and React", "Full Stack Development", "Computer Science", "Intermediate", 38,
     "Full-stack with Django REST Framework backend and React frontend: JWT auth, Redux, deployment on AWS/Heroku."),
    ("JAMstack Architecture", "Full Stack Development", "Computer Science", "Intermediate", 22,
     "JAMstack: Gatsby, Next.js, headless CMS (Contentful/Sanity), Netlify functions and global CDN deployment."),
    ("Microservices Architecture", "Full Stack Development", "Computer Science", "Advanced", 30,
     "Design and build microservices: API gateway, service discovery, circuit breakers, event-driven and Docker/K8s."),
    ("Serverless Computing", "Full Stack Development", "Computer Science", "Intermediate", 22,
     "Serverless with AWS Lambda, Azure Functions, Google Cloud Functions, event triggers and cost optimization."),
    ("API Design and Architecture", "Full Stack Development", "Computer Science", "Intermediate", 20,
     "API design principles: REST, GraphQL, gRPC, versioning, rate limiting, security and developer experience."),

    # ── DATABASES ────────────────────────────────────────────────────────
    ("SQL Fundamentals", "Database Systems", "Computer Science", "Beginner", 20,
     "SQL from scratch: SELECT, JOIN, GROUP BY, subqueries, indexes, views, stored procedures and query optimization."),
    ("Advanced SQL and Query Optimization", "Database Systems", "Computer Science", "Advanced", 22,
     "Advanced SQL: window functions, CTEs, execution plans, index strategies, partitioning and performance tuning."),
    ("MySQL Complete Course", "Database Systems", "Computer Science", "Beginner", 22,
     "MySQL: installation, schema design, CRUD, transactions, stored procedures, triggers, replication and backup."),
    ("PostgreSQL Administration", "Database Systems", "Computer Science", "Intermediate", 25,
     "PostgreSQL: advanced data types, JSONB, full-text search, PL/pgSQL, extensions, replication and performance."),
    ("MongoDB NoSQL Database", "Database Systems", "Computer Science", "Intermediate", 22,
     "MongoDB: documents, collections, CRUD, aggregation pipeline, indexing, schema design, Atlas and Mongoose ODM."),
    ("Redis Caching and Data Structures", "Database Systems", "Computer Science", "Intermediate", 18,
     "Redis: data structures, pub/sub, transactions, persistence, clustering, caching strategies and Lua scripting."),
    ("Database Design and Normalization", "Database Systems", "Computer Science", "Intermediate", 20,
     "Database design: ER diagrams, normalization (1NF-BCNF), functional dependencies, schema design and optimization."),
    ("DBMS Theory and Concepts", "Database Systems", "Computer Science", "Beginner", 25,
     "DBMS fundamentals: relational model, SQL, transactions, concurrency control, recovery and distributed databases."),
    ("Data Warehousing and ETL", "Database Systems", "Computer Science", "Advanced", 25,
     "Data warehouse design: star/snowflake schema, ETL pipelines, OLAP, data marts, Redshift and BigQuery."),
    ("Firebase Realtime Database", "Database Systems", "Computer Science", "Beginner", 15,
     "Firebase: Realtime Database, Firestore, Authentication, Storage, Cloud Functions and security rules."),
    ("Elasticsearch Search Engine", "Database Systems", "Computer Science", "Advanced", 20,
     "Elasticsearch: indexing, search queries, aggregations, Kibana, Logstash (ELK stack) and production deployment."),
    ("Apache Cassandra", "Database Systems", "Computer Science", "Advanced", 22,
     "Cassandra: data model, CQL, partitioning, replication, consistency, compaction and high-availability setup."),
    ("Oracle Database Fundamentals", "Database Systems", "Computer Science", "Intermediate", 25,
     "Oracle DB: SQL*Plus, PL/SQL, packages, cursors, triggers, performance tuning and Oracle DBA fundamentals."),
    ("SQLite for Application Development", "Database Systems", "Computer Science", "Beginner", 12,
     "SQLite: embedded database usage in Python, mobile apps and web applications with ACID transactions."),
    ("PL/SQL Programming", "Database Systems", "Computer Science", "Intermediate", 20,
     "Oracle PL/SQL: procedures, functions, triggers, cursors, collections, exception handling and dynamic SQL."),

    # ── DATA SCIENCE & ANALYTICS ─────────────────────────────────────────
    ("Data Science with Python", "Data Science & Analytics", "Computer Science", "Intermediate", 35,
     "Full data science pipeline: Python, Pandas, NumPy, Matplotlib, Seaborn, ML models and project deployment."),
    ("Machine Learning Fundamentals", "Artificial Intelligence", "Computer Science", "Intermediate", 35,
     "ML algorithms: regression, classification, clustering, SVM, decision trees, ensemble methods and model evaluation."),
    ("Deep Learning and Neural Networks", "Artificial Intelligence", "Computer Science", "Advanced", 40,
     "Deep learning: feedforward, CNNs, RNNs, LSTMs, GANs, transformers with TensorFlow and PyTorch."),
    ("Natural Language Processing", "Artificial Intelligence", "Computer Science", "Advanced", 32,
     "NLP: tokenization, embeddings, sentiment analysis, NER, transformers, BERT, GPT fine-tuning and text generation."),
    ("Computer Vision with OpenCV", "Artificial Intelligence", "Computer Science", "Intermediate", 28,
     "Computer vision: image processing, object detection, YOLO, face recognition, semantic segmentation and OpenCV."),
    ("Generative AI and LLMs", "Artificial Intelligence", "Computer Science", "Advanced", 30,
     "Generative AI: prompt engineering, fine-tuning LLMs, RAG, vector databases, LangChain and deploying AI apps."),
    ("AI Agents Development", "Artificial Intelligence", "Computer Science", "Advanced", 25,
     "Build AI agents: tool use, planning, memory, multi-agent systems, AutoGen, LangGraph and agentic workflows."),
    ("Data Analytics with Pandas", "Data Science & Analytics", "Computer Science", "Beginner", 22,
     "Pandas for data analysis: DataFrames, data cleaning, merging, groupby, time series and EDA workflows."),
    ("NumPy and Scientific Computing", "Data Science & Analytics", "Computer Science", "Beginner", 18,
     "NumPy: arrays, broadcasting, linear algebra, FFT, random, and integration with SciPy for scientific computing."),
    ("Matplotlib and Data Visualization", "Data Science & Analytics", "Computer Science", "Beginner", 16,
     "Data visualization: Matplotlib, Seaborn, Plotly, interactive dashboards and storytelling with charts."),
    ("Power BI Desktop", "Data Science & Analytics", "Computer Science", "Beginner", 20,
     "Power BI: data import, DAX formulas, relationships, interactive dashboards, reports and publishing to service."),
    ("Tableau Data Analytics", "Data Science & Analytics", "Computer Science", "Beginner", 18,
     "Tableau: data connections, calculated fields, LOD expressions, dashboards and storytelling for business analytics."),
    ("Apache Spark Big Data", "Data Science & Analytics", "Computer Science", "Advanced", 28,
     "Apache Spark: RDDs, DataFrames, Spark SQL, MLlib, Structured Streaming and cluster deployment on YARN/Kubernetes."),
    ("Statistical Analysis for Data Science", "Data Science & Analytics", "Computer Science", "Intermediate", 22,
     "Statistics for DS: probability, distributions, hypothesis testing, regression, Bayesian inference and A/B testing."),
    ("Time Series Analysis", "Data Science & Analytics", "Computer Science", "Intermediate", 22,
     "Time series: ARIMA, SARIMA, Prophet, LSTM forecasting, feature engineering and business forecasting use cases."),

    # ── AI/ML SPECIALIZATIONS ─────────────────────────────────────────────
    ("Reinforcement Learning", "Artificial Intelligence", "Computer Science", "Advanced", 28,
     "RL algorithms: Q-learning, Deep Q-Network, PPO, A3C, policy gradients, OpenAI Gym and game-playing agents."),
    ("Transfer Learning and Fine-Tuning", "Artificial Intelligence", "Computer Science", "Advanced", 22,
     "Transfer learning: pretrained models, fine-tuning, domain adaptation, few-shot learning and model distillation."),
    ("Prompt Engineering for LLMs", "Artificial Intelligence", "Computer Science", "Intermediate", 18,
     "Prompt engineering: zero-shot, few-shot, chain-of-thought, ReAct, structured output and advanced prompting techniques."),
    ("Hugging Face Transformers", "Artificial Intelligence", "Computer Science", "Advanced", 25,
     "Hugging Face: loading models, tokenizers, Trainer API, datasets, fine-tuning BERT/GPT2 and deploying to Hub."),
    ("TensorFlow Complete Course", "Artificial Intelligence", "Computer Science", "Intermediate", 30,
     "TensorFlow 2.x: Keras API, CNNs, RNNs, model optimization, TFLite, TF Serving and GCP AI Platform."),
    ("PyTorch Deep Learning", "Artificial Intelligence", "Computer Science", "Intermediate", 30,
     "PyTorch: tensors, autograd, datasets, DataLoader, CNNs, training loops, ONNX export and distributed training."),
    ("Scikit-Learn Machine Learning", "Artificial Intelligence", "Computer Science", "Intermediate", 22,
     "Scikit-Learn: preprocessing, pipelines, cross-validation, hyperparameter tuning, model selection and deployment."),
    ("MLOps and Model Deployment", "Artificial Intelligence", "Computer Science", "Advanced", 25,
     "MLOps: ML pipelines, experiment tracking (MLflow), model registry, CI/CD for ML, monitoring and drift detection."),
    ("Federated Learning and Privacy AI", "Artificial Intelligence", "Computer Science", "Advanced", 20,
     "Federated learning: privacy-preserving ML, differential privacy, secure aggregation and applications in healthcare."),
    ("AI Ethics and Responsible AI", "Artificial Intelligence", "Computer Science", "Intermediate", 15,
     "Responsible AI: bias detection, fairness metrics, explainability, GDPR compliance and ethical AI frameworks."),

    # ── DSA & CS FUNDAMENTALS ─────────────────────────────────────────────
    ("Data Structures and Algorithms", "CS Fundamentals", "Computer Science", "Intermediate", 40,
     "DSA complete: arrays, linked lists, stacks, queues, trees, graphs, sorting, searching and algorithm analysis."),
    ("Algorithm Design and Analysis", "CS Fundamentals", "Computer Science", "Advanced", 30,
     "Advanced algorithms: divide and conquer, greedy, dynamic programming, NP-completeness and approximation algorithms."),
    ("Competitive Programming", "CS Fundamentals", "Computer Science", "Advanced", 35,
     "Competitive coding: problem solving patterns, math, number theory, geometry, graph algorithms and contest strategies."),
    ("Graph Theory and Algorithms", "CS Fundamentals", "Computer Science", "Advanced", 25,
     "Graph algorithms: BFS, DFS, Dijkstra, Bellman-Ford, Floyd-Warshall, MST, network flow and graph coloring."),
    ("Dynamic Programming Mastery", "CS Fundamentals", "Computer Science", "Advanced", 25,
     "DP: memoization, tabulation, knapsack, LCS, LIS, matrix chain multiplication, interval and tree DP."),
    ("Operating Systems", "CS Fundamentals", "Computer Science", "Intermediate", 30,
     "OS concepts: process management, scheduling, memory management, virtual memory, file systems and I/O subsystems."),
    ("Computer Networks", "CS Fundamentals", "Computer Science", "Intermediate", 28,
     "Networking: OSI/TCP-IP model, protocols (HTTP, DNS, DHCP), routing, switching, subnetting and network security."),
    ("Computer Organization and Architecture", "CS Fundamentals", "Computer Science", "Intermediate", 28,
     "COA: digital logic, CPU design, instruction sets, pipelining, memory hierarchy, I/O and parallel architectures."),
    ("Theory of Computation", "CS Fundamentals", "Computer Science", "Advanced", 25,
     "TOC: automata theory, regular languages, CFGs, pushdown automata, Turing machines, decidability and complexity."),
    ("Compiler Design", "CS Fundamentals", "Computer Science", "Advanced", 25,
     "Compiler construction: lexical analysis, parsing, semantic analysis, intermediate code, optimization and code gen."),
    ("Computer Graphics", "CS Fundamentals", "Computer Science", "Intermediate", 22,
     "Computer graphics: rasterization, OpenGL, 3D transformations, lighting, texture mapping, ray tracing and WebGL."),
    ("Digital Logic Design", "CS Fundamentals", "Computer Science", "Beginner", 22,
     "Digital logic: Boolean algebra, logic gates, combinational/sequential circuits, flip-flops, FSM and VHDL basics."),
    ("Discrete Mathematics for CS", "CS Fundamentals", "Computer Science", "Intermediate", 22,
     "Discrete math: sets, relations, functions, graph theory, combinatorics, proof techniques and number theory."),
    ("Linear Algebra for Machine Learning", "CS Fundamentals", "Computer Science", "Intermediate", 20,
     "Linear algebra: vectors, matrices, eigenvalues, SVD, PCA and applications in ML and data science."),
    ("Probability and Statistics for CS", "CS Fundamentals", "Computer Science", "Intermediate", 20,
     "Probability: distributions, Bayes theorem, random variables, hypothesis testing, confidence intervals and ML basics."),

    # ── CYBERSECURITY ─────────────────────────────────────────────────────
    ("Ethical Hacking and Penetration Testing", "Cybersecurity", "Computer Science", "Advanced", 35,
     "Ethical hacking: reconnaissance, scanning, exploitation, post-exploitation, Metasploit, Burp Suite and reporting."),
    ("Network Security Fundamentals", "Cybersecurity", "Computer Science", "Intermediate", 25,
     "Network security: firewalls, IDS/IPS, VPN, SSL/TLS, network forensics, packet analysis and secure architecture."),
    ("Cryptography and Encryption", "Cybersecurity", "Computer Science", "Advanced", 25,
     "Cryptography: symmetric/asymmetric encryption, hashing, PKI, digital signatures, TLS and post-quantum crypto."),
    ("Web Application Security", "Cybersecurity", "Computer Science", "Advanced", 28,
     "Web security: OWASP Top 10, SQL injection, XSS, CSRF, SSRF, JWT vulnerabilities and secure coding practices."),
    ("Cybersecurity Analyst", "Cybersecurity", "Computer Science", "Intermediate", 30,
     "SOC operations: threat intelligence, SIEM, incident response, malware triage, forensics and blue team skills."),
    ("Malware Analysis and Reverse Engineering", "Cybersecurity", "Computer Science", "Advanced", 28,
     "Malware analysis: static/dynamic analysis, disassembly, IDA Pro/Ghidra, sandbox, rootkit detection and reporting."),
    ("Digital Forensics", "Cybersecurity", "Computer Science", "Advanced", 25,
     "Digital forensics: evidence collection, disk imaging, memory forensics, network forensics, log analysis and reports."),
    ("Cloud Security", "Cybersecurity", "Computer Science", "Advanced", 22,
     "Cloud security: IAM, shared responsibility, threat modeling, zero trust, CSPM tools and compliance (SOC2, ISO)."),
    ("Zero Trust Architecture", "Cybersecurity", "Computer Science", "Advanced", 18,
     "Zero trust: principles, identity verification, microsegmentation, BeyondCorp, SASE and implementation roadmap."),
    ("Bug Bounty Hunting", "Cybersecurity", "Computer Science", "Advanced", 22,
     "Bug bounty: HackerOne/Bugcrowd platforms, scope analysis, finding high-impact bugs and writing quality reports."),

    # ── CLOUD & DEVOPS ────────────────────────────────────────────────────
    ("AWS Solutions Architect", "Cloud & DevOps", "Computer Science", "Intermediate", 40,
     "AWS: EC2, S3, RDS, Lambda, VPC, IAM, CloudFormation, EKS and preparing for SAA-C03 certification."),
    ("Microsoft Azure Fundamentals", "Cloud & DevOps", "Computer Science", "Beginner", 25,
     "Azure: core services, VMs, App Service, Azure SQL, AKS, DevOps, security and AZ-900 certification prep."),
    ("Google Cloud Platform", "Cloud & DevOps", "Computer Science", "Intermediate", 30,
     "GCP: Compute Engine, GKE, BigQuery, Cloud Run, Pub/Sub, IAM, networking and ACE certification prep."),
    ("Docker Containerization", "Cloud & DevOps", "Computer Science", "Intermediate", 22,
     "Docker: images, containers, Dockerfile, networking, volumes, Docker Compose, registry and best practices."),
    ("Kubernetes Orchestration", "Cloud & DevOps", "Computer Science", "Advanced", 30,
     "Kubernetes: pods, deployments, services, ingress, ConfigMaps, secrets, Helm, autoscaling and CKA prep."),
    ("Terraform Infrastructure as Code", "Cloud & DevOps", "Computer Science", "Intermediate", 22,
     "Terraform: HCL, providers, resources, state management, modules, workspaces and multi-cloud deployments."),
    ("Jenkins CI/CD Pipeline", "Cloud & DevOps", "Computer Science", "Intermediate", 20,
     "Jenkins: pipeline-as-code, Jenkinsfile, plugins, Docker integration, blue-green deployments and GitOps."),
    ("GitHub Actions Automation", "Cloud & DevOps", "Computer Science", "Intermediate", 18,
     "GitHub Actions: workflows, events, jobs, actions marketplace, secrets, matrix builds and CD to cloud providers."),
    ("Linux System Administration", "Cloud & DevOps", "Computer Science", "Intermediate", 28,
     "Linux admin: file system, user management, processes, networking, shell scripting, systemd and security hardening."),
    ("Ansible Configuration Management", "Cloud & DevOps", "Computer Science", "Intermediate", 20,
     "Ansible: playbooks, roles, inventory, variables, vault, modules and automating infrastructure provisioning."),
    ("Site Reliability Engineering", "Cloud & DevOps", "Computer Science", "Advanced", 25,
     "SRE: SLI/SLO/SLA, error budgets, on-call, incident management, chaos engineering and reliability best practices."),
    ("Monitoring with Prometheus and Grafana", "Cloud & DevOps", "Computer Science", "Intermediate", 18,
     "Observability: Prometheus metrics, PromQL, Grafana dashboards, alerting, tracing with Jaeger and OpenTelemetry."),

    # ── MOBILE DEVELOPMENT ───────────────────────────────────────────────
    ("Android Development with Kotlin", "Mobile Development", "Computer Science", "Intermediate", 35,
     "Android: Activities, Fragments, Jetpack Compose, Room, Retrofit, Hilt, Coroutines, notifications and Play Store."),
    ("iOS Development with Swift", "Mobile Development", "Computer Science", "Intermediate", 35,
     "iOS: SwiftUI, UIKit, CoreData, Networking, Push Notifications, App Store guidelines and TestFlight."),
    ("Flutter Cross-Platform Development", "Mobile Development", "Computer Science", "Intermediate", 30,
     "Flutter: Dart, widgets, state management (Bloc/Provider), animations, Firebase and publishing iOS/Android apps."),
    ("React Native Mobile Development", "Mobile Development", "Computer Science", "Intermediate", 28,
     "React Native: components, navigation, Redux, native modules, performance optimization and EAS deployment."),
    ("Mobile UI/UX Design", "Mobile Development", "Computer Science", "Beginner", 18,
     "Mobile UI/UX: HIG, Material Design, Figma for mobile, usability testing, accessibility and design systems."),
    ("Mobile App Testing", "Mobile Development", "Computer Science", "Intermediate", 18,
     "Mobile testing: unit, integration, UI testing, Espresso, XCTest, Appium, performance profiling and release testing."),

    # ── SOFTWARE ENGINEERING ─────────────────────────────────────────────
    ("Software Engineering Principles", "Software Engineering", "Computer Science", "Intermediate", 25,
     "SE fundamentals: SDLC models, requirements engineering, software design, project management and documentation."),
    ("Design Patterns in Software Development", "Software Engineering", "Computer Science", "Intermediate", 22,
     "GoF design patterns: creational, structural, behavioral patterns with real-world examples in Java, Python and C++."),
    ("System Design and Architecture", "Software Engineering", "Computer Science", "Advanced", 30,
     "System design: scalability, load balancing, caching, databases, CDN, messaging queues and designing large systems."),
    ("Software Testing and QA", "Software Engineering", "Computer Science", "Intermediate", 22,
     "Software testing: unit, integration, E2E testing, TDD, BDD, test design techniques and QA processes."),
    ("Selenium Test Automation", "Software Engineering", "Computer Science", "Intermediate", 22,
     "Selenium WebDriver: locators, page object model, TestNG/JUnit, data-driven testing, Grid and CI integration."),
    ("API Testing with Postman", "Software Engineering", "Computer Science", "Beginner", 15,
     "API testing: Postman collections, environments, scripts, Newman CLI, contract testing and mock servers."),
    ("Manual Testing Fundamentals", "Software Engineering", "Computer Science", "Beginner", 18,
     "Manual testing: test planning, test cases, defect life cycle, JIRA, bug reporting and ISTQB certification prep."),
    ("Agile and Scrum Methodology", "Software Engineering", "Computer Science", "Beginner", 15,
     "Agile: Scrum framework, sprint planning, daily standups, retrospectives, Kanban, Jira and team collaboration."),
    ("Clean Code and Refactoring", "Software Engineering", "Computer Science", "Intermediate", 18,
     "Clean code principles: SOLID, DRY, naming conventions, refactoring techniques, code reviews and technical debt."),
    ("Git and GitHub Mastery", "Software Engineering", "Computer Science", "Beginner", 15,
     "Git: branching strategies, merge, rebase, cherry-pick, GitHub flow, PRs, Actions and open source contribution."),

    # ── BLOCKCHAIN & EMERGING TECH ────────────────────────────────────────
    ("Blockchain Fundamentals", "Blockchain & Web3", "Computer Science", "Intermediate", 22,
     "Blockchain: distributed ledger, consensus mechanisms, cryptographic hashing, nodes and real-world use cases."),
    ("Ethereum and Smart Contracts", "Blockchain & Web3", "Computer Science", "Advanced", 28,
     "Ethereum: smart contracts, gas, EVM, Solidity basics, Hardhat, testnets and deploying your first dApp."),
    ("Solidity Programming", "Blockchain & Web3", "Computer Science", "Advanced", 25,
     "Solidity: data types, functions, events, inheritance, interfaces, security patterns, upgradeable contracts."),
    ("Web3 Development", "Blockchain & Web3", "Computer Science", "Advanced", 25,
     "Web3: ethers.js, Web3.js, MetaMask, IPFS, NFT development, DeFi protocols and dApp architecture."),
    ("Internet of Things (IoT)", "Emerging Technologies", "Computer Science", "Intermediate", 25,
     "IoT: Arduino, Raspberry Pi, sensors, protocols (MQTT, CoAP), cloud platforms and smart home projects."),
    ("AR/VR Development", "Emerging Technologies", "Computer Science", "Advanced", 25,
     "AR/VR: Unity 3D, WebXR, A-Frame, hand tracking, spatial audio and deploying to Meta Quest and iOS ARKit."),
    ("Quantum Computing Basics", "Emerging Technologies", "Computer Science", "Advanced", 20,
     "Quantum computing: qubits, superposition, entanglement, Qiskit, quantum gates, algorithms and NISQ era."),
    ("Edge Computing and Fog Computing", "Emerging Technologies", "Computer Science", "Intermediate", 18,
     "Edge computing: architecture, IoT edge, AWS Greengrass, Azure IoT Edge, latency reduction and use cases."),

    # ── UI/UX DESIGN ──────────────────────────────────────────────────────
    ("UI/UX Design Principles", "UI/UX Design", "Computer Science", "Beginner", 20,
     "UI/UX fundamentals: design thinking, user research, wireframing, prototyping, usability testing and Gestalt laws."),
    ("Figma Complete Masterclass", "UI/UX Design", "Computer Science", "Beginner", 18,
     "Figma: auto layout, components, variables, prototyping, dev mode, design systems and team collaboration."),
    ("Adobe XD Design", "UI/UX Design", "Computer Science", "Beginner", 15,
     "Adobe XD: artboards, components, prototyping, voice UI, sharing for review and developer handoff."),
    ("User Research Methods", "UI/UX Design", "Computer Science", "Intermediate", 15,
     "UX research: interviews, surveys, usability tests, card sorting, heuristic evaluation and translating insights."),
    ("Interaction Design and Animation", "UI/UX Design", "Computer Science", "Intermediate", 18,
     "Interaction design: micro-animations, motion design principles, Lottie, CSS animations and UI motion guidelines."),

    # ── BPT & PHYSIOTHERAPY ───────────────────────────────────────────────
    ("Human Anatomy for BPT", "BPT & Physiotherapy", "Medical Sciences", "Beginner", 40,
     "Human anatomy: musculoskeletal system, bones, joints, muscles, nerves, blood supply and clinical correlations."),
    ("Physiology and Pathophysiology", "BPT & Physiotherapy", "Medical Sciences", "Beginner", 35,
     "Physiology: cardiovascular, respiratory, musculoskeletal, neurological systems and common pathophysiology."),
    ("Biomechanics in Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Intermediate", 30,
     "Biomechanics: kinematics, kinetics, gait analysis, joint mechanics, posture assessment and clinical application."),
    ("Exercise Therapy Fundamentals", "BPT & Physiotherapy", "Medical Sciences", "Intermediate", 30,
     "Exercise therapy: therapeutic exercise principles, stretching, strengthening, flexibility and prescription guidelines."),
    ("Musculoskeletal Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Intermediate", 35,
     "MSK physio: assessment, diagnosis, manual therapy, joint mobilization, soft tissue techniques and rehabilitation."),
    ("Neurological Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 35,
     "Neuro physio: stroke, TBI, SCI, Parkinson's, MS rehabilitation, Bobath technique, PNF and outcome measures."),
    ("Cardiopulmonary Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 30,
     "Cardiopulmonary physio: ICU rehabilitation, COPD, asthma, chest physiotherapy, airway clearance and cardiac rehab."),
    ("Sports Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 30,
     "Sports physio: injury assessment, taping, sports massage, return-to-sport protocols and performance enhancement."),
    ("Electrotherapy and Physical Modalities", "BPT & Physiotherapy", "Medical Sciences", "Intermediate", 25,
     "Electrotherapy: TENS, ultrasound, IFT, SWD, laser, traction, hydrotherapy and evidence-based modality use."),
    ("Rehabilitation Sciences", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 30,
     "Rehabilitation: WHO disability model, vocational rehab, assistive technology, community rehab and outcome tools."),
    ("Paediatric Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 28,
     "Paediatric physio: developmental milestones, cerebral palsy, spina bifida, neonatal ICU and play-based therapy."),
    ("Orthopedic Surgery and Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Advanced", 28,
     "Post-surgical rehab: fractures, joint replacement, ligament repair, spine surgery and return-to-function protocols."),
    ("Community Physiotherapy", "BPT & Physiotherapy", "Medical Sciences", "Intermediate", 20,
     "Community physio: home-based rehab, health promotion, geriatric care, rural health programs and public health."),
]


def run():
    with app.app_context():
        current_count = Course.query.count()
        if current_count > 100:
            print(f"Already {current_count} courses. Skipping seed.")
            return

        teacher = User.query.filter_by(role='teacher').first()
        teacher_id = teacher.id if teacher else None

        added = 0
        batch_size = 20

        for i, (title, category, discipline, level, hours, description) in enumerate(COURSES):
            slug = slugify(title)
            # Ensure unique slug
            if Course.query.filter_by(slug=slug).first():
                slug = slug + f"-{i+1}"
            if Course.query.filter_by(slug=slug).first():
                continue  # Skip duplicate

            course = Course(
                title=title,
                slug=slug,
                description=description,
                category=category,
                discipline=discipline,
                level=level,
                duration_hours=hours,
                instructor_id=teacher_id,
                is_published=True,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(course)
            db.session.flush()  # get course.id without full commit

            # Chapter 1: Foundations
            ch1 = Chapter(
                course_id=course.id,
                title="Foundations and Core Concepts",
                order_num=1,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(ch1)
            db.session.flush()

            # Lessons for Chapter 1
            l1 = Lesson(
                chapter_id=ch1.id,
                title=f"Introduction to {title}",
                content=f"Overview of {title}: what it is, why it matters, prerequisites, learning path and real-world applications in industry.",
                duration_mins=20,
                order_num=1,
                is_preview=True,
                created_at=datetime.now(timezone.utc)
            )
            l2 = Lesson(
                chapter_id=ch1.id,
                title="Core Concepts and Fundamentals",
                content=f"Essential theoretical foundations: key terminology, fundamental principles, and core concepts that underpin {title}.",
                duration_mins=25,
                order_num=2,
                is_preview=False,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(l1)
            db.session.add(l2)

            # Chapter 2: Advanced Applications
            ch2 = Chapter(
                course_id=course.id,
                title="Advanced Applications and Real-World Projects",
                order_num=2,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(ch2)
            db.session.flush()

            # Lessons for Chapter 2
            l3 = Lesson(
                chapter_id=ch2.id,
                title="Advanced Techniques and Best Practices",
                content=f"Deep dive into advanced {title} techniques, design patterns, optimization strategies, and industry best practices.",
                duration_mins=30,
                order_num=1,
                is_preview=False,
                created_at=datetime.now(timezone.utc)
            )
            l4 = Lesson(
                chapter_id=ch2.id,
                title="Hands-On Projects and Career Applications",
                content=f"Build real-world projects using {title}: portfolio-ready implementations, interview preparation, and next steps in your career.",
                duration_mins=35,
                order_num=2,
                is_preview=False,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(l3)
            db.session.add(l4)

            added += 1

            # Commit in batches
            if added % batch_size == 0:
                db.session.commit()
                print(f"  Committed batch: {added} courses added so far...")

        # Final commit
        db.session.commit()
        final_count = Course.query.count()
        print(f"\n✅ Seeding complete!")
        print(f"   Courses added in this run: {added}")
        print(f"   Total courses in database: {final_count}")


if __name__ == '__main__':
    print("🚀 Starting SmartEdu 200+ Course Seeder...")
    run()
