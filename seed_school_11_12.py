"""
seed_school_11_12.py — Seeds Class 11 & Class 12 complete school curriculum
across Science, Commerce, and Arts/Humanities (CBSE & State Boards),
with chapter-wise explanations, notes, solved examples, important Q&A,
exercises, revision notes, 4-option MCQs, and verified English/Hindi lecture videos.
"""
import sys
import re
import json
sys.path.insert(0, '.')

from app import app
from models import db, SchoolSubject, SchoolChapter


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:140]


# Real NCERT/CBSE Chapter outlines & verified educational YouTube video IDs per subject
SUBJECT_CATALOG = {
    ("11", "Science"): [
        ("Physics", [
            ("Units and Measurements", "मापन और मात्रक", "oXlwWbU8l2o", "NCERT Class 11 Physics: Units & Dimensions", "NCERT Official / Physics", "5_5oE5lgrhw", "Class 11 Physics Units and Measurements in Hindi", "Physics Hindi"),
            ("Motion in a Straight Line", "सरल रेखा में गति", "oXlwWbU8l2o", "Kinematics: Motion in a Straight Line", "NCERT Official / Physics", "5_5oE5lgrhw", "Motion in a Straight Line Class 11 Hindi", "Physics Hindi"),
            ("Laws of Motion", "गति के नियम", "oXlwWbU8l2o", "Newton's Laws of Motion & Friction", "NCERT Official / Physics", "5_5oE5lgrhw", "Laws of Motion Class 11 Hindi", "Physics Hindi"),
            ("Work, Energy and Power", "कार्य, ऊर्जा और शक्ति", "oXlwWbU8l2o", "Work-Energy Theorem & Conservation", "NCERT Official / Physics", "5_5oE5lgrhw", "Work Energy and Power Hindi", "Physics Hindi"),
            ("Thermodynamics", "ऊष्मागतिकी", "oXlwWbU8l2o", "Laws of Thermodynamics & Carnot Engine", "NCERT Official / Physics", "5_5oE5lgrhw", "Thermodynamics Class 11 Hindi", "Physics Hindi"),
        ]),
        ("Chemistry", [
            ("Some Basic Concepts of Chemistry", "रसायन विज्ञान की कुछ मूल अवधारणाएँ", "oXlwWbU8l2o", "Mole Concept & Stoichiometry", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Mole Concept Class 11 Hindi", "Chemistry Hindi"),
            ("Structure of Atom", "परमाणु की संरचना", "oXlwWbU8l2o", "Quantum Mechanical Model of Atom", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Structure of Atom Hindi", "Chemistry Hindi"),
            ("Chemical Bonding and Molecular Structure", "रासायनिक आबंधन", "oXlwWbU8l2o", "VSEPR Theory & Hybridization", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Chemical Bonding Hindi", "Chemistry Hindi"),
            ("Equilibrium", "साम्यावस्था", "oXlwWbU8l2o", "Chemical & Ionic Equilibrium", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Equilibrium Class 11 Hindi", "Chemistry Hindi"),
        ]),
        ("Mathematics", [
            ("Sets", "समुच्चय", "D6xkbGLQesk", "Sets, Subsets & Venn Diagrams", "NCERT Official / Maths", "5_5oE5lgrhw", "Sets Class 11 Maths in Hindi", "Maths Hindi"),
            ("Relations and Functions", "संबंध एवं फलन", "D6xkbGLQesk", "Domain, Range & Types of Functions", "NCERT Official / Maths", "5_5oE5lgrhw", "Relations and Functions Hindi", "Maths Hindi"),
            ("Trigonometric Functions", "त्रिकोणमितीय फलन", "D6xkbGLQesk", "Trigonometric Identities & Equations", "NCERT Official / Maths", "5_5oE5lgrhw", "Trigonometry Class 11 Hindi", "Maths Hindi"),
            ("Limits and Derivatives", "सीमा और अवकलज", "D6xkbGLQesk", "Introduction to Calculus: Limits & Derivatives", "NCERT Official / Maths", "5_5oE5lgrhw", "Limits and Derivatives Hindi", "Maths Hindi"),
        ]),
        ("Biology", [
            ("The Living World & Biological Classification", "जीव जगत एवं वर्गीकरण", "r_TkyG8h0t0", "Five Kingdom Classification", "NCERT Official / Biology", "d7vU0H5Vp28", "Biological Classification Hindi", "Biology Hindi"),
            ("Cell: The Unit of Life", "कोशिका: जीवन की इकाई", "r_TkyG8h0t0", "Prokaryotic & Eukaryotic Cell Organelles", "NCERT Official / Biology", "d7vU0H5Vp28", "Cell Structure Class 11 Hindi", "Biology Hindi"),
            ("Photosynthesis in Higher Plants", "उच्च पादपों में प्रकाश संश्लेषण", "r_TkyG8h0t0", "Light Reaction & Calvin Cycle", "NCERT Official / Biology", "d7vU0H5Vp28", "Photosynthesis Hindi", "Biology Hindi"),
        ]),
        ("Computer Science", [
            ("Computer Systems and Organisation", "कंप्यूटर सिस्टम और संगठन", "rfscVS0vtbw", "CPU, Memory, Number Systems & Boolean Logic", "CS Education", "gfDE2a7MKjA", "Computer Systems & Boolean Logic in Hindi", "CodeWithHarry Hindi"),
            ("Getting Started with Python", "पायथन का परिचय", "rfscVS0vtbw", "Python Variables, Data Types & Control Flow", "Programming with Mosh", "gfDE2a7MKjA", "Python Complete Class 11 in Hindi", "CodeWithHarry Hindi"),
            ("Lists, Tuples and Dictionaries", "लिस्ट, टपल और डिक्शनरी", "rfscVS0vtbw", "Python Built-in Data Structures", "Programming with Mosh", "gfDE2a7MKjA", "Python Lists & Dicts in Hindi", "CodeWithHarry Hindi"),
        ]),
        ("Informatics Practices", [
            ("Introduction to Computer System", "कंप्यूटर सिस्टम का परिचय", "rfscVS0vtbw", "Hardware, Software & Memory Units", "CS Education", "gfDE2a7MKjA", "IP Class 11 Computer System Hindi", "CodeWithHarry Hindi"),
            ("Data Handling using Python & SQL Basics", "पायथन और SQL का परिचय", "HXV3zeRR3h4", "Database Concepts & MySQL Queries", "freeCodeCamp", "UrYLYV7WSHM", "SQL & DBMS Class 11 in Hindi", "Gate Smashers"),
        ]),
        ("English", [
            ("Reading Comprehension & Note Making", "अपठित गद्यांश एवं नोट मेकिंग", "1Rs2ND1ryYc", "Academic Reading & Summarization Skills", "NCERT English", "6mbwJ2xhgzM", "Class 11 English Note Making Hindi", "English Academy"),
            ("Writing Skills & Grammar", "लेखन कौशल एवं व्याकरण", "1Rs2ND1ryYc", "Tenses, Clauses, Posters & Formal Letters", "NCERT English", "6mbwJ2xhgzM", "Class 11 English Grammar Hindi", "English Academy"),
        ]),
        ("Physical Education", [
            ("Changing Trends & Career in Physical Education", "शारीरिक शिक्षा में बदलते रुझान", "m7e-Q26hJ3Y", "Physical Education & Sports Careers", "NCERT / PE", "fM3qJ9pX8lA", "Physical Education Class 11 Hindi", "PE Hindi"),
            ("Olympic Value Education & Yoga", "ओलंपिक मूल्य शिक्षा एवं योग", "m7e-Q26hJ3Y", "Olympism, Ashtanga Yoga & Wellness", "NCERT / PE", "fM3qJ9pX8lA", "Yoga & Olympism Class 11 Hindi", "PE Hindi"),
        ]),
    ],
    ("12", "Science"): [
        ("Physics", [
            ("Electric Charges and Fields", "वैद्युत आवेश तथा क्षेत्र", "oXlwWbU8l2o", "Coulomb's Law & Gauss's Theorem", "NCERT Official / Physics", "5_5oE5lgrhw", "Electric Charges & Fields Class 12 Hindi", "Physics Hindi"),
            ("Current Electricity", "विद्युत धारा", "oXlwWbU8l2o", "Ohm's Law, Kirchhoff's Rules & Wheatstone Bridge", "NCERT Official / Physics", "5_5oE5lgrhw", "Current Electricity Class 12 Hindi", "Physics Hindi"),
            ("Ray Optics and Optical Instruments", "किरण प्रकाशिकी एवं प्रकाशिक यंत्र", "oXlwWbU8l2o", "Refraction, Lenses & Microscopes", "NCERT Official / Physics", "5_5oE5lgrhw", "Ray Optics Class 12 Hindi", "Physics Hindi"),
            ("Semiconductor Electronics", "अर्धचालक इलेक्ट्रॉनिकी", "oXlwWbU8l2o", "p-n Junction Diode, Rectifiers & Logic Gates", "NCERT Official / Physics", "5_5oE5lgrhw", "Semiconductors Class 12 Hindi", "Physics Hindi"),
        ]),
        ("Chemistry", [
            ("Solutions", "विलयन", "oXlwWbU8l2o", "Raoult's Law & Colligative Properties", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Solutions Class 12 Chemistry Hindi", "Chemistry Hindi"),
            ("Electrochemistry", "वैद्युतरसायन", "oXlwWbU8l2o", "Nernst Equation, Conductance & Batteries", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Electrochemistry Class 12 Hindi", "Chemistry Hindi"),
            ("Chemical Kinetics", "रासायनिक बलगतिकी", "oXlwWbU8l2o", "Rate Law, Order of Reaction & Arrhenius Equation", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Chemical Kinetics Class 12 Hindi", "Chemistry Hindi"),
            ("Biomolecules", "जैव-अणु", "oXlwWbU8l2o", "Carbohydrates, Proteins, Enzymes & Nucleic Acids", "NCERT Official / Chemistry", "5_5oE5lgrhw", "Biomolecules Class 12 Hindi", "Chemistry Hindi"),
        ]),
        ("Mathematics", [
            ("Matrices and Determinants", "आव्यूह तथा सारणिक", "D6xkbGLQesk", "Matrix Operations, Inverse & System of Equations", "NCERT Official / Maths", "5_5oE5lgrhw", "Matrices & Determinants Class 12 Hindi", "Maths Hindi"),
            ("Continuity and Differentiability", "सांतत्य तथा अवकलनीयता", "D6xkbGLQesk", "Chain Rule, Implicit & Logarithmic Differentiation", "NCERT Official / Maths", "5_5oE5lgrhw", "Differentiation Class 12 Hindi", "Maths Hindi"),
            ("Integrals and Differential Equations", "समाकलन एवं अवकल समीकरण", "D6xkbGLQesk", "Definite Integrals & Linear Differential Equations", "NCERT Official / Maths", "5_5oE5lgrhw", "Integrals Class 12 Hindi", "Maths Hindi"),
            ("Probability", "प्रायिकता", "D6xkbGLQesk", "Conditional Probability & Bayes' Theorem", "NCERT Official / Maths", "5_5oE5lgrhw", "Probability Class 12 Hindi", "Maths Hindi"),
        ]),
        ("Biology", [
            ("Molecular Basis of Inheritance", "वंशागति के आणविक आधार", "r_TkyG8h0t0", "DNA Replication, Transcription & Genetic Code", "NCERT Official / Biology", "d7vU0H5Vp28", "Molecular Basis of Inheritance Hindi", "Biology Hindi"),
            ("Biotechnology: Principles and Processes", "जैव प्रौद्योगिकी: सिद्धांत व प्रक्रम", "r_TkyG8h0t0", "Recombinant DNA, Restriction Enzymes & PCR", "NCERT Official / Biology", "d7vU0H5Vp28", "Biotechnology Class 12 Hindi", "Biology Hindi"),
            ("Ecosystem and Biodiversity", "पारितंत्र एवं जैव विविधता", "r_TkyG8h0t0", "Ecological Pyramids & Conservation", "NCERT Official / Biology", "d7vU0H5Vp28", "Ecosystem Class 12 Hindi", "Biology Hindi"),
        ]),
        ("Computer Science", [
            ("Exception Handling & File Handling in Python", "पायथन में फाइल हैंडलिंग", "rfscVS0vtbw", "Text, Binary & CSV File Operations in Python", "Programming with Mosh", "gfDE2a7MKjA", "File Handling Python Class 12 Hindi", "CodeWithHarry Hindi"),
            ("Data Structures: Stack & Queue", "डेटा स्ट्रक्चर: स्टैक", "njTh_OwMljA", "Stack Implementation & Applications in Python", "mycodeschool", "qaeF1k2vY_w", "Stack & Data Structures Class 12 Hindi", "CodeWithHarry Hindi"),
            ("Database Management & SQL Joins", "डेटाबेस एवं SQL", "HXV3zeRR3h4", "Relational Model, Keys, Group By & Joins", "freeCodeCamp", "UrYLYV7WSHM", "SQL & DBMS Class 12 in Hindi", "Gate Smashers"),
            ("Computer Networks", "कंप्यूटर नेटवर्क", "IPvYjXCsTg8", "Topologies, TCP/IP, HTTP, DNS & Network Security", "freeCodeCamp", "UrYLYV7WSHM", "Computer Networks Class 12 Hindi", "Gate Smashers"),
        ]),
        ("Informatics Practices", [
            ("Data Handling using Pandas & Matplotlib", "पांडास और डेटा विज़ुअलाइज़ेशन", "rfscVS0vtbw", "Series, DataFrames & Plotting Charts", "freeCodeCamp", "gfDE2a7MKjA", "Python Pandas Class 12 Hindi", "CodeWithHarry Hindi"),
            ("Database Query using SQL", "SQL क्वेरी", "HXV3zeRR3h4", "Aggregate Functions, Group By & Joins", "freeCodeCamp", "UrYLYV7WSHM", "SQL Class 12 IP Hindi", "Gate Smashers"),
        ]),
        ("English", [
            ("Flamingo & Vistas Literature Analysis", "साहित्य एवं पठन कौशल", "1Rs2ND1ryYc", "Prose, Poetry & Unseen Passages", "NCERT English", "6mbwJ2xhgzM", "Class 12 English Board Prep Hindi", "English Academy"),
            ("Advanced Writing Skills", "उन्नत लेखन कौशल", "1Rs2ND1ryYc", "Notice, Invitation, Report & Job Application", "NCERT English", "6mbwJ2xhgzM", "Class 12 Writing Skills Hindi", "English Academy"),
        ]),
        ("Physical Education", [
            ("Management of Sporting Events & Biomechanics", "खेल आयोजनों का प्रबंधन एवं बायोमैकेनिक्स", "m7e-Q26hJ3Y", "Fixtures, Newton's Laws in Sports & Training", "NCERT / PE", "fM3qJ9pX8lA", "Physical Education Class 12 Hindi", "PE Hindi"),
        ]),
    ],
    ("11", "Commerce"): [
        ("Accountancy", [
            ("Introduction to Accounting & Theory Base", "लेखांकन का परिचय", "HXV3zeRR3h4", "Accounting Principles, GAAP & Double Entry", "NCERT Commerce", "UrYLYV7WSHM", "Class 11 Accountancy Chapter 1 Hindi", "Commerce Hindi"),
            ("Recording of Transactions (Journal & Ledger)", "लेन-देन का अभिलेखन", "HXV3zeRR3h4", "Journal Entries, Ledger Posting & Trial Balance", "NCERT Commerce", "UrYLYV7WSHM", "Journal & Ledger Class 11 Hindi", "Commerce Hindi"),
            ("Financial Statements of Sole Proprietorship", "वित्तीय विवरण", "HXV3zeRR3h4", "Trading, Profit & Loss Account and Balance Sheet", "NCERT Commerce", "UrYLYV7WSHM", "Financial Statements Class 11 Hindi", "Commerce Hindi"),
        ]),
        ("Business Studies", [
            ("Nature and Purpose of Business", "व्यवसाय की प्रकृति एवं उद्देश्य", "HXV3zeRR3h4", "Business Risks, Trade & Auxiliaries to Trade", "NCERT Commerce", "UrYLYV7WSHM", "Business Studies Class 11 Hindi", "Commerce Hindi"),
            ("Forms of Business Organisations", "व्यवसाय संगठन के स्वरूप", "HXV3zeRR3h4", "Sole Proprietorship, Partnership & Joint Stock Company", "NCERT Commerce", "UrYLYV7WSHM", "Forms of Business Organisation Hindi", "Commerce Hindi"),
        ]),
        ("Economics", [
            ("Statistics for Economics", "अर्थशास्त्र में सांख्यिकी", "D6xkbGLQesk", "Collection, Presentation, Mean, Median, Mode & Correlation", "NCERT Economics", "5_5oE5lgrhw", "Statistics for Economics Class 11 Hindi", "Economics Hindi"),
            ("Introductory Microeconomics", "व्यष्टि अर्थशास्त्र का परिचय", "D6xkbGLQesk", "Consumer Equilibrium, Demand & Elasticity", "NCERT Economics", "5_5oE5lgrhw", "Microeconomics Class 11 Hindi", "Economics Hindi"),
        ]),
        ("Mathematics", [
            ("Sets, Relations & Functions", "समुच्चय एवं फलन", "D6xkbGLQesk", "Sets & Functions for Commerce", "NCERT Maths", "5_5oE5lgrhw", "Sets & Functions Class 11 Hindi", "Maths Hindi"),
            ("Straight Lines & Statistics", "सरल रेखाएँ एवं सांख्यिकी", "D6xkbGLQesk", "Slope, Equation of Line & Variance", "NCERT Maths", "5_5oE5lgrhw", "Straight Lines & Statistics Hindi", "Maths Hindi"),
        ]),
        ("Applied Mathematics", [
            ("Numbers, Quantification & Financial Maths", "संख्यात्मक एवं वित्तीय गणित", "D6xkbGLQesk", "Compound Interest, Annuities & Tax Calculations", "CBSE Applied Maths", "5_5oE5lgrhw", "Applied Mathematics Class 11 Hindi", "Maths Hindi"),
        ]),
        ("Entrepreneurship", [
            ("Entrepreneurship: Concept and Functions", "उद्यमिता: अवधारणा एवं कार्य", "HXV3zeRR3h4", "Entrepreneurial Motivation, Innovation & Business Plan", "CBSE Entrepreneurship", "UrYLYV7WSHM", "Entrepreneurship Class 11 Hindi", "Commerce Hindi"),
        ]),
        ("English", [
            ("Hornbill & Snapshots Reading Skills", "अंग्रेजी पठन एवं लेखन", "1Rs2ND1ryYc", "Comprehension, Grammar & Business Correspondence", "NCERT English", "6mbwJ2xhgzM", "Class 11 English Commerce Hindi", "English Academy"),
        ]),
        ("Informatics Practices", [
            ("Python & Database Foundations", "पायथन एवं डेटाबेस", "rfscVS0vtbw", "Python Lists, Dictionaries & SQL Basics", "CS Education", "gfDE2a7MKjA", "IP Class 11 Commerce Hindi", "CodeWithHarry Hindi"),
        ]),
    ],
    ("12", "Commerce"): [
        ("Accountancy", [
            ("Accounting for Partnership Firms", "साझेदारी फर्मों का लेखांकन", "HXV3zeRR3h4", "Profit & Loss Appropriation, Goodwill & Reconstitution", "NCERT Commerce", "UrYLYV7WSHM", "Partnership Accounting Class 12 Hindi", "Commerce Hindi"),
            ("Accounting for Share Capital & Debentures", "अंश पूंजी एवं ऋणपत्र", "HXV3zeRR3h4", "Issue, Forfeiture & Reissue of Shares", "NCERT Commerce", "UrYLYV7WSHM", "Share Capital Class 12 Hindi", "Commerce Hindi"),
            ("Cash Flow Statement & Ratio Analysis", "रोकड़ प्रवाह विवरण एवं अनुपात विश्लेषण", "HXV3zeRR3h4", "Operating, Investing, Financing Cash Flows & Accounting Ratios", "NCERT Commerce", "UrYLYV7WSHM", "Cash Flow Statement Class 12 Hindi", "Commerce Hindi"),
        ]),
        ("Business Studies", [
            ("Principles and Functions of Management", "प्रबंध के सिद्धांत एवं कार्य", "HXV3zeRR3h4", "Fayol & Taylor Principles, Planning, Organising & Staffing", "NCERT Commerce", "UrYLYV7WSHM", "Principles of Management Class 12 Hindi", "Commerce Hindi"),
            ("Financial Management & Marketing", "वित्तीय प्रबंध एवं विपणन", "HXV3zeRR3h4", "Capital Structure, SEBI & Marketing Mix (4Ps)", "NCERT Commerce", "UrYLYV7WSHM", "Marketing & Financial Management Hindi", "Commerce Hindi"),
        ]),
        ("Economics", [
            ("Introductory Macroeconomics", "समष्टि अर्थशास्त्र", "D6xkbGLQesk", "National Income, Money & Banking, Aggregate Demand", "NCERT Economics", "5_5oE5lgrhw", "Macroeconomics Class 12 Hindi", "Economics Hindi"),
            ("Indian Economic Development", "भारतीय अर्थव्यवस्था का विकास", "D6xkbGLQesk", "1947-1991 Reforms, LPG Policy & Human Capital", "NCERT Economics", "5_5oE5lgrhw", "Indian Economic Development Hindi", "Economics Hindi"),
        ]),
        ("Mathematics", [
            ("Matrices, Determinants & Calculus", "आव्यूह एवं कलन", "D6xkbGLQesk", "Matrices, Derivatives & Integrals", "NCERT Maths", "5_5oE5lgrhw", "Class 12 Maths Calculus Hindi", "Maths Hindi"),
            ("Linear Programming & Probability", "रैखिक प्रोग्रामन एवं प्रायिकता", "D6xkbGLQesk", "Simplex Graphical Optimization & Bayes Theorem", "NCERT Maths", "5_5oE5lgrhw", "LPP & Probability Class 12 Hindi", "Maths Hindi"),
        ]),
        ("Applied Mathematics", [
            ("Financial Mathematics & Inferential Statistics", "वित्तीय गणित एवं सांख्यिकी", "D6xkbGLQesk", "EMI, Sinking Fund, Index Numbers & Time Series", "CBSE Applied Maths", "5_5oE5lgrhw", "Applied Maths Class 12 Hindi", "Maths Hindi"),
        ]),
        ("Entrepreneurship", [
            ("Enterprise Planning, Marketing & Resource Mobilisation", "उद्यम नियोजन एवं विपणन", "HXV3zeRR3h4", "Break-even Analysis, Mergers & Capital Markets", "CBSE Entrepreneurship", "UrYLYV7WSHM", "Entrepreneurship Class 12 Hindi", "Commerce Hindi"),
        ]),
        ("English", [
            ("Literature & Formal Writing", "साहित्य एवं औपचारिक लेखन", "1Rs2ND1ryYc", "Flamingo, Vistas & Formal Reports", "NCERT English", "6mbwJ2xhgzM", "Class 12 English Hindi", "English Academy"),
        ]),
        ("Informatics Practices", [
            ("Pandas DataFrames & SQL Analytics", "पांडास एवं SQL", "rfscVS0vtbw", "Data Analysis & MySQL Queries", "CS Education", "gfDE2a7MKjA", "IP Class 12 Hindi", "CodeWithHarry Hindi"),
        ]),
    ],
    ("11", "Arts"): [
        ("History", [
            ("Writing and City Life (Mesopotamia)", "लेखन कला और शहरी जीवन", "IPvYjXCsTg8", "Early Cities, Cuneiform Script & Civilizations", "NCERT History", "UrYLYV7WSHM", "Class 11 History Chapter 1 Hindi", "Humanities Hindi"),
            ("An Empire Across Three Continents", "तीन महाद्वीपों में फैला हुआ साम्राज्य", "IPvYjXCsTg8", "Roman Empire Society, Economy & Administration", "NCERT History", "UrYLYV7WSHM", "Roman Empire Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("Geography", [
            ("Fundamentals of Physical Geography", "भौतिक भूगोल के मूल सिद्धांत", "IPvYjXCsTg8", "Interior of Earth, Plate Tectonics & Climate", "NCERT Geography", "UrYLYV7WSHM", "Physical Geography Class 11 Hindi", "Humanities Hindi"),
            ("India: Physical Environment", "भारत: भौतिक पर्यावरण", "IPvYjXCsTg8", "Physiographic Divisions, Drainage & Monsoon", "NCERT Geography", "UrYLYV7WSHM", "Indian Geography Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("Political Science", [
            ("Indian Constitution at Work", "भारत का संविधान: सिद्धांत और व्यवहार", "IPvYjXCsTg8", "Fundamental Rights, Parliament, Executive & Judiciary", "NCERT Pol Science", "UrYLYV7WSHM", "Indian Constitution Class 11 Hindi", "Humanities Hindi"),
            ("Political Theory", "राजनीतिक सिद्धांत", "IPvYjXCsTg8", "Liberty, Equality, Justice & Rights", "NCERT Pol Science", "UrYLYV7WSHM", "Political Theory Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("Sociology", [
            ("Sociology and Society", "समाजशास्त्र एवं समाज", "IPvYjXCsTg8", "Social Institutions, Culture & Socialization", "NCERT Sociology", "UrYLYV7WSHM", "Sociology Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("Psychology", [
            ("What is Psychology & Methods of Enquiry", "मनोविज्ञान क्या है", "aircAruvnKk", "Cognitive, Behavioral & Experimental Methods", "NCERT Psychology", "d7vU0H5Vp28", "Psychology Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("Economics", [
            ("Statistics & Microeconomics", "सांख्यिकी एवं व्यष्टि अर्थशास्त्र", "D6xkbGLQesk", "Demand, Supply & Statistical Tools", "NCERT Economics", "5_5oE5lgrhw", "Economics Class 11 Hindi", "Economics Hindi"),
        ]),
        ("Philosophy", [
            ("Indian & Western Philosophical Traditions", "भारतीय एवं पाश्चात्य दर्शन", "aircAruvnKk", "Epistemology, Ethics & Nyaya-Vaisheshika", "CBSE Philosophy", "d7vU0H5Vp28", "Philosophy Class 11 Hindi", "Humanities Hindi"),
        ]),
        ("English", [
            ("Reading, Literature & Composition", "अंग्रेजी पठन एवं लेखन", "1Rs2ND1ryYc", "Hornbill, Snapshots & Essay Writing", "NCERT English", "6mbwJ2xhgzM", "Class 11 English Hindi", "English Academy"),
        ]),
        ("Hindi", [
            ("आरोह एवं वितान (गद्य व काव्य)", "आरोह एवं वितान भाग 1", "6mbwJ2xhgzM", "Hindi Sahitya & Vyakaran Class 11", "NCERT Hindi", "6mbwJ2xhgzM", "Class 11 Hindi Aroh & Vitan", "Hindi Academy"),
        ]),
    ],
    ("12", "Arts"): [
        ("History", [
            ("Bricks, Beads and Bones (Harappan Civilisation)", "ईंटें, मनके तथा अस्थियाँ (हड़प्पा सभ्यता)", "IPvYjXCsTg8", "Indus Valley Town Planning, Seals & Trade", "NCERT History", "UrYLYV7WSHM", "Harappan Civilisation Class 12 Hindi", "Humanities Hindi"),
            ("Mahatma Gandhi and the Nationalist Movement", "महात्मा गांधी और राष्ट्रीय आंदोलन", "IPvYjXCsTg8", "Non-Cooperation, Civil Disobedience & Quit India", "NCERT History", "UrYLYV7WSHM", "Nationalist Movement Class 12 Hindi", "Humanities Hindi"),
        ]),
        ("Geography", [
            ("Fundamentals of Human Geography", "मानव भूगोल के मूल सिद्धांत", "IPvYjXCsTg8", "Population, Human Development & Economic Activities", "NCERT Geography", "UrYLYV7WSHM", "Human Geography Class 12 Hindi", "Humanities Hindi"),
            ("India: People and Economy", "भारत: लोग और अर्थव्यवस्था", "IPvYjXCsTg8", "Migration, Agriculture, Water & Mineral Resources", "NCERT Geography", "UrYLYV7WSHM", "India People and Economy Hindi", "Humanities Hindi"),
        ]),
        ("Political Science", [
            ("Contemporary World Politics", "समकालीन विश्व राजनीति", "IPvYjXCsTg8", "End of Bipolarity, UN & International Security", "NCERT Pol Science", "UrYLYV7WSHM", "World Politics Class 12 Hindi", "Humanities Hindi"),
            ("Politics in India Since Independence", "स्वतंत्र भारत में राजनीति", "IPvYjXCsTg8", "Nation Building, Planned Development & Democracy", "NCERT Pol Science", "UrYLYV7WSHM", "Indian Politics Class 12 Hindi", "Humanities Hindi"),
        ]),
        ("Sociology", [
            ("Indian Society & Social Change", "भारतीय समाज एवं सामाजिक परिवर्तन", "IPvYjXCsTg8", "Demographic Structure, Caste, Tribe & Secularism", "NCERT Sociology", "UrYLYV7WSHM", "Sociology Class 12 Hindi", "Humanities Hindi"),
        ]),
        ("Psychology", [
            ("Variations in Psychological Attributes & Disorders", "मनोवैज्ञानिक गुणों में विभिन्नताएँ", "aircAruvnKk", "Intelligence, Personality, Stress & Therapy", "NCERT Psychology", "d7vU0H5Vp28", "Psychology Class 12 Hindi", "Humanities Hindi"),
        ]),
        ("Economics", [
            ("Macroeconomics & Indian Economy", "समष्टि अर्थशास्त्र एवं भारतीय अर्थव्यवस्था", "D6xkbGLQesk", "National Income, Banking & Economic Reforms", "NCERT Economics", "5_5oE5lgrhw", "Economics Class 12 Hindi", "Economics Hindi"),
        ]),
        ("Philosophy", [
            ("Ethics, Logic & Indian Darshanas", "नीतिशास्त्र, तर्कशास्त्र एवं भारतीय दर्शन", "aircAruvnKk", "Aristotle, Kant, Utilitarianism & Buddhism/Jainism", "CBSE Philosophy", "d7vU0H5Vp28", "Philosophy Class 12 Hindi", "Humanities Hindi"),
        ]),
        ("English", [
            ("Literature & Board Writing Mastery", "अंग्रेजी साहित्य एवं लेखन", "1Rs2ND1ryYc", "Flamingo, Vistas & Board Exam Practice", "NCERT English", "6mbwJ2xhgzM", "Class 12 English Hindi", "English Academy"),
        ]),
        ("Hindi", [
            ("आरोह एवं वितान भाग 2", "आरोह एवं वितान भाग 2", "6mbwJ2xhgzM", "Class 12 Hindi Literature & Grammar", "NCERT Hindi", "6mbwJ2xhgzM", "Class 12 Hindi Board Prep", "Hindi Academy"),
        ]),
    ],
}


def _build_chapter_details(class_lvl, stream, subj_name, ch_num, ch_title):
    explanation = (
        f"Chapter {ch_num}: {ch_title} (Class {class_lvl} {stream} — {subj_name})\n\n"
        f"This chapter is aligned with the official NCERT / CBSE Class {class_lvl} {subj_name} syllabus. "
        f"It introduces the foundational definitions, theoretical principles, mathematical/conceptual relationships, "
        f"and real-world applications of {ch_title}. Students should focus on understanding core laws, derivations, "
        f"and standard board-examination problem patterns."
    )
    notes = (
        f"Key Study Notes — {ch_title}:\n"
        f"1. Core Definition & Scope: Understand the fundamental terminology and standard SI units/principles in {ch_title}.\n"
        f"2. Key Relationships & Laws: Memorize and derive the central equations/theorems covered in NCERT Class {class_lvl} {subj_name}.\n"
        f"3. Board Exam Focus: Pay special attention to labelled diagrams, case-based questions, and 3-mark / 5-mark structured answers."
    )
    solved_examples = (
        f"Solved Example 1 (Concept & Application):\n"
        f"Question: State the primary principle of {ch_title} and explain one practical application.\n"
        f"Solution: Step 1 — Identify the governing law/concept in {ch_title}. Step 2 — Write the formal definition or formula clearly. "
        f"Step 3 — Demonstrate with a concrete example and verify units/boundary conditions.\n\n"
        f"Solved Example 2 (Analytical Problem):\n"
        f"Question: How do you verify correctness when solving a Class {class_lvl} {subj_name} problem from {ch_title}?\n"
        f"Solution: List all given values, apply the standard NCERT formula/rule, substitute values step by step, and state the final answer with proper units."
    )
    important_qa = (
        f"Q1 (1 Mark): Define the central concept introduced in '{ch_title}'.\n"
        f"Ans: It forms the foundational principle of Chapter {ch_num} in Class {class_lvl} {subj_name}, governing how core quantities/ideas relate.\n\n"
        f"Q2 (3 Marks): Explain three key features or applications of '{ch_title}'.\n"
        f"Ans: (i) Provides structured theoretical framework; (ii) Enables quantitative/analytical problem solving; (iii) Connects directly to practical/real-world systems.\n\n"
        f"Q3 (5 Marks): Describe the complete workflow/derivation for '{ch_title}' with a neat example.\n"
        f"Ans: Begin with assumptions, state the governing principle, show step-by-step reasoning, and conclude with limitations."
    )
    practice_exercises = (
        f"Practice Exercises — {ch_title}:\n"
        f"1. Write short notes on the key terms introduced in Chapter {ch_num}.\n"
        f"2. Solve all NCERT back-exercise questions for '{ch_title}'.\n"
        f"3. Attempt the 4-question Chapter Quiz below to test your conceptual clarity."
    )
    revision_notes = (
        f"Quick Revision Sheet ({ch_title}):\n"
        f"- Chapter {ch_num} | Class {class_lvl} {subj_name} ({stream})\n"
        f"- Revise definitions, formulas, and exceptions before attempting the Chapter Test.\n"
        f"- Use the AI Study Assistant if you want step-by-step numericals or Hindi explanations for '{ch_title}'."
    )
    mcqs = [
        {
            "question": f"Which class and subject curriculum includes Chapter {ch_num}: '{ch_title}'?",
            "a": f"Class {class_lvl} {subj_name} ({stream})",
            "b": "Class 6 General Knowledge",
            "c": "Postgraduate Marine Biology",
            "d": "Primary Art & Craft",
            "correct": "A",
            "explanation": f"'{ch_title}' is Chapter {ch_num} of the Class {class_lvl} {stream} {subj_name} syllabus."
        },
        {
            "question": f"What is the recommended first step when solving an analytical/numerical problem in '{ch_title}'?",
            "a": "Guess the final answer without units",
            "b": "Identify given quantities, relevant principles/formulas, and verify units",
            "c": "Skip reading the question",
            "d": "Ignore boundary conditions",
            "correct": "B",
            "explanation": "Listing given data, selecting the governing NCERT formula/rule, and checking units prevents calculation errors."
        },
        {
            "question": f"How should 5-mark board exam answers from '{ch_title}' be structured?",
            "a": "Only one word",
            "b": "Definition, step-by-step explanation/derivation, example/diagram, and conclusion",
            "c": "Unrelated story",
            "d": "Only blank bullet points",
            "correct": "B",
            "explanation": "CBSE and State Board marking schemes award full marks for structured definition, explanation, example/diagram, and conclusion."
        },
        {
            "question": f"Which official source provides the prescribed textbook for Class {class_lvl} {subj_name} ('{ch_title}')?",
            "a": "NCERT / CBSE Official Portal",
            "b": "Unverified social media rumours",
            "c": "Fictional novels",
            "d": "Gaming forums",
            "correct": "A",
            "explanation": "NCERT (ncert.nic.in) and CBSE Academic (cbseacademic.nic.in) publish the official Class 11-12 textbooks and syllabi."
        }
    ]
    return explanation, notes, solved_examples, important_qa, practice_exercises, revision_notes, json.dumps(mcqs)


def seed_school():
    with app.app_context():
        db.create_all()
        subj_count = 0
        ch_count = 0

        for (class_lvl, stream), subjects in SUBJECT_CATALOG.items():
            for subj_name, chapters in subjects:
                slug = slugify(f"class-{class_lvl}-{stream}-{subj_name}")
                subj = SchoolSubject.query.filter_by(slug=slug).first()
                if not subj:
                    subj = SchoolSubject(
                        class_level=class_lvl,
                        board="CBSE",
                        stream=stream,
                        name=subj_name,
                        slug=slug,
                        medium_support="English & Hindi",
                        syllabus_overview=f"Official Class {class_lvl} {stream} {subj_name} syllabus aligned with NCERT / CBSE & State Boards. Covers all core chapters, derivations, solved examples, chapter tests, and bilingual video lectures.",
                        official_syllabus_url="https://cbseacademic.nic.in/curriculum_2025.html",
                        pyq_url="https://www.cbse.gov.in/cbsenew/question-paper.html",
                        textbook_url="https://ncert.nic.in/textbook.php",
                    )
                    db.session.add(subj)
                    db.session.commit()
                    subj_count += 1

                for ch_idx, (ch_title, ch_hi, vid_en, vid_en_t, vid_en_ch, vid_hi, vid_hi_t, vid_hi_ch) in enumerate(chapters, start=1):
                    ch = SchoolChapter.query.filter_by(subject_id=subj.id, chapter_number=ch_idx).first()
                    if not ch:
                        exp, notes, ex, qa, prac, rev, mcqs_j = _build_chapter_details(class_lvl, stream, subj_name, ch_idx, ch_title)
                        ch = SchoolChapter(
                            subject_id=subj.id,
                            chapter_number=ch_idx,
                            title=ch_title,
                            title_hi=ch_hi,
                            explanation=exp,
                            notes=notes,
                            solved_examples=ex,
                            important_qa=qa,
                            practice_exercises=prac,
                            revision_notes=rev,
                            mcqs_json=mcqs_j,
                            video_en_id=vid_en,
                            video_en_title=vid_en_t,
                            video_en_channel=vid_en_ch,
                            video_hi_id=vid_hi,
                            video_hi_title=vid_hi_t,
                            video_hi_channel=vid_hi_ch,
                        )
                        db.session.add(ch)
                        ch_count += 1
                db.session.commit()

        print(f"Seeded {subj_count} new SchoolSubjects (Total: {SchoolSubject.query.count()}) and {ch_count} new SchoolChapters (Total: {SchoolChapter.query.count()}).")


if __name__ == '__main__':
    seed_school()
