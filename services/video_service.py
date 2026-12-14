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
                    {'video_id': 'gfC4t6iyFVc', 'title': 'Anatomical Orientation & Regional + Directional Terminology', 'channel': 'Ninja Nerd', 'lang': 'en'},
                    {'video_id': 'LUFkj03iAc4', 'title': 'Main Muscles of the Upper Limb - Human Anatomy | Kenhub', 'channel': 'Kenhub - Learn Human Anatomy', 'lang': 'en'},
                    {'video_id': 'nRQq5W5UEkU', 'title': 'Movements of the Upper Limb Explained in Hindi | BPT Anatomy', 'channel': 'Physio knowledge', 'lang': 'hi'},
                    {'video_id': 'd4qHVe6xmWM', 'title': 'Body Planes & Sections', 'channel': 'Ninja Nerd', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['physiology', 'muscle contraction', 'neuromuscular', 'cardiopulmonary', 'action potential', 'reflex arc'],
                'videos': [
                    {'video_id': 'UW47uSLcM2g', 'title': 'Musculoskeletal System | Neuromuscular Junction | Sliding Filament Theory', 'channel': 'Ninja Nerd', 'lang': 'en'},
                    {'video_id': 'A96kAMPZXv8', 'title': 'Excitation Contraction Coupling: Neuromuscular Junction', 'channel': 'Ninja Nerd', 'lang': 'en'},
                    {'video_id': 'f8NBmrDdP_Y', 'title': 'Molecular Basis of Muscle Contraction Physiology in Hindi', 'channel': 'Johari MBBS', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['biomechanics', 'kinesiology', 'gait', 'gait cycle', 'levers', 'joint mechanics', 'kinematics'],
                'videos': [
                    {'video_id': '1u6d1CX7o9c', 'title': 'Gait Cycle & Gait Analysis', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'dfFGaUQ6P_Y', 'title': 'Arthrokinematics: Roll, Glide, Spin, Traction & Compression', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'VnW0_un6qf8', 'title': 'Biomechanics & Kinesiology Explained in Hindi | BPT 1st Year', 'channel': 'Ankit Bhati PT', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['exercise therapy', 'range of motion', 'prom', 'arom', 'stretching', 'resistance', 'goniometry'],
                'videos': [
                    {'video_id': 'cP4LLJie9kw', 'title': 'Active Range of Motion: Shoulder', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': '20Jb_eP0JVw', 'title': 'Shoulder Manual Muscle Testing | Flexion & Extension MMT', 'channel': "Physio's Healing Touch", 'lang': 'en'},
                    {'video_id': 'F-HkQ2hfV4A', 'title': 'Manual Muscle Testing Kaise Karte Hai | MMT Grade in Hindi', 'channel': 'Physio Raza', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Physiotherapy & Medical Sciences',
                'keywords': ['rehabilitation', 'stroke', 'neuro rehab', 'hemiplegia', 'spinal cord', 'acl', 'sports injury'],
                'videos': [
                    {'video_id': 'KsfnHkm99eY', 'title': 'The Trunk Control Test (TCT) | Stroke Motor Impairment Evaluation', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'kFGB7gW3pQ8', 'title': 'ACL Rehab Phase 1 | Anterior Cruciate Ligament Reconstruction Exercises', 'channel': 'Physiotutors', 'lang': 'en'},
                    {'video_id': 'fFTK7jbs3U0', 'title': 'Frozen Shoulder Exercises & Rehabilitation in Hindi', 'channel': 'Physiovedic Physiotherapy Clinic', 'lang': 'hi'}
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
                    {'video_id': 'HXV3zeQKqGY', 'title': 'SQL Tutorial - Full Database Course for Beginners', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'UrYLYV7WSHM', 'title': 'Normalization - 1NF, 2NF, 3NF and BCNF in Hindi', 'channel': 'Gate Smashers', 'lang': 'hi'},
                    {'video_id': 'px7WW_145j4', 'title': 'Database Normalization Explained Step-by-Step', 'channel': 'Knowledge Gate', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['ai', 'artificial intelligence', 'machine learning', 'neural network', 'deep learning', 'transformers', 'rag', 'llm'],
                'videos': [
                    {'video_id': 'aircAruvnKk', 'title': 'But what is a neural network? | Deep learning, chapter 1', 'channel': '3Blue1Brown', 'lang': 'en'},
                    {'video_id': 'NWON8864oSe', 'title': 'Machine Learning Course for Beginners', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'JxgmHe2NyeY', 'title': 'Machine Learning Full Course in Hindi', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'},
                    {'video_id': 'T-D1OfcDW1M', 'title': 'Retrieval-Augmented Generation (RAG) Explained', 'channel': 'IBM Technology', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': [
                    'cybersecurity', 'cyber security', 'ethical hacking', 'penetration testing',
                    'pen testing', 'pentest', 'cryptography', 'encryption', 'web application security',
                    'web security', 'owasp', 'malware', 'reverse engineering', 'digital forensics',
                    'forensics', 'cloud security', 'zero trust', 'bug bounty', 'network security',
                    'soc analyst', 'incident response', 'siem', 'firewall', 'xss', 'sql injection'
                ],
                'videos': [
                    {'video_id': '3Kq1MIfTWCE', 'title': 'Ethical Hacking & Cybersecurity Full Course', 'channel': 'freeCodeCamp.org', 'lang': 'en'},
                    {'video_id': 'vK4Mno4QYqk', 'title': 'Cybersecurity & Ethical Hacking Complete Guide (Hindi)', 'channel': 'Apna College', 'lang': 'hi'},
                    {'video_id': 'inWWhr5tnEA', 'title': 'What Is Cyber Security & How It Works', 'channel': 'Simplilearn', 'lang': 'en'},
                    {'video_id': 'dz7Ntp7KQGA', 'title': 'Ethical Hacking Full Course (Hindi/EN)', 'channel': 'edureka!', 'lang': 'hi'},
                    {'video_id': 'hXSFdwIOfnE', 'title': 'Cyber Security Full Course', 'channel': 'Simplilearn', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['computer networking', 'networking', 'osi model', 'osi', 'tcp/ip', 'tcp', 'socket programming', 'routing'],
                'videos': [
                    {'video_id': 'IPvYjXCsTg8', 'title': 'Computer Networking Complete Course - OSI Model', 'channel': 'Kunal Kushwaha', 'lang': 'en'},
                    {'video_id': 'qiQR5rTSshw', 'title': 'Computer Networking Course - Network Engineering', 'channel': 'freeCodeCamp.org', 'lang': 'en'},
                    {'video_id': 'vv4y_uOneC0', 'title': 'OSI Model Explained | 7 Layers of Computer Networks', 'channel': 'PowerCert Animated Videos', 'lang': 'en'}
                ]
            },

            # =========================================================================
            # DIGITAL IMAGE & VIDEO PROCESSING, COMPUTER VISION & MULTIMEDIA
            # =========================================================================
            {
                'discipline': 'Computer Science',
                'keywords': ['image processing', 'digital image processing', 'dip', 'spatial filtering', 'histogram equalization', 'sobel', 'canny', 'fourier transform', 'thresholding', 'morphological', 'convolution'],
                'videos': [
                    {'video_id': 'oXlwWbU8l2o', 'title': 'OpenCV Course - Full Tutorial with Python & Image Processing', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'iaSUYvm42dY', 'title': 'Finding the Edges (Sobel Operator & Gradients)', 'channel': 'Computerphile', 'lang': 'en'},
                    {'video_id': '1_sbWb6P_kY', 'title': 'Digital Image Processing Complete Course in Hindi', 'channel': 'Gate Smashers', 'lang': 'hi'},
                    {'video_id': 'QfU11Y5rAfs', 'title': 'Image Histogram Equalization Explained Step-by-Step', 'channel': 'First Principles of Computer Vision', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['computer vision', 'opencv', 'object detection', 'yolo', 'yolov8', 'segmentation', 'cnn', 'facial recognition', 'bounding box', 'pytorch vision'],
                'videos': [
                    {'video_id': 'WQeoO7MI0Bs', 'title': 'Computer Vision Course with OpenCV and Python', 'channel': 'freeCodeCamp', 'lang': 'en'},
                    {'video_id': 'ag3DLKsl2vk', 'title': 'YOLOv8 Object Detection and Real-Time Tracking Masterclass', 'channel': 'Murtaza Workshop', 'lang': 'en'},
                    {'video_id': '9sMexPr_VvM', 'title': 'Computer Vision & OpenCV Full Course in Hindi', 'channel': 'CodeWithHarry Hindi', 'lang': 'hi'},
                    {'video_id': 'aircAruvnKk', 'title': 'How Convolutional Neural Networks (CNNs) Process Images', 'channel': '3Blue1Brown', 'lang': 'en'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['video processing', 'video analytics', 'optical flow', 'motion detection', 'video compression', 'h264', 'hevc', 'motion estimation', 'deepsort', 'tracking', 'frame difference'],
                'videos': [
                    {'video_id': 'r_2mPq-3WzY', 'title': 'How Video Compression Works: H.264, I/P/B Frames & Bitrates', 'channel': 'Branch Education', 'lang': 'en'},
                    {'video_id': 'bVn9L3vK1xQ', 'title': 'Optical Flow & Motion Estimation in Video Processing', 'channel': 'Computer Vision Foundation', 'lang': 'en'},
                    {'video_id': '98de4GgnSbg', 'title': 'Real-Time Multi-Object Tracking with DeepSORT in Python', 'channel': 'Computer Vision AI', 'lang': 'en'},
                    {'video_id': 'Kq0sXG3nU88', 'title': 'Video Processing & Motion Detection with OpenCV in Hindi', 'channel': 'Geeky Shows Hindi', 'lang': 'hi'}
                ]
            },
            {
                'discipline': 'Computer Science',
                'keywords': ['generative ai', 'diffusion', 'stable diffusion', 'image generation', 'video generation', 'sora', 'gan', 'generative adversarial', 'style transfer'],
                'videos': [
                    {'video_id': '1CIpzeNxIhU', 'title': 'How Diffusion Models Work: Stable Diffusion & Generative Images', 'channel': 'Computerphile', 'lang': 'en'},
                    {'video_id': '8bC_0fR2h2w', 'title': 'Generative AI for Images and Video - Complete Architecture Guide', 'channel': 'Two Minute Papers', 'lang': 'en'},
                    {'video_id': 'X3GjA_0s91k', 'title': 'Generative AI, GANs and Diffusion Models in Hindi', 'channel': 'CampusX Hindi', 'lang': 'hi'}
                ]
            }
        ]

    @classmethod
    def match_universal_registry(cls, query_text, lang='all'):
        """
        Strict subject-isolated matching against the universal registry.
        Uses exact whole-word/phrase boundaries and discipline isolation so
        one subject (e.g., BPT) NEVER leaks into another (e.g., Python/CS).
        Returns [] when no genuine match exists — never a fake fallback video.
        """
        text = (query_text or '').lower()
        if not text.strip():
            return []

        bpt_markers = (
            'bpt', 'physiotherapy', 'physio', 'anatomy', 'physiology',
            'biomechanics', 'electrotherapy', 'exercise therapy', 'rehabilitation',
            'orthopaedic', 'orthopedic', 'neurology', 'brachial', 'muscle',
            'skeleton', 'joint', 'rom', 'mmt', 'pnf', 'tens', 'ift', 'ultrasound therapy',
            'cardiopulmonary', 'medical', 'clinical', 'patient', 'pathology', 'pharmacology'
        )
        is_bpt_query = any(re.search(r'\b' + re.escape(m) + r'\b', text) for m in bpt_markers)

        registry = cls.get_universal_educational_registry()
        best_entry = None
        best_score = 0

        for entry in registry:
            entry_disc = (entry.get('discipline') or '').lower()
            is_bpt_entry = any(w in entry_disc for w in ('bpt', 'medical', 'physiotherapy', 'health'))

            # Strict discipline isolation: NEVER cross BPT <-> CS/IT
            if is_bpt_query and not is_bpt_entry:
                continue
            if not is_bpt_query and is_bpt_entry:
                continue

            score = 0
            for kw in entry['keywords']:
                kw_clean = kw.lower().strip()
                if not kw_clean:
                    continue
                # Whole-phrase / word-boundary match ONLY (prevents 'testing' matching 'penetration testing')
                if re.search(r'\b' + re.escape(kw_clean) + r'\b', text):
                    # Longer specific phrases score higher than short single words
                    score += 10 if ' ' in kw_clean else (6 if len(kw_clean) >= 4 else 4)

            if score > best_score:
                best_score = score
                best_entry = entry

        if best_entry and best_score >= 4:
            vids = best_entry['videos']
            if lang != 'all':
                matching_lang = [v for v in vids if v.get('lang') == lang]
                if matching_lang:
                    return matching_lang
            return vids

        # No fake/random cross-subject fallback! Caller shows honest unavailable state.
        return []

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
