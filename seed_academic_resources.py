"""
seed_academic_resources.py — Populates authentic, verified Textbooks,
Reference Books, Research Papers, and Academic Journals across all 15 categories.
Uses only real authors, publishers, and official/open-access institutional sources.
"""
import sys
sys.path.insert(0, '.')

from app import app
from models import db, AcademicResource

RESOURCES = [
    # 1. Computer Science and IT
    ("Structure and Interpretation of Computer Programs (SICP)", "Textbook", "Computer Science and IT", "Computer Science",
     "Harold Abelson, Gerald Jay Sussman", "MIT Press", "1996", "2nd Edition",
     "Foundational MIT computer science textbook covering abstraction, recursion, higher-order procedures, and interpreters.",
     "MIT Press / MIT OCW", "https://mitpress.mit.edu/9780262510875/structure-and-interpretation-of-computer-programs/",
     "https://web.mit.edu/6.001/6.037/sicp.pdf", True, True),
    ("Introduction to Algorithms (CLRS)", "Reference Book", "Computer Science and IT", "Algorithms & Data Structures",
     "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein", "MIT Press", "2022", "4th Edition",
     "Comprehensive reference on algorithm design, asymptotic analysis, graph algorithms, dynamic programming, and NP-completeness.",
     "MIT Press", "https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/",
     None, False, True),
    ("Operating Systems: Three Easy Pieces (OSTEP)", "Textbook", "Computer Science and IT", "Operating Systems",
     "Remzi H. Arpaci-Dusseau, Andrea C. Arpaci-Dusseau", "Arpaci-Dusseau Books", "2018", "1.01 Edition",
     "Open-access university textbook on virtualization, concurrency, threads, locks, and file systems.",
     "University of Wisconsin-Madison (OSTEP)", "https://pages.cs.wisc.edu/~remzi/OSTEP/",
     "https://pages.cs.wisc.edu/~remzi/OSTEP/preface.pdf", True, True),

    # 2. Programming and Software Development
    ("Think Python: How to Think Like a Computer Scientist", "Textbook", "Programming and Software Development", "Python Programming",
     "Allen B. Downey", "Green Tea Press / O'Reilly Media", "2015", "2nd Edition",
     "Beginner-to-intermediate Python textbook covering functions, recursion, data structures, and object-oriented programming.",
     "Green Tea Press", "https://greenteapress.com/wp/think-python-2e/",
     "https://greenteapress.com/thinkpython2/thinkpython2.pdf", True, True),
    ("The Rust Programming Language", "Textbook", "Programming and Software Development", "Systems Programming",
     "Steve Klabnik, Carol Nichols", "No Starch Press / Rust Foundation", "2023", "2nd Edition",
     "Official open-access guide to Rust ownership, borrowing, lifetimes, concurrency, and safe systems programming.",
     "Rust Official Documentation", "https://doc.rust-lang.org/book/",
     None, True, True),
    ("The C Programming Language", "Reference Book", "Programming and Software Development", "C Programming",
     "Brian W. Kernighan, Dennis M. Ritchie", "Prentice Hall", "1988", "2nd Edition (ANSI C)",
     "Classic authoritative reference on C syntax, pointers, arrays, structures, memory allocation, and standard I/O.",
     "MIT / Bell Labs Reference", "https://www.pearson.com/en-us/subject-catalog/p/c-programming-language/P200000003329",
     None, False, True),
    ("A Tour of C++", "Reference Book", "Programming and Software Development", "C++ Programming",
     "Bjarne Stroustrup", "Addison-Wesley", "2022", "3rd Edition (C++20)",
     "Concise overview of modern C++20 by its creator, covering classes, RAII, templates, STL containers, and concurrency.",
     "stroustrup.com", "https://www.stroustrup.com/tour3.html",
     None, False, True),
    ("Think Java: How to Think Like a Computer Scientist", "Textbook", "Programming and Software Development", "Java Programming",
     "Allen B. Downey, Chris Mayfield", "Green Tea Press / O'Reilly Media", "2019", "2nd Edition",
     "Open-access Java textbook covering OOP, recursion, arrays, inheritance, and data structures.",
     "Green Tea Press", "https://greenteapress.com/wp/think-java-2e/",
     "https://greenteapress.com/thinkjava7/thinkjava7.pdf", True, True),
    ("React Official Documentation & Learn Guide", "Reference Book", "Web Development and Full Stack Development", "React & MERN Stack",
     "Meta Open Source & React Team", "Meta Platforms", "2025", "React 19 Docs",
     "Official interactive documentation covering components, hooks, state management, effects, and server components.",
     "react.dev", "https://react.dev/learn",
     None, True, True),
    ("Node.js Official API & Learning Guides", "Reference Book", "Web Development and Full Stack Development", "Node.js & Backend",
     "OpenJS Foundation & Node.js Contributors", "OpenJS Foundation", "2025", "LTS Documentation",
     "Official documentation for Node.js event loop, streams, Express/HTTP servers, and asynchronous I/O.",
     "nodejs.org", "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs",
     None, True, True),
    ("AWS Well-Architected Framework", "Reference Book", "Cloud Computing and DevOps", "AWS Cloud",
     "Amazon Web Services Architecture Team", "Amazon Web Services", "2024", "Official Whitepaper",
     "Official AWS architectural guide covering operational excellence, security, reliability, performance efficiency, and cost optimization.",
     "AWS Documentation", "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html",
     "https://docs.aws.amazon.com/pdfs/wellarchitected/latest/framework/wellarchitected-framework.pdf", True, True),
    ("Microsoft Azure Cloud Adoption & Architecture Guide", "Reference Book", "Cloud Computing and DevOps", "Microsoft Azure",
     "Microsoft Cloud Architecture Team", "Microsoft Learn", "2025", "Official Docs",
     "Official Microsoft documentation on Azure compute, AKS, VNets, identity, and cloud-native design patterns.",
     "Microsoft Learn", "https://learn.microsoft.com/en-us/azure/architecture/",
     None, True, True),
    ("Pro Git", "Textbook", "Cloud Computing and DevOps", "DevOps & Version Control",
     "Scott Chacon, Ben Straub", "Apress", "2014", "2nd Edition",
     "Complete open-access book on Git internals, branching, merging, rebasing, and distributed DevOps workflows.",
     "git-scm.com", "https://git-scm.com/book/en/v2",
     None, True, True),
    ("ISTQB Certified Tester Foundation Level (CTFL) Syllabus", "Reference Book", "Programming and Software Development", "Software Testing & QA",
     "ISTQB Working Group", "ISTQB", "2023", "Version 4.0",
     "Official international syllabus for software testing fundamentals, black-box/white-box testing, test management, and defect lifecycle.",
     "ISTQB Official", "https://www.istqb.org/certifications/certified-tester-foundation-level",
     None, True, True),

    # 3. Web Development and Full Stack Development
    ("Eloquent JavaScript", "Textbook", "Web Development and Full Stack Development", "JavaScript & Web Dev",
     "Marijn Haverbeke", "No Starch Press", "2024", "4th Edition",
     "Modern introduction to JavaScript, DOM manipulation, asynchronous programming, and Node.js.",
     "eloquentjavascript.net", "https://eloquentjavascript.net/",
     "https://eloquentjavascript.net/Eloquent_JavaScript_small.pdf", True, True),
    ("MDN Web Docs: Web Technology Reference", "Reference Book", "Web Development and Full Stack Development", "HTML, CSS & Web APIs",
     "Mozilla Contributors", "Mozilla Foundation", "2025", "Living Standard",
     "Authoritative reference documentation for HTML5, CSS3, JavaScript, HTTP, and browser APIs.",
     "MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Web",
     None, True, True),

    # 4. Artificial Intelligence and Machine Learning
    ("Deep Learning", "Textbook", "Artificial Intelligence and Machine Learning", "Deep Learning",
     "Ian Goodfellow, Yoshua Bengio, Aaron Courville", "MIT Press", "2016", "1st Edition",
     "Authoritative textbook on deep feedforward networks, CNNs, RNNs, optimization, and generative models.",
     "deeplearningbook.org (MIT Press)", "https://www.deeplearningbook.org/",
     None, True, True),
    ("Attention Is All You Need", "Research Paper", "Artificial Intelligence and Machine Learning", "Transformers & NLP",
     "Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Lukasz Kaiser, Illia Polosukhin",
     "NeurIPS / arXiv", "2017", "Conference Paper",
     "Seminal research paper introducing the Transformer architecture based solely on self-attention mechanisms.",
     "arXiv (Cornell University)", "https://arxiv.org/abs/1706.03762",
     "https://arxiv.org/pdf/1706.03762.pdf", True, True),
    ("Digital Image Processing", "Reference Book", "Artificial Intelligence and Machine Learning", "Image & Video Processing",
     "Rafael C. Gonzalez, Richard E. Woods", "Pearson", "2018", "4th Edition",
     "Standard reference textbook covering spatial filtering, frequency domain transforms, morphological processing, and image segmentation.",
     "Pearson Education", "https://www.pearson.com/en-us/subject-catalog/p/digital-image-processing/P200000003224",
     None, False, True),
    ("Journal of Machine Learning Research (JMLR)", "Academic Journal", "Artificial Intelligence and Machine Learning", "Machine Learning",
     "JMLR Editorial Board", "JMLR.org", "2025", "Open-Access Journal",
     "Peer-reviewed open-access academic journal publishing original research in statistical learning, neural networks, and AI.",
     "JMLR", "https://www.jmlr.org/",
     None, True, True),

    # 5. Data Science and Data Analytics
    ("An Introduction to Statistical Learning (with Python)", "Textbook", "Data Science and Data Analytics", "Data Science",
     "Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani, Jonathan Taylor", "Springer", "2023", "1st Python Edition",
     "Accessible textbook on regression, classification, resampling, regularization, tree-based methods, and unsupervised learning.",
     "statlearning.com", "https://www.statlearning.com/",
     "https://www.statlearning.com/s/ISLP_website.pdf", True, True),
    ("Python Data Science Handbook", "Reference Book", "Data Science and Data Analytics", "Python Data Analytics",
     "Jake VanderPlas", "O'Reilly Media", "2022", "2nd Edition",
     "Practical guide to IPython, NumPy, Pandas, Matplotlib, and Scikit-Learn for scientific computing.",
     "jakevdp.github.io", "https://jakevdp.github.io/PythonDataScienceHandbook/",
     None, True, True),

    # 6. Cybersecurity and Networking
    ("NIST Cybersecurity Framework (CSF) 2.0", "Reference Book", "Cybersecurity and Networking", "Cybersecurity",
     "National Institute of Standards and Technology", "NIST (U.S. Dept. of Commerce)", "2024", "Version 2.0",
     "Official open-access cybersecurity governance, risk management, detection, and incident response standard.",
     "NIST CSRC", "https://csrc.nist.gov/pubs/cswp/29/the-nist-cybersecurity-framework-csf-20/final",
     "https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf", True, True),
    ("Computer Networking: Principles, Protocols and Practice", "Textbook", "Cybersecurity and Networking", "Computer Networks",
     "Olivier Bonaventure", "UCLouvain (Open Textbook)", "2021", "3rd Edition",
     "Open-access university textbook on TCP/IP, DNS, HTTP, routing protocols, and network security.",
     "Computer Networking Open Book", "https://www.computer-networking.info/",
     None, True, True),

    # 7. Database Management Systems
    ("Database System Concepts", "Reference Book", "Database Management Systems", "DBMS & SQL",
     "Abraham Silberschatz, Henry F. Korth, S. Sudarshan", "McGraw-Hill", "2019", "7th Edition",
     "Classic database systems textbook covering relational algebra, SQL, normalization, indexing, and ACID transactions.",
     "db-book.com", "https://www.db-book.com/",
     None, False, True),
    ("PostgreSQL 17 Official Documentation", "Reference Book", "Database Management Systems", "Relational Databases",
     "The PostgreSQL Global Development Group", "PostgreSQL", "2024", "17.x",
     "Complete open-source manual covering SQL syntax, query optimization, MVCC concurrency, and indexing.",
     "postgresql.org", "https://www.postgresql.org/docs/current/",
     None, True, True),

    # 8. Cloud Computing and DevOps
    ("Site Reliability Engineering: How Google Runs Production Systems", "Reference Book", "Cloud Computing and DevOps", "Cloud & DevOps",
     "Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Richard Murphy", "O'Reilly Media / Google", "2016", "1st Edition",
     "Open-access engineering book on SLIs/SLOs, monitoring, distributed consensus, incident response, and automation.",
     "Google SRE Books", "https://sre.google/sre-book/table-of-contents/",
     None, True, True),
    ("The NIST Definition of Cloud Computing (SP 800-145)", "Research Paper", "Cloud Computing and DevOps", "Cloud Architecture",
     "Peter Mell, Timothy Grance", "NIST", "2011", "SP 800-145",
     "Foundational specification defining IaaS, PaaS, SaaS service models and public/private/hybrid deployment models.",
     "NIST CSRC", "https://csrc.nist.gov/pubs/sp/800/145/final",
     "https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf", True, True),

    # 9. Mathematics and Statistics
    ("Calculus Volume 1", "Textbook", "Mathematics and Statistics", "Mathematics",
     "Gilbert Strang, Edwin Herman", "OpenStax (Rice University)", "2016", "OpenStax Edition",
     "Peer-reviewed open-access textbook on limits, derivatives, applications of differentiation, and integration.",
     "OpenStax", "https://openstax.org/details/books/calculus-volume-1",
     None, True, True),
    ("Introductory Statistics 2e", "Textbook", "Mathematics and Statistics", "Statistics",
     "Barbara Illowsky, Susan Dean", "OpenStax (Rice University)", "2023", "2nd Edition",
     "Open-access textbook covering probability, sampling distributions, hypothesis testing, and regression.",
     "OpenStax", "https://openstax.org/details/books/introductory-statistics-2e",
     None, True, True),

    # 10. Physics and Chemistry
    ("University Physics Volume 1", "Textbook", "Physics and Chemistry", "Physics",
     "Samuel J. Ling, Jeff Sanny, William Moebs", "OpenStax (Rice University)", "2016", "OpenStax Edition",
     "Comprehensive mechanics, oscillations, waves, and thermodynamics textbook for science and engineering.",
     "OpenStax", "https://openstax.org/details/books/university-physics-volume-1",
     None, True, True),
    ("Chemistry 2e", "Textbook", "Physics and Chemistry", "Chemistry",
     "Paul Flowers, Klaus Theopold, Richard Langley, William R. Robinson", "OpenStax (Rice University)", "2019", "2nd Edition",
     "Peer-reviewed general chemistry textbook covering stoichiometry, bonding, thermodynamics, kinetics, and electrochemistry.",
     "OpenStax", "https://openstax.org/details/books/chemistry-2e",
     None, True, True),

    # 11. Biology and Biotechnology
    ("Biology 2e", "Textbook", "Biology and Biotechnology", "Biology",
     "Mary Ann Clark, Matthew Douglas, Jung Choi", "OpenStax (Rice University)", "2018", "2nd Edition",
     "Peer-reviewed biology textbook covering cell structure, genetics, molecular biology, evolution, and ecology.",
     "OpenStax", "https://openStax.org/details/books/biology-2e",
     None, True, True),
    ("Molecular Biology of the Cell (NCBI Bookshelf)", "Reference Book", "Biology and Biotechnology", "Biotechnology",
     "Bruce Alberts, Alexander Johnson, Julian Lewis, Martin Raff, Keith Roberts, Peter Walter", "Garland Science / NCBI", "2002", "4th Edition",
     "Authoritative cell and molecular biology reference hosted freely on the National Library of Medicine NCBI Bookshelf.",
     "NCBI Bookshelf (NIH)", "https://www.ncbi.nlm.nih.gov/books/NBK21054/",
     None, True, True),

    # 12. Medical and Allied Health Sciences, including BPT
    ("Anatomy and Physiology 2e", "Textbook", "Medical and Allied Health Sciences, including BPT", "Anatomy & Physiology (BPT)",
     "J. Gordon Betts, Kelly A. Young, James A. Wise, Eddie Johnson", "OpenStax (Rice University)", "2022", "2nd Edition",
     "Open-access anatomy and physiology textbook covering musculoskeletal, nervous, cardiovascular, and respiratory systems.",
     "OpenStax", "https://openstax.org/details/books/anatomy-and-physiology-2e",
     None, True, True),
    ("Physical Therapy & Rehabilitation Journal (PTJ)", "Academic Journal", "Medical and Allied Health Sciences, including BPT", "Physiotherapy (BPT)",
     "American Physical Therapy Association (APTA)", "Oxford University Press", "2025", "Peer-Reviewed Journal",
     "Leading international peer-reviewed journal for physiotherapy research, biomechanics, neurorehabilitation, and clinical trials.",
     "Oxford Academic (PTJ)", "https://academic.oup.com/ptj",
     None, False, True),

    # 13. Business, Commerce and Management
    ("Principles of Accounting, Volume 1: Financial Accounting", "Textbook", "Business, Commerce and Management", "Accountancy & Commerce",
     "Mitchell Franklin, Patty Graybeal, Dixon Cooper", "OpenStax (Rice University)", "2019", "OpenStax Edition",
     "Open-access financial accounting textbook covering double-entry bookkeeping, financial statements, and ratio analysis.",
     "OpenStax", "https://openstax.org/details/books/principles-financial-accounting",
     None, True, True),
    ("Principles of Management", "Textbook", "Business, Commerce and Management", "Business & Management",
     "David S. Bright, Anastasia H. Cortes", "OpenStax (Rice University)", "2019", "OpenStax Edition",
     "Peer-reviewed management textbook covering organizational strategy, leadership, operations, and human resource management.",
     "OpenStax", "https://openstax.org/details/books/principles-management",
     None, True, True),

    # 14. Humanities and Arts
    ("Introduction to Philosophy", "Textbook", "Humanities and Arts", "Philosophy",
     "Nathan Smith", "OpenStax (Rice University)", "2022", "OpenStax Edition",
     "Peer-reviewed introduction to epistemology, metaphysics, ethics, logic, and political philosophy.",
     "OpenStax", "https://openstax.org/details/books/introduction-philosophy",
     None, True, True),
    ("Introduction to Sociology 3e", "Textbook", "Humanities and Arts", "Sociology",
     "Tonja R. Conerly, Kathleen Holmes, Asha Lal Tamang", "OpenStax (Rice University)", "2021", "3rd Edition",
     "Open-access sociology textbook covering culture, socialization, social stratification, and institutions.",
     "OpenStax", "https://openstax.org/details/books/introduction-sociology-3e",
     None, True, True),

    # 15. Class 11 and Class 12 all streams and subjects
    ("NCERT Official Textbooks Portal (Class XI & XII — All Streams)", "Textbook", "Class 11 and Class 12", "All Streams (Science, Commerce, Arts)",
     "National Council of Educational Research and Training (NCERT)", "NCERT, New Delhi", "2024", "Rationalised Edition",
     "Official Government of India NCERT textbooks for Class 11 and Class 12 Physics, Chemistry, Maths, Biology, CS, Accountancy, Business Studies, Economics, History, Geography, Political Science, Sociology, Psychology, English, and Hindi.",
     "NCERT Official Portal", "https://ncert.nic.in/textbook.php",
     None, True, True),
    ("DIKSHA National Digital Infrastructure for School Education", "Reference Book", "Class 11 and Class 12", "CBSE & State Boards (Class 11-12)",
     "Ministry of Education, Government of India", "NCERT / MoE", "2025", "Digital Repository",
     "Official e-content, QR-linked chapter explanations, and video lessons aligned to CBSE and State Board Class 11-12 curricula.",
     "DIKSHA Gov. of India", "https://diksha.gov.in/",
     None, True, True),
]


def seed_resources():
    with app.app_context():
        db.create_all()
        added = 0
        for row in RESOURCES:
            (title, rtype, cat, subj, authors, pub, year, ed, desc, src, orig_url, pdf_url, open_acc, avail) = row
            existing = AcademicResource.query.filter_by(title=title).first()
            if not existing:
                res = AcademicResource(
                    title=title,
                    resource_type=rtype,
                    category=cat,
                    subject=subj,
                    authors=authors,
                    publisher=pub,
                    publication_year=year,
                    edition=ed,
                    description=desc,
                    source_website=src,
                    original_url=orig_url,
                    pdf_url=pdf_url,
                    is_open_access=open_acc,
                    is_available=avail,
                )
                db.session.add(res)
                added += 1
        db.session.commit()
        print(f"Seeded {added} authentic academic resources (Total: {AcademicResource.query.count()}).")


if __name__ == '__main__':
    seed_resources()
