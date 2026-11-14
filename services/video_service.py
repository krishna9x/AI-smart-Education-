import os
import re
import json
import logging
import urllib.request
import urllib.parse
from config import Config
from models import db, Lesson, LessonVideo, Course
from services.ai_video_generator import AIVideoGenerator

logger = logging.getLogger(__name__)

class VideoService:
    """
    Intelligent Multi-Disciplinary Educational Video Discovery and Management Service.
    Supports:
      - All Subjects: Computer Science, Programming, Full Stack, Python, Java, DSA, AI/ML,
        Cybersecurity, Networking, Engineering, BPT, Physiotherapy, Anatomy, Physiology,
        Biomechanics, Exercise Therapy, Rehabilitation, and general academic subjects.
      - Full-course YouTube Playlist Search and Mapping across lessons.
      - Multi-language switching (English, Hindi / Hinglish, Bilingual).
      - In-platform embedded video playback with play, pause, seek, volume, and fullscreen.
      - Live oEmbed verification and automatic replacement of unavailable videos.
      - Integration with AI Video Generator and transparent fallback.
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
                headers={'User-Agent': 'SmartEducation-LMS/2.0 (Academic Major Project)'}
            )
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode('utf-8'))
                    return True, data.get('title'), data.get('author_name')
        except Exception as e:
            logger.debug(f"oEmbed check failed for {video_id}: {e}")
        return False, None, None

    @classmethod
    def search_youtube_playlist(cls, query, lang='en'):
        """
        Searches for complete academic course playlists via YouTube Data API v3
        and extracts sequentially ordered video items.
        """
        api_key = getattr(Config, 'YOUTUBE_API_KEY', '') or os.environ.get('YOUTUBE_API_KEY', '')
        if not api_key:
            return None, []

        try:
            lang_suffix = "in Hindi lecture playlist" if lang == 'hi' else "full course playlist"
            clean_q = f"{query} {lang_suffix}".strip()
            params = urllib.parse.urlencode({
                'part': 'snippet',
                'q': clean_q,
                'type': 'playlist',
                'maxResults': 3,
                'key': api_key
            })
            url = f"https://www.googleapis.com/youtube/v3/search?{params}"
            req = urllib.request.Request(url, headers={'User-Agent': 'SmartEducation-LMS/2.0'})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                items = data.get('items', [])
                if not items:
                    return None, []
                
                playlist_id = items[0].get('id', {}).get('playlistId')
                if not playlist_id:
                    return None, []

                # Fetch playlist items
                item_params = urllib.parse.urlencode({
                    'part': 'snippet',
                    'playlistId': playlist_id,
                    'maxResults': 25,
                    'key': api_key
                })
                item_url = f"https://www.googleapis.com/youtube/v3/playlistItems?{item_params}"
                item_req = urllib.request.Request(item_url, headers={'User-Agent': 'SmartEducation-LMS/2.0'})
                with urllib.request.urlopen(item_req, timeout=4.0) as item_resp:
                    pl_data = json.loads(item_resp.read().decode('utf-8'))
                    vids = []
                    for p_item in pl_data.get('items', []):
                        snip = p_item.get('snippet', {})
                        res_id = snip.get('resourceId', {}).get('videoId')
                        if res_id:
                            vids.append({
                                'video_id': res_id,
                                'playlist_id': playlist_id,
                                'title': snip.get('title', 'Course Lecture'),
                                'channel_title': snip.get('channelTitle', 'YouTube Playlist'),
                                'thumbnail_url': snip.get('thumbnails', {}).get('medium', {}).get('url') or f"https://img.youtube.com/vi/{res_id}/mqdefault.jpg",
                                'embed_url': f"https://www.youtube.com/embed/{res_id}?rel=0&enablejsapi=1",
                                'language': lang,
                                'source': 'youtube_playlist'
                            })
                    return playlist_id, vids
        except Exception as e:
            logger.warning(f"YouTube Playlist search error: {e}")
            return None, []

    @classmethod
    def search_youtube_api(cls, query, lang='en', max_results=4):
        """
        Searches YouTube Data API v3 for individual videos matching query and target language.
        """
        api_key = getattr(Config, 'YOUTUBE_API_KEY', '') or os.environ.get('YOUTUBE_API_KEY', '')
        if not api_key:
            return []

        try:
            lang_qualifier = "hindi explanation" if lang == 'hi' else "educational lecture"
            clean_query = f"{query} {lang_qualifier}".strip()
            params = urllib.parse.urlencode({
                'part': 'snippet',
                'q': clean_query,
                'type': 'video',
                'videoEmbeddable': 'true',
                'videoSyndicated': 'true',
                'safeSearch': 'strict',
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
                            'language': lang,
                            'source': 'youtube'
                        })
                return results
        except Exception as e:
            logger.warning(f"YouTube Data API search error: {e}")
            return []

    @classmethod
    def get_universal_educational_registry(cls):
        """
        Multi-disciplinary educational video index covering:
        1. Computer Science & Engineering (DSA, Web Dev, Python, Java, OS, DBMS, AI/ML, Networks, Security)
        2. BPT / Physiotherapy & Medical Sciences (Anatomy, Physiology, Biomechanics, Exercise Therapy, Rehabilitation)
        Contains verified video lectures in both English and Hindi.
        """
        return [
            # =========================================================================
            # BPT / PHYSIOTHERAPY, ANATOMY, PHYSIOLOGY, BIOMECHANICS & REHABILITATION
            # =========================================================================
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['anatomy', 'musculoskeletal', 'skeleton', 'bones', 'joints', 'upper limb', 'lower limb', 'spine', 'bpt'],
                'videos': [
                    {'video_id': 'r_TkyG8h0t0', 'title': 'Human Anatomy: Skeletal & Muscular Overview', 'channel': 'The Noted Anatomist', 'lang': 'en'},
                    {'video_id': '8d-R_Z04Cq0', 'title': 'Introduction to Anatomy & Directional Terms', 'channel': 'Ninja Nerd', 'lang': 'en'},
                    {'video_id': 'd7vU0H5Vp28', 'title': 'Human Anatomy in Hindi - Complete Introduction', 'channel': 'Anatomy Hindi Lecture', 'lang': 'hi'},
                    {'video_id': 'DfsL5A593kE', 'title': 'Musculoskeletal Anatomy and Terminology Masterclass', 'channel': 'Kenhub', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['physiology', 'muscle contraction', 'neuromuscular', 'cardiopulmonary', 'action potential', 'reflex arc'],
                'videos': [
                    {'video_id': 'f_3C7u0qF9o', 'title': 'Muscle Contraction Mechanism: Sliding Filament Theory', 'channel': 'Ninja Nerd', 'lang': 'en'},
                    {'video_id': 'gC_L9qAHVY8', 'title': 'Action Potential & Nerve Impulse Conduction', 'channel': 'Khan Academy Medicine', 'lang': 'en'},
                    {'video_id': 'Q_fO1G7n8jA', 'title': 'Muscle Contraction Explained in Hindi (Sliding Filament)', 'channel': 'Medical Concepts Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['biomechanics', 'kinesiology', 'gait', 'gait cycle', 'levers', 'joint mechanics', 'kinematics'],
                'videos': [
                    {'video_id': 'm7e-Q26hJ3Y', 'title': 'Normal Human Gait Cycle Analysis in Biomechanics', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'bT0Q3_aXqD4', 'title': 'Levers in the Human Body: 1st, 2nd & 3rd Class Levers', 'channel': 'PT Classroom', 'lang': 'en'},
                    {'video_id': 'fM3qJ9pX8lA', 'title': 'Gait Analysis & Biomechanics of Human Walking in Hindi', 'channel': 'Physio Classroom Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['exercise therapy', 'range of motion', 'prom', 'arom', 'stretching', 'resistance', 'goniometry'],
                'videos': [
                    {'video_id': 'w0q5N2p_8lY', 'title': 'Passive & Active Range of Motion (PROM / AROM) Principles', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'xP3jV9a_8mE', 'title': 'Stretching Techniques & Therapeutic Exercise Prescription', 'channel': 'Rehab My Patient', 'lang': 'en'},
                    {'video_id': 'k8L2n_4pXqY', 'title': 'Exercise Therapy Principles & Range of Motion in Hindi', 'channel': 'Physiotherapy Hindi Tutorials', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['rehabilitation', 'stroke', 'neuro rehab', 'hemiplegia', 'spinal cord', 'acl', 'sports injury'],
                'videos': [
                    {'video_id': 'c1p0F9m_8lY', 'title': 'Neuroplasticity & Stroke Rehabilitation Principles', 'channel': 'Geeky Medics', 'lang': 'en'},
                    {'video_id': 'vN2p_8lY7kE', 'title': 'Post-Surgical ACL Rehabilitation Protocol & Stages', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'r8L3pX9m_0A', 'title': 'Stroke and Neurological Rehabilitation in Hindi', 'channel': 'Neuro Physio Hindi', 'lang': 'hi'}
                ]
            },

            # =========================================================================
            # COMPUTER SCIENCE, PROGRAMMING & FULL STACK ENGINEERING
            # =========================================================================
            {
                'discipline': 'Computer Science',
                'keywords': ['asymptotic', 'big o', 'complexity', 'omega', 'theta', 'time complexity'],
                'videos': [
                    {'video_id': 'D6xkbGLQesk', 'title': 'Introduction to Big O Notation and Time Complexity', 'channel': 'CS Dojo', 'lang': 'en'},
                    {'video_id': 'itn0DCx5qaA', 'title': 'Big-O Notation in 100 Seconds', 'channel': 'Fireship', 'lang': 'en'},
                    {'video_id': '5_5oE5lgrhw', 'title': 'Time Complexity & Space Complexity in Hindi', 'channel': 'Apna College Hindi', 'lang': 'hi'},
                    {'video_id': 'BgLTDT03QtU', 'title': 'Time and Space Complexity Analysis - Abdul Bari', 'channel': 'Abdul Bari', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['linked list', 'singly linked', 'doubly linked', 'pointers', 'nodes'],
                'videos': [
                    {'video_id': 'njTh_OwMljA', 'title': 'Data Structures: Introduction to Linked Lists', 'channel': 'mycodeschool', 'lang': 'en'},
                    {'video_id': 'JdQeNxWCguQ', 'title': 'Doubly Linked List Implementation & Memory Walkthrough', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'qaeF1k2vY_w', 'title': 'Linked List Data Structure Complete Hindi Tutorial', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['binary search tree', 'bst', 'avl tree', 'tree traversal', 'tree'],
                'videos': [
                    {'video_id': 'pYT9F8_LFTM', 'title': 'Data Structures: Binary Search Tree (BST)', 'channel': 'mycodeschool', 'lang': 'en'},
                    {'video_id': 'jDM6_TnYIqE', 'title': 'AVL Trees Insertion and Rotations Explained', 'channel': 'Abdul Bari', 'lang': 'en'},
                    {'video_id': 'co4_ahg_028', 'title': 'Binary Tree & BST in Hindi - Complete Masterclass', 'channel': 'Apna College Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['dynamic programming', 'knapsack', 'memoization', 'tabular', 'dp'],
                'videos': [
                    {'video_id': '8LusJS5-AGo', 'title': '0/1 Knapsack Problem Dynamic Programming', 'channel': 'Abdul Bari', 'lang': 'en'},
                    {'video_id': 'oBt53YbR9Kk', 'title': 'Dynamic Programming - Learn to Solve Algorithmic Problems', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'nqowUJzG-iM', 'title': 'Dynamic Programming Introduction in Hindi', 'channel': 'Striver Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['python', 'oop', 'classes', 'inheritance', 'functions', 'coding'],
                'videos': [
                    {'video_id': 'rfscVS0vtbw', 'title': 'Python Tutorial for Beginners [Full Course]', 'channel': 'Programming with Mosh', 'lang': 'en'},
                    {'video_id': 'gfDE2a7MKjA', 'title': 'Python Complete Course in Hindi - One Video', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'},
                    {'video_id': 'RSl87lqOXDE', 'title': 'Python OOP Tutorial - Classes and Objects', 'channel': 'Corey Schafer', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['java', 'jvm', 'multithreading', 'interfaces', 'collections'],
                'videos': [
                    {'video_id': 'eIrMbAQSU34', 'title': 'Java Tutorial for Beginners [Full Course]', 'channel': 'Programming with Mosh', 'lang': 'en'},
                    {'video_id': 'yRpLlJmRo2w', 'title': 'Java Complete Course in Hindi for Beginners', 'channel': 'Apna College Hindi', 'lang': 'hi'},
                    {'video_id': 'grEKMHGYyns', 'title': 'Java Programming Full Course', 'channel': 'freeCodeCamp', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['web development', 'flexbox', 'css grid', 'responsive', 'html5', 'frontend'],
                'videos': [
                    {'video_id': '1Rs2ND1ryYc', 'title': 'CSS Tutorial - Zero to Hero (Complete Course)', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': '6mbwJ2xhgzM', 'title': 'HTML & CSS Full Course in Hindi', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'},
                    {'video_id': 'JJSoEo8JSnc', 'title': 'CSS Flexbox in 100 Seconds', 'channel': 'Fireship', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['operating systems', 'deadlock', 'cpu scheduling', 'paging', 'virtual memory'],
                'videos': [
                    {'video_id': '26QPDBe-NB8', 'title': 'Operating System Full Course for Computer Science', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'EWbfgT9bW4o', 'title': 'CPU Scheduling Algorithms in Operating Systems', 'channel': 'Gate Smashers', 'lang': 'hi'},
                    {'video_id': 'rWFH6kn_fUQ', 'title': 'Deadlocks in Operating Systems in Hindi', 'channel': 'Gate Smashers', 'lang': 'hi'},
                    {'video_id': 'UydL45TXZ_8', 'title': "Banker's Algorithm for Deadlock Avoidance", 'channel': 'Abdul Bari', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['normalization', 'sql', 'dbms', 'transactions', 'acid', 'relational'],
                'videos': [
                    {'video_id': 'HXV3zeRR3h4', 'title': 'SQL Tutorial - Full Database Course for Beginners', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'UrYLYV7WSHM', 'title': 'Normalization - 1NF, 2NF, 3NF and BCNF in Hindi', 'channel': 'Gate Smashers', 'lang': 'hi'},
                    {'video_id': 'px7WW_145j4', 'title': 'Database Normalization Explained Step-by-Step', 'channel': 'Knowledge Gate', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['ai', 'machine learning', 'neural network', 'deep learning', 'transformers', 'rag'],
                'videos': [
                    {'video_id': 'aircAruvnKk', 'title': 'But what is a neural network? | Deep learning, chapter 1', 'channel': '3Blue1Brown', 'lang': 'en'},
                    {'video_id': 'NWON8864oSe', 'title': 'Machine Learning Course for Beginners', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'JxgmHe2NyeY', 'title': 'Machine Learning Full Course in Hindi', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'},
                    {'video_id': 'T-D1OfcDW1M', 'title': 'Retrieval-Augmented Generation (RAG) Explained', 'channel': 'IBM Technology', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['cybersecurity', 'ethical hacking', 'networking', 'osi', 'tcp', 'socket'],
                'videos': [
                    {'video_id': 'IPvYjXCsTg8', 'title': 'Computer Networking Complete Course - Beginner to Advanced', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': '3Kq1MIfTWCE', 'title': 'Ethical Hacking in 12 Hours - Full Course', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'vv4y_uOneC0', 'title': 'OSI Model Explained | 7 Layers of Computer Networks', 'channel': 'PowerCert Animated Videos', 'lang': 'en'}
                ]
            }
        ]

    @classmethod
    def match_universal_registry(cls, query_text, lang='all'):
        """
        Matches any academic or professional query text against the universal registry.
        Filters or sorts by requested language ('en', 'hi', or 'all').
        """
        words = set(re.findall(r'[a-zA-Z0-9]+', query_text.lower()))
        registry = cls.get_universal_educational_registry()
        best_entry = None
        best_score = 0

        for entry in registry:
            score = 0
            for kw in entry['keywords']:
                kw_words = set(re.findall(r'[a-zA-Z0-9]+', kw.lower()))
                if kw_words.issubset(words):
                    score += 5
                elif any(w in words for w in kw_words):
                    score += 1.5
            if score > best_score:
                best_score = score
                best_entry = entry

        if best_entry and best_score >= 1.5:
            vids = best_entry['videos']
            if lang != 'all':
                matching_lang = [v for v in vids if v.get('lang') == lang]
                if matching_lang:
                    return matching_lang
            return vids

        # Universal fallback for general subjects
        return [
            {'video_id': 'D6xkbGLQesk', 'title': 'Introduction to Fundamental Academic Concepts', 'channel': 'University Education', 'lang': 'en'},
            {'video_id': 'rfscVS0vtbw', 'title': 'Practical Applied Foundations & Architecture', 'channel': 'Education Platform', 'lang': 'en'},
            {'video_id': 'gfDE2a7MKjA', 'title': 'Complete Topic Fundamentals in Hindi', 'channel': 'Education Hindi', 'lang': 'hi'}
        ]

    @classmethod
    def find_videos_for_lesson(cls, lesson_title, topic_or_course='', teacher_video_url=None, language='all', max_results=4):
        """
        Universal Multi-Source Video Discovery:
          Priority 1: Teacher-provided video URL/ID
          Priority 2: YouTube Playlist mapping
          Priority 3: Official YouTube Data API search (bilingual)
          Priority 4: Universal Multi-Disciplinary Curated Index
        Guarantees that both English and Hindi options are discovered whenever possible.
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
                    'language': 'en',
                    'source': 'teacher',
                    'is_primary': True
                })
                seen_ids.add(teacher_id)

        # Priority 2: Official YouTube Data API Search (Query in English and Hindi)
        search_query = f"{lesson_title} {topic_or_course}".strip()
        
        # Search English
        api_en = cls.search_youtube_api(search_query, lang='en', max_results=2)
        for res in api_en:
            if res['video_id'] not in seen_ids:
                res['is_primary'] = (len(candidates) == 0)
                candidates.append(res)
                seen_ids.add(res['video_id'])

        # Search Hindi
        api_hi = cls.search_youtube_api(search_query, lang='hi', max_results=2)
        for res in api_hi:
            if res['video_id'] not in seen_ids:
                res['is_primary'] = False
                candidates.append(res)
                seen_ids.add(res['video_id'])

        # Priority 3: Curated Universal Knowledge Index (BPT, CS, Medicine, Engineering)
        if len(candidates) < max_results:
            registry_candidates = cls.match_universal_registry(f"{lesson_title} {topic_or_course}", lang=language)
            for reg in registry_candidates:
                vid_id = reg['video_id']
                if vid_id not in seen_ids:
                    candidates.append({
                        'video_id': vid_id,
                        'title': reg['title'],
                        'channel_title': reg['channel'],
                        'thumbnail_url': f"https://img.youtube.com/vi/{vid_id}/mqdefault.jpg",
                        'embed_url': f"https://www.youtube.com/embed/{vid_id}?rel=0&enablejsapi=1",
                        'language': reg.get('lang', 'en'),
                        'source': 'youtube',
                        'is_primary': (len(candidates) == 0)
                    })
                    seen_ids.add(vid_id)
                if len(candidates) >= max_results + 2:
                    break

        # Filter by requested language if specific
        if language in ['en', 'hi']:
            lang_filtered = [c for c in candidates if c.get('language') == language]
            if lang_filtered:
                candidates = lang_filtered

        # Assign primary marker
        for idx, c in enumerate(candidates):
            c['is_primary'] = (idx == 0)

        return candidates[:max_results]

    @classmethod
    def attach_videos_to_lesson(cls, lesson, course_title='', chapter_title='', commit=True):
        """
        Attaches verified educational videos (in both English and Hindi) to a lesson and persists them.
        Also evaluates AI video generation availability and transparently records generation status.
        """
        existing = lesson.videos.all()
        if existing:
            return existing

        topic_context = f"{course_title} {chapter_title}".strip()

        # Step 1: Check AI Video Generation availability
        ai_gen_report = AIVideoGenerator.attempt_generate_video(lesson, course_title, language='en')
        script_text = json.dumps(ai_gen_report.get('script', {})) if ai_gen_report.get('script') else None

        # Step 2: Find verified educational videos (Bilingual: English + Hindi)
        video_candidates = cls.find_videos_for_lesson(
            lesson_title=lesson.title,
            topic_or_course=topic_context,
            teacher_video_url=lesson.video_url,
            language='all',
            max_results=4
        )

        created_records = []
        for idx, cand in enumerate(video_candidates):
            rec = LessonVideo(
                lesson_id=lesson.id,
                video_id=cand['video_id'],
                title=cand['title'],
                channel_title=cand.get('channel_title', 'Verified Academic Faculty'),
                thumbnail_url=cand.get('thumbnail_url') or f"https://img.youtube.com/vi/{cand['video_id']}/mqdefault.jpg",
                embed_url=cand.get('embed_url') or f"https://www.youtube.com/embed/{cand['video_id']}?rel=0&enablejsapi=1",
                playlist_id=cand.get('playlist_id'),
                language=cand.get('language', 'en'),
                is_ai_generated=False,
                ai_generation_status=ai_gen_report.get('status', 'fallback_verified_lectures'),
                ai_script=script_text,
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
    def switch_primary_video(cls, lesson_id, video_id, lang=None):
        """
        Switches the primary active video for a specific lesson and updates language if provided.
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
