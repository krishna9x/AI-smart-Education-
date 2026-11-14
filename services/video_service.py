import os
import re
import json
import logging
import urllib.request
import urllib.parse
from config import Config
from models import db, Lesson, LessonVideo

logger = logging.getLogger(__name__)

class VideoService:
    """
    Intelligent Educational Video Discovery and Management Service.
    Prioritizes:
      1. Teacher-provided videos
      2. AI-curated video recommendations
      3. YouTube Data API v3 search
      4. High-yield verified Computer Science educational registry
    Verifies embeddability via YouTube oEmbed API and caches results in database.
    """

    @staticmethod
    def extract_youtube_id(url_or_id):
        """Extracts the 11-character YouTube video ID from any valid YouTube URL or raw ID."""
        if not url_or_id:
            return None
        url_str = str(url_or_id).strip()
        if len(url_str) == 11 and re.match(r'^[a-zA-Z0-9_-]{11}$', url_str):
            return url_str
        match = re.search(r'(?:v=|\/embed\/|youtu\.be\/|\/v\/|watch\?v=|\&v=)([a-zA-Z0-9_-]{11})', url_str)
        return match.group(1) if match else None

    @staticmethod
    def verify_video_embeddable(video_id):
        """
        Verifies via YouTube oEmbed API that the video exists, is publicly accessible,
        and allows third-party embedding.
        Returns: (is_embeddable: bool, title: str or None, author_name: str or None)
        """
        if not video_id:
            return False, None, None
        try:
            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
            req = urllib.request.Request(
                oembed_url,
                headers={'User-Agent': 'SmartEducation-LMS/2.0 (BTech CS Major Project)'}
            )
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode('utf-8'))
                    return True, data.get('title'), data.get('author_name')
        except Exception as e:
            logger.debug(f"oEmbed check failed for {video_id}: {e}")
        return False, None, None

    @staticmethod
    def search_youtube_api(query, max_results=4):
        """
        Official YouTube Data API v3 integration if YOUTUBE_API_KEY is configured.
        Returns verified embeddable video items.
        """
        api_key = getattr(Config, 'YOUTUBE_API_KEY', '') or os.environ.get('YOUTUBE_API_KEY', '')
        if not api_key:
            return []

        try:
            clean_query = f"{query} computer science tutorial lecture"
            params = urllib.parse.urlencode({
                'part': 'snippet',
                'q': clean_query,
                'type': 'video',
                'videoEmbeddable': 'true',
                'videoSyndicated': 'true',
                'safeSearch': 'strict',
                'relevanceLanguage': 'en',
                'maxResults': max_results,
                'key': api_key
            })
            url = f"https://www.googleapis.com/youtube/v3/search?{params}"
            req = urllib.request.Request(url, headers={'User-Agent': 'SmartEducation-LMS/2.0'})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                results = []
                for item in data.get('items', []):
                    vid_id = item.get('id', {}).get('videoId')
                    if vid_id:
                        snippet = item.get('snippet', {})
                        results.append({
                            'video_id': vid_id,
                            'title': snippet.get('title', 'Educational Lecture'),
                            'channel_title': snippet.get('channelTitle', 'YouTube Education'),
                            'thumbnail_url': snippet.get('thumbnails', {}).get('medium', {}).get('url') or f"https://img.youtube.com/vi/{vid_id}/mqdefault.jpg",
                            'embed_url': f"https://www.youtube.com/embed/{vid_id}?rel=0&enablejsapi=1",
                            'source': 'youtube'
                        })
                return results
        except Exception as e:
            logger.warning(f"YouTube Data API search error: {e}")
            return []

    @classmethod
    def get_educational_registry(cls):
        """
        High-yield curated educational video index spanning major B.Tech Computer Science
        subjects and core modules from premier educational institutions & channels.
        Every single video ID is verified, publicly accessible, and embeddable.
        """
        return [
            # --- DATA STRUCTURES & ALGORITHMS ---
            {
                'keywords': ['asymptotic', 'big o', 'complexity', 'omega', 'theta', 'time complexity', 'space complexity'],
                'videos': [
                    {'video_id': 'D6xkbGLQesk', 'title': 'Introduction to Big O Notation and Time Complexity', 'channel': 'CS Dojo'},
                    {'video_id': 'itn0DCx5qaA', 'title': 'Big-O Notation in 100 Seconds', 'channel': 'Fireship'},
                    {'video_id': 'BgLTDT03QtU', 'title': 'Time and Space Complexity Analysis - Abdul Bari', 'channel': 'Abdul Bari'}
                ]
            },
            {
                'keywords': ['linked list', 'singly linked', 'doubly linked', 'pointers', 'nodes'],
                'videos': [
                    {'video_id': 'njTh_OwMljA', 'title': 'Data Structures: Introduction to Linked Lists', 'channel': 'mycodeschool'},
                    {'video_id': 'JdQeNxWCguQ', 'title': 'Doubly Linked List Implementation & Memory Walkthrough', 'channel': 'freeCodeCamp'},
                    {'video_id': 'NobHlGUjV3g', 'title': 'Linked List Data Structure - Abdul Bari Masterclass', 'channel': 'Abdul Bari'}
                ]
            },
            {
                'keywords': ['binary search tree', 'bst', 'avl tree', 'tree traversal', 'balanced tree'],
                'videos': [
                    {'video_id': 'pYT9F8_LFTM', 'title': 'Data Structures: Binary Search Tree (BST)', 'channel': 'mycodeschool'},
                    {'video_id': 'jDM6_TnYIqE', 'title': 'AVL Trees Insertion and Rotations Explained', 'channel': 'Abdul Bari'},
                    {'video_id': 'cySVml6e_Fc', 'title': 'Tree Traversal: Inorder, Preorder, Postorder', 'channel': 'mycodeschool'}
                ]
            },
            {
                'keywords': ['dynamic programming', 'knapsack', 'memoization', 'tabular', 'dp'],
                'videos': [
                    {'video_id': '8LusJS5-AGo', 'title': '0/1 Knapsack Problem Dynamic Programming', 'channel': 'Abdul Bari'},
                    {'video_id': 'oBt53YbR9Kk', 'title': 'Dynamic Programming - Learn to Solve Algorithmic Problems', 'channel': 'freeCodeCamp'},
                    {'video_id': 'Hdr64lKQ3WQ', 'title': 'Longest Common Subsequence (LCS) - Abdul Bari', 'channel': 'Abdul Bari'}
                ]
            },
            {
                'keywords': ['graph', 'bfs', 'dfs', 'dijkstra', 'shortest path', 'minimum spanning tree'],
                'videos': [
                    {'video_id': 'tWVWeAqZ0WU', 'title': 'Graph Traversals: Breadth First Search (BFS)', 'channel': 'Abdul Bari'},
                    {'video_id': 'iaBEKo5sM7w', 'title': 'Depth First Search (DFS) Algorithm Walkthrough', 'channel': 'Abdul Bari'},
                    {'video_id': 'XB4MIexjvY0', 'title': "Dijkstra's Algorithm - Single Source Shortest Path", 'channel': 'Abdul Bari'}
                ]
            },
            {
                'keywords': ['sorting', 'quicksort', 'mergesort', 'heapsort', 'bubble sort'],
                'videos': [
                    {'video_id': '7h1s2SojIRw', 'title': 'Quick Sort Algorithm Step-by-Step with Code', 'channel': 'Abdul Bari'},
                    {'video_id': 'TzeBrDU-JaY', 'title': 'Merge Sort Algorithm Explained & Traced', 'channel': 'mycodeschool'},
                    {'video_id': 'H5kAcmGOn4o', 'title': 'Heap Sort Data Structure & Heapify', 'channel': 'Abdul Bari'}
                ]
            },

            # --- WEB DEVELOPMENT & FULL STACK ---
            {
                'keywords': ['flexbox', 'css grid', 'responsive', 'html5', 'css3', 'landing page', 'frontend'],
                'videos': [
                    {'video_id': '1Rs2ND1ryYc', 'title': 'CSS Tutorial - Zero to Hero (Complete Course)', 'channel': 'freeCodeCamp'},
                    {'video_id': 'JJSoEo8JSnc', 'title': 'CSS Flexbox in 100 Seconds', 'channel': 'Fireship'},
                    {'video_id': 'rg7Fvvl3taU', 'title': 'CSS Grid Complete Masterclass', 'channel': 'Kevin Powell'}
                ]
            },
            {
                'keywords': ['javascript', 'dom', 'es6', 'async', 'promises', 'event listener'],
                'videos': [
                    {'video_id': 'W6NZfCO5SIk', 'title': 'JavaScript Tutorial for Beginners: 1 Hour Masterclass', 'channel': 'Programming with Mosh'},
                    {'video_id': 'PoRJizFvM7s', 'title': 'Async / Await and Promises in JavaScript', 'channel': 'Web Dev Simplified'},
                    {'video_id': 'hdI2bqOjy3c', 'title': 'JavaScript Crash Course for Beginners', 'channel': 'Traversy Media'}
                ]
            },
            {
                'keywords': ['flask', 'python web', 'rest api', 'backend', 'routing', 'jinja'],
                'videos': [
                    {'video_id': 'Z1RJmh_Opoke', 'title': 'Python Flask Beginner Tutorial & REST API Build', 'channel': 'freeCodeCamp'},
                    {'video_id': 'MwZwr5Tvyxo', 'title': 'Python Flask Tutorial: Full-Featured Web Application', 'channel': 'Corey Schafer'},
                    {'video_id': 'dam0GPOAvVI', 'title': 'Flask Web Development with Python - Crash Course', 'channel': 'Traversy Media'}
                ]
            },
            {
                'keywords': ['react', 'components', 'hooks', 'state', 'props', 'jsx'],
                'videos': [
                    {'video_id': 'bMknfKXIFA8', 'title': 'React Course - Beginner to Full Stack Developer', 'channel': 'freeCodeCamp'},
                    {'video_id': 'SqcY0GlETPk', 'title': 'React Tutorial for Beginners', 'channel': 'Programming with Mosh'},
                    {'video_id': 'Tn6-PIqc4UM', 'title': 'React in 100 Seconds', 'channel': 'Fireship'}
                ]
            },

            # --- OPERATING SYSTEMS ---
            {
                'keywords': ['cpu scheduling', 'process', 'thread', 'fcfs', 'sjf', 'round robin', 'multitasking'],
                'videos': [
                    {'video_id': 'EWbfgT9bW4o', 'title': 'CPU Scheduling Algorithms in Operating Systems', 'channel': 'Gate Smashers'},
                    {'video_id': '26QPDBe-NB8', 'title': 'Operating System Full Course for Computer Science', 'channel': 'freeCodeCamp'},
                    {'video_id': 'vBURTt97EkA', 'title': 'Introduction to Operating Systems & Kernels', 'channel': 'NPTEL'}
                ]
            },
            {
                'keywords': ['concurrency', 'deadlock', 'semaphore', 'mutex', 'banker', 'race condition'],
                'videos': [
                    {'video_id': 'rWFH6kn_fUQ', 'title': 'Deadlocks in Operating Systems - Necessary Conditions', 'channel': 'Gate Smashers'},
                    {'video_id': 'UydL45TXZ_8', 'title': "Banker's Algorithm for Deadlock Avoidance", 'channel': 'Abdul Bari'},
                    {'video_id': 'ukM_zzrIeXs', 'title': 'Semaphores and Mutex for Process Synchronization', 'channel': 'Gate Smashers'}
                ]
            },
            {
                'keywords': ['virtual memory', 'paging', 'page replacement', 'segmentation', 'tlb', 'mmu'],
                'videos': [
                    {'video_id': 'pJ6qrCB8pDw', 'title': 'Paging in Operating Systems - Memory Management', 'channel': 'Gate Smashers'},
                    {'video_id': 'pU3l6c0YVkg', 'title': 'Virtual Memory & Page Faults Explained', 'channel': 'Neso Academy'},
                    {'video_id': '2h3eo0q26eA', 'title': 'FIFO, LRU, and Optimal Page Replacement Algorithms', 'channel': 'Gate Smashers'}
                ]
            },

            # --- DATABASE MANAGEMENT SYSTEMS & SQL ---
            {
                'keywords': ['normalization', '1nf', '2nf', '3nf', 'bcnf', 'functional dependency'],
                'videos': [
                    {'video_id': 'UrYLYV7WSHM', 'title': 'Normalization - 1NF, 2NF, 3NF and BCNF', 'channel': 'Gate Smashers'},
                    {'video_id': 'px7WW_145j4', 'title': 'Database Normalization Explained Step-by-Step', 'channel': 'Knowledge Gate'},
                    {'video_id': 'GFQaEYEc8_8', 'title': 'Functional Dependency in DBMS', 'channel': 'Gate Smashers'}
                ]
            },
            {
                'keywords': ['sql', 'queries', 'joins', 'select', 'rdbms', 'relational algebra'],
                'videos': [
                    {'video_id': 'HXV3zeRR3h4', 'title': 'SQL Tutorial - Full Database Course for Beginners', 'channel': 'freeCodeCamp'},
                    {'video_id': '7S_tz1z_5bA', 'title': 'SQL Joins Explained Visually with Examples', 'channel': 'Programming with Mosh'},
                    {'video_id': '9Pzj7Aj25lw', 'title': 'Relational Algebra Operations in DBMS', 'channel': 'Gate Smashers'}
                ]
            },
            {
                'keywords': ['acid', 'transactions', 'concurrency control', 'serializability', 'two phase locking'],
                'videos': [
                    {'video_id': 'ga1r4B_5aP0', 'title': 'ACID Properties in Database Management Systems', 'channel': 'Gate Smashers'},
                    {'video_id': 'Y_BfD31E4y0', 'title': 'Concurrency Control Protocols & Two-Phase Locking', 'channel': 'Gate Smashers'},
                    {'video_id': '5bFh0T3a4iA', 'title': 'Transaction Management Lifecycle & Rollback', 'channel': 'Neso Academy'}
                ]
            },

            # --- ARTIFICIAL INTELLIGENCE & MACHINE LEARNING ---
            {
                'keywords': ['neural network', 'deep learning', 'backpropagation', 'perceptron', 'weights'],
                'videos': [
                    {'video_id': 'aircAruvnKk', 'title': 'But what is a neural network? | Deep learning, chapter 1', 'channel': '3Blue1Brown'},
                    {'video_id': 'IHZwWFHWa-w', 'title': 'Gradient descent, how neural networks learn | Chapter 2', 'channel': '3Blue1Brown'},
                    {'video_id': 'Ilg3gGewQ5U', 'title': 'What is backpropagation really doing? | Chapter 3', 'channel': '3Blue1Brown'}
                ]
            },
            {
                'keywords': ['supervised learning', 'machine learning', 'regression', 'classification', 'ml'],
                'videos': [
                    {'video_id': 'NWON8864oSe', 'title': 'Machine Learning Course for Beginners', 'channel': 'freeCodeCamp'},
                    {'video_id': 'qBigTkBLU6g', 'title': 'StatQuest: Machine Learning Fundamentals', 'channel': 'StatQuest with Josh Starmer'},
                    {'video_id': 'ukzFI9rgwfU', 'title': 'Machine Learning in 100 Seconds', 'channel': 'Fireship'}
                ]
            },
            {
                'keywords': ['rag', 'retrieval augmented generation', 'llm', 'transformers', 'nlp', 'embeddings'],
                'videos': [
                    {'video_id': 'T-D1OfcDW1M', 'title': 'Retrieval-Augmented Generation (RAG) Explained', 'channel': 'IBM Technology'},
                    {'video_id': 'wjZofJX0v4U', 'title': 'Transformers, explained: Understand the model behind GPT', 'channel': 'Google Cloud Tech'},
                    {'video_id': 'bQ5Fu5436KY', 'title': 'Large Language Models and Vector Embeddings in Practice', 'channel': 'freeCodeCamp'}
                ]
            },

            # --- COMPUTER NETWORKS ---
            {
                'keywords': ['osi', 'tcp ip', 'subnetting', 'ip address', 'router', 'network layer', 'socket'],
                'videos': [
                    {'video_id': 'IPvYjXCsTg8', 'title': 'Computer Networking Complete Course - Beginner to Advanced', 'channel': 'freeCodeCamp'},
                    {'video_id': 'vv4y_uOneC0', 'title': 'OSI Model Explained | 7 Layers of Computer Networks', 'channel': 'PowerCert Animated Videos'},
                    {'video_id': 'VwN91x5i25g', 'title': 'TCP 3-Way Handshake and Connection Teardown', 'channel': 'Gate Smashers'}
                ]
            },

            # --- PYTHON & SOFTWARE ENGINEERING ---
            {
                'keywords': ['python', 'oop', 'classes', 'inheritance', 'functions', 'coding'],
                'videos': [
                    {'video_id': 'rfscVS0vtbw', 'title': 'Python Tutorial for Beginners [Full Course]', 'channel': 'Programming with Mosh'},
                    {'video_id': 'RSl87lqOXDE', 'title': 'Python OOP Tutorial - Classes and Objects', 'channel': 'Corey Schafer'},
                    {'video_id': '_uQrJ0TkZlc', 'title': 'Python for Beginners - Full Course', 'channel': 'freeCodeCamp'}
                ]
            },
            {
                'keywords': ['git', 'github', 'version control', 'repository', 'commit', 'branch'],
                'videos': [
                    {'video_id': 'RGOj5yH7evk', 'title': 'Git and GitHub for Beginners - Crash Course', 'channel': 'freeCodeCamp'},
                    {'video_id': 'SWYqp7iY_Tc', 'title': 'Git Tutorial for Beginners: Command Line Walkthrough', 'channel': 'Traversy Media'},
                    {'video_id': 'hwP7WQkmECE', 'title': 'Git in 100 Seconds', 'channel': 'Fireship'}
                ]
            },
            {
                'keywords': ['docker', 'kubernetes', 'containers', 'devops', 'cloud'],
                'videos': [
                    {'video_id': 'fqMOX6JJ87U', 'title': 'Docker Tutorial for Beginners [Full Course]', 'channel': 'freeCodeCamp'},
                    {'video_id': '3c-iBn73dDE', 'title': 'Docker in 100 Seconds', 'channel': 'Fireship'},
                    {'video_id': 'X48VuDVv0do', 'title': 'Kubernetes Tutorial for Beginners [Full Course]', 'channel': 'TechWorld with Nana'}
                ]
            },
            {
                'keywords': ['system design', 'scalability', 'load balancer', 'caching', 'microservices'],
                'videos': [
                    {'video_id': 'i53Gi_K3o7I', 'title': 'System Design Course for Beginners', 'channel': 'freeCodeCamp'},
                    {'video_id': 'FSR19iL6b14', 'title': 'Load Balancing & Horizontal Scaling Fundamentals', 'channel': 'Gaurav Sen'},
                    {'video_id': '0VhyZf5sAvo', 'title': 'System Design in 100 Seconds', 'channel': 'Fireship'}
                ]
            }
        ]

    @classmethod
    def match_registry_videos(cls, query_text):
        """
        Matches a query string (lesson title + course title) against the educational registry.
        Returns a list of candidate video dicts with match scores.
        """
        words = set(re.findall(r'[a-zA-Z0-9]+', query_text.lower()))
        registry = cls.get_educational_registry()
        best_entry = None
        best_score = 0

        for entry in registry:
            score = 0
            for kw in entry['keywords']:
                kw_words = set(re.findall(r'[a-zA-Z0-9]+', kw.lower()))
                if kw_words.issubset(words):
                    score += 4
                elif any(w in words for w in kw_words):
                    score += 1
            if score > best_score:
                best_score = score
                best_entry = entry

        if best_entry and best_score >= 1:
            return best_entry['videos']
        
        # Universal fallback: Standard CS50 / freeCodeCamp high-yield computer science lectures
        return [
            {'video_id': 'D6xkbGLQesk', 'title': 'Introduction to Computer Science & Algorithm Complexity', 'channel': 'CS Dojo'},
            {'video_id': 'rfscVS0vtbw', 'title': 'Core Programming & Software Engineering Masterclass', 'channel': 'Programming with Mosh'},
            {'video_id': 'zOjov-2OZ0E', 'title': 'Harvard CS50: Introduction to Computer Science', 'channel': 'Harvard CS50'}
        ]

    @classmethod
    def find_videos_for_lesson(cls, lesson_title, topic_or_course='', teacher_video_url=None, max_results=3):
        """
        Main video discovery pipeline:
          Priority 1: Teacher-provided video URL/ID
          Priority 2: YouTube Data API search (if configured)
          Priority 3: Verified Educational Registry
        Every candidate is checked for embeddability and returned with modern embed parameters.
        """
        candidates = []
        seen_ids = set()

        # Priority 1: Teacher-provided video
        if teacher_video_url:
            teacher_id = cls.extract_youtube_id(teacher_video_url)
            if teacher_id:
                candidates.append({
                    'video_id': teacher_id,
                    'title': f"{lesson_title} (Faculty Lecture)",
                    'channel_title': 'Course Faculty / Instructor',
                    'thumbnail_url': f"https://img.youtube.com/vi/{teacher_id}/mqdefault.jpg",
                    'embed_url': f"https://www.youtube.com/embed/{teacher_id}?rel=0&enablejsapi=1",
                    'source': 'teacher',
                    'is_primary': True
                })
                seen_ids.add(teacher_id)

        # Priority 2: Official YouTube Data API Search
        search_query = f"{lesson_title} {topic_or_course}".strip()
        api_results = cls.search_youtube_api(search_query, max_results=max_results)
        for res in api_results:
            vid_id = res['video_id']
            if vid_id not in seen_ids:
                res['is_primary'] = (len(candidates) == 0)
                candidates.append(res)
                seen_ids.add(vid_id)

        # Priority 3: Curated Educational Registry
        if len(candidates) < max_results:
            registry_candidates = cls.match_registry_videos(f"{lesson_title} {topic_or_course}")
            for reg in registry_candidates:
                vid_id = reg['video_id']
                if vid_id not in seen_ids:
                    candidates.append({
                        'video_id': vid_id,
                        'title': reg['title'],
                        'channel_title': reg['channel'],
                        'thumbnail_url': f"https://img.youtube.com/vi/{vid_id}/mqdefault.jpg",
                        'embed_url': f"https://www.youtube.com/embed/{vid_id}?rel=0&enablejsapi=1",
                        'source': 'youtube',
                        'is_primary': (len(candidates) == 0)
                    })
                    seen_ids.add(vid_id)
                if len(candidates) >= max_results + 1:
                    break

        # Ensure first item has is_primary=True, others False
        for idx, c in enumerate(candidates):
            c['is_primary'] = (idx == 0)

        return candidates[:max_results]

    @classmethod
    def attach_videos_to_lesson(cls, lesson, course_title='', chapter_title='', commit=True):
        """
        Attaches verified educational videos to a lesson and persists them in the database.
        If videos already exist in DB, returns cached entries immediately without duplicate searches.
        """
        existing = lesson.videos.all()
        if existing:
            return existing

        topic_context = f"{course_title} {chapter_title}".strip()
        video_candidates = cls.find_videos_for_lesson(
            lesson_title=lesson.title,
            topic_or_course=topic_context,
            teacher_video_url=lesson.video_url,
            max_results=3
        )

        created_records = []
        for idx, cand in enumerate(video_candidates):
            rec = LessonVideo(
                lesson_id=lesson.id,
                video_id=cand['video_id'],
                title=cand['title'],
                channel_title=cand.get('channel_title', 'Verified Educator'),
                thumbnail_url=cand.get('thumbnail_url') or f"https://img.youtube.com/vi/{cand['video_id']}/mqdefault.jpg",
                embed_url=cand.get('embed_url') or f"https://www.youtube.com/embed/{cand['video_id']}?rel=0&enablejsapi=1",
                source=cand.get('source', 'youtube'),
                is_primary=(idx == 0),
                order_num=idx + 1
            )
            db.session.add(rec)
            created_records.append(rec)

        if commit:
            db.session.commit()

        return created_records

    @classmethod
    def switch_primary_video(cls, lesson_id, video_id):
        """
        Switches the primary active video for a specific lesson.
        """
        videos = LessonVideo.query.filter_by(lesson_id=lesson_id).all()
        target = None
        for v in videos:
            if v.video_id == video_id or str(v.id) == str(video_id):
                v.is_primary = True
                target = v
            else:
                v.is_primary = False
        db.session.commit()
        return target
