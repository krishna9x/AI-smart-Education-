import json
import logging
import os
import re
import urllib.parse
import urllib.request
from config import Config
from models import db, BptVideoLecture

logger = logging.getLogger(__name__)


class BptVideoService:
    """
    Verified BPT Educational Video & Playlist Service.
    - Uses YouTube Data API v3 (with contentDetails duration + embeddable verification)
      whenever YOUTUBE_API_KEY is configured.
    - Uses our oEmbed-verified curated BPT catalog (English + Hindi) as fallback.
    - Verifies video embeddability via YouTube oEmbed and gracefully flags unavailable videos.
    """

    _catalog_cache = None

    @classmethod
    def load_catalog(cls):
        if cls._catalog_cache is not None:
            return cls._catalog_cache
        path = os.path.join(os.path.dirname(__file__), 'bpt_video_catalog.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                cls._catalog_cache = json.load(f)
        except Exception as e:
            logger.error(f"Could not load bpt_video_catalog.json: {e}")
            cls._catalog_cache = {}
        return cls._catalog_cache

    @staticmethod
    def _parse_iso8601_duration(dur_str):
        """Converts YouTube ISO 8601 duration (e.g., PT14M32S) to readable MM:SS or H:MM:SS."""
        if not dur_str:
            return ''
        m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', dur_str)
        if not m:
            return ''
        h = int(m.group(1) or 0)
        mins = int(m.group(2) or 0)
        secs = int(m.group(3) or 0)
        if h > 0:
            return f"{h}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"

    @staticmethod
    def verify_video_embeddable(video_id):
        """
        Checks via YouTube official oEmbed API whether a video ID is public and embeddable.
        Returns dict {'valid': bool, 'title': str|None, 'channel': str|None, 'thumbnail_url': str|None}
        """
        if not video_id or not re.match(r'^[a-zA-Z0-9_-]{11}$', str(video_id).strip()):
            return {'valid': False, 'title': None, 'channel': None, 'thumbnail_url': None}
        vid = str(video_id).strip()
        try:
            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
            req = urllib.request.Request(
                oembed_url,
                headers={'User-Agent': 'SmartEducation-BPT-LMS/2.0'}
            )
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode('utf-8'))
                    return {
                        'valid': True,
                        'title': data.get('title'),
                        'channel': data.get('author_name'),
                        'thumbnail_url': data.get('thumbnail_url') or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                    }
        except urllib.error.HTTPError as he:
            # 401/403/404 explicitly mean private, embed-disabled, or deleted
            logger.info(f"YouTube oEmbed unavailable ({he.code}) for {vid}")
            return {'valid': False, 'title': None, 'channel': None, 'thumbnail_url': None, 'http_status': he.code}
        except Exception as e:
            # Network offline / timeout -> do not falsely mark valid videos broken if offline
            logger.debug(f"oEmbed network check error for {vid}: {e}")
            return {'valid': None, 'title': None, 'channel': None, 'thumbnail_url': None, 'offline': True}
        return {'valid': False, 'title': None, 'channel': None, 'thumbnail_url': None}

    @classmethod
    def verify_and_update_db_video(cls, video_id):
        """
        Runs runtime oEmbed verification; if YouTube explicitly returns 401/403/404,
        marks matching BptVideoLecture rows unavailable so UI gracefully hides/replaces them.
        """
        status = cls.verify_video_embeddable(video_id)
        if status.get('valid') is False:
            rows = BptVideoLecture.query.filter_by(video_id=video_id).all()
            for r in rows:
                r.is_available = False
                r.is_verified = False
            if rows:
                db.session.commit()
        elif status.get('valid') is True:
            rows = BptVideoLecture.query.filter_by(video_id=video_id).all()
            for r in rows:
                r.is_available = True
                r.is_verified = True
                if status.get('title'):
                    r.title = status['title']
                if status.get('channel'):
                    r.channel_name = status['channel']
            if rows:
                db.session.commit()
        return status

    @classmethod
    def search_youtube_data_api(cls, query, lang='en', max_results=6):
        """
        Official YouTube Data API v3 search + contentDetails duration fetch.
        Returns verified embeddable results when YOUTUBE_API_KEY is configured.
        """
        api_key = getattr(Config, 'YOUTUBE_API_KEY', '') or os.environ.get('YOUTUBE_API_KEY', '')
        if not api_key or not api_key.strip():
            return []

        try:
            qualifier = 'physiotherapy lecture in hindi' if lang == 'hi' else 'physiotherapy medical lecture'
            params = urllib.parse.urlencode({
                'part': 'snippet',
                'q': f"{query} {qualifier}".strip(),
                'type': 'video',
                'videoEmbeddable': 'true',
                'videoSyndicated': 'true',
                'safeSearch': 'strict',
                'maxResults': max_results,
                'key': api_key.strip()
            })
            url = f"https://www.googleapis.com/youtube/v3/search?{params}"
            req = urllib.request.Request(url, headers={'User-Agent': 'SmartEducation-BPT-LMS/2.0'})
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = json.loads(resp.read().decode('utf-8'))

            vid_ids = [item.get('id', {}).get('videoId') for item in data.get('items', []) if item.get('id', {}).get('videoId')]
            if not vid_ids:
                return []

            # Fetch duration + embeddable status from videos endpoint
            detail_params = urllib.parse.urlencode({
                'part': 'snippet,contentDetails,status',
                'id': ','.join(vid_ids),
                'key': api_key.strip()
            })
            detail_url = f"https://www.googleapis.com/youtube/v3/videos?{detail_params}"
            detail_req = urllib.request.Request(detail_url, headers={'User-Agent': 'SmartEducation-BPT-LMS/2.0'})
            with urllib.request.urlopen(detail_req, timeout=5.0) as dresp:
                ddata = json.loads(dresp.read().decode('utf-8'))

            results = []
            for v in ddata.get('items', []):
                st = v.get('status', {})
                if not st.get('embeddable', True) or st.get('privacyStatus') != 'public':
                    continue
                vid = v.get('id')
                snip = v.get('snippet', {})
                dur = cls._parse_iso8601_duration(v.get('contentDetails', {}).get('duration', ''))
                results.append({
                    'video_id': vid,
                    'title': snip.get('title', 'Physiotherapy Lecture'),
                    'channel_name': snip.get('channelTitle', 'YouTube Medical Education'),
                    'duration': dur,
                    'language': lang,
                    'thumbnail_url': snip.get('thumbnails', {}).get('high', {}).get('url') or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    'embed_url': f"https://www.youtube.com/embed/{vid}?rel=0&enablejsapi=1",
                    'source': 'youtube_api',
                    'is_verified': True
                })
            return results
        except Exception as e:
            logger.warning(f"YouTube Data API v3 BPT search error: {e}")
            return []

    @classmethod
    def search_videos(cls, query, lang='all', limit=20):
        """
        Unified BPT Video Search:
        1. Searches persisted BptVideoLecture DB records matching title/channel/subject
        2. Calls YouTube Data API v3 if key is configured
        3. Supplements from curated verified catalog
        """
        q_clean = (query or '').strip()
        results = []
        seen_ids = set()

        # 1. Database search
        db_q = BptVideoLecture.query.filter_by(is_available=True)
        if lang in ('en', 'hi'):
            db_q = db_q.filter_by(language=lang)
        if q_clean:
            pattern = f"%{q_clean}%"
            db_q = db_q.filter(
                (BptVideoLecture.title.ilike(pattern)) |
                (BptVideoLecture.channel_name.ilike(pattern))
            )
        for v in db_q.limit(limit).all():
            if (v.video_id, v.language) not in seen_ids:
                seen_ids.add((v.video_id, v.language))
                results.append(v.to_dict())

        # 2. Live YouTube Data API v3 if key configured & query provided
        if q_clean:
            target_langs = ['en', 'hi'] if lang == 'all' else [lang]
            for lg in target_langs:
                api_vids = cls.search_youtube_data_api(q_clean, lang=lg, max_results=4)
                for av in api_vids:
                    if (av['video_id'], lg) not in seen_ids:
                        seen_ids.add((av['video_id'], lg))
                        results.append(av)

        # 3. Curated verified catalog keyword scan
        if q_clean and len(results) < limit:
            catalog = cls.load_catalog()
            q_words = set(re.findall(r'[a-zA-Z0-9]+', q_clean.lower()))
            for cat_key, bundle in catalog.items():
                target_langs = ['en', 'hi'] if lang == 'all' else [lang]
                for lg in target_langs:
                    for item in bundle.get(lg, []):
                        hay = f"{cat_key} {item.get('title', '')} {item.get('channel', '')}".lower()
                        if any(w in hay for w in q_words):
                            if (item['video_id'], lg) not in seen_ids:
                                seen_ids.add((item['video_id'], lg))
                                results.append({
                                    'id': None,
                                    'video_id': item['video_id'],
                                    'title': item['title'],
                                    'channel_name': item['channel'],
                                    'duration': item.get('duration', ''),
                                    'language': lg,
                                    'thumbnail_url': item['thumbnail_url'],
                                    'embed_url': item['embed_url'],
                                    'source': 'curated_verified',
                                    'is_verified': True,
                                    'is_available': True
                                })
                                if len(results) >= limit:
                                    break

        return results[:limit]

    @classmethod
    def get_videos_for_key(cls, catalog_key):
        """Returns {'en': [...], 'hi': [...], 'playlists_en': [...], 'playlists_hi': [...]} for a domain key."""
        catalog = cls.load_catalog()
        return catalog.get(catalog_key, catalog.get('general_anatomy', {'en': [], 'hi': [], 'playlists_en': [], 'playlists_hi': []}))
