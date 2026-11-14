import os
import re
import json
import math
from collections import Counter
from pypdf import PdfReader


class RAGService:
    STOPWORDS = {
        'the', 'is', 'at', 'which', 'on', 'a', 'an', 'and', 'or', 'in',
        'of', 'for', 'to', 'what', 'how', 'explain', 'tell', 'me', 'please',
        'can', 'you', 'about', 'this', 'that', 'with', 'from', 'are', 'was',
        'were', 'be', 'been', 'it', 'its', 'do', 'does', 'did', 'have', 'has'
    }

    @staticmethod
    def extract_text_from_pdf(file_path):
        """
        Extracts text from PDF, returns (chunks, preview, page_count).
        Each chunk: {'page': int, 'chunk_id': str, 'text': str}
        """
        chunks = []
        preview_text = ""
        try:
            reader = PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                page_num = idx + 1
                text = page.extract_text() or ""
                clean_text = re.sub(r'\s+', ' ', text).strip()
                if not clean_text:
                    continue
                words = clean_text.split()
                chunk_size = 300
                overlap = 50
                step = chunk_size - overlap
                for c_idx in range(0, len(words), step):
                    sub_words = words[c_idx:c_idx + chunk_size]
                    if len(sub_words) < 15:
                        continue
                    sub_chunk = " ".join(sub_words)
                    chunks.append({
                        'page': page_num,
                        'chunk_id': f"p{page_num}_c{c_idx // step + 1}",
                        'text': sub_chunk
                    })
                if len(preview_text) < 800:
                    preview_text += clean_text[:300] + "...\n"
            return chunks, preview_text, len(reader.pages)
        except Exception as e:
            print(f"Error parsing PDF {file_path}: {e}")
            return [], f"Error extracting text: {str(e)}", 0

    @staticmethod
    def extract_text_from_txt(file_path):
        """Extracts text from plain text files."""
        chunks = []
        preview_text = ""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            clean_text = re.sub(r'\s+', ' ', content).strip()
            words = clean_text.split()
            chunk_size = 300
            overlap = 50
            step = chunk_size - overlap
            for c_idx in range(0, max(1, len(words)), step):
                sub_words = words[c_idx:c_idx + chunk_size]
                if len(sub_words) < 10:
                    continue
                chunks.append({
                    'page': 1,
                    'chunk_id': f"txt_c{c_idx // step + 1}",
                    'text': " ".join(sub_words)
                })
            preview_text = clean_text[:600]
            return chunks, preview_text, 1
        except Exception as e:
            return [], str(e), 0

    @classmethod
    def _tokenize(cls, text):
        tokens = re.findall(r'\b\w+\b', text.lower())
        return [t for t in tokens if t not in cls.STOPWORDS and len(t) > 2]

    @classmethod
    def _bm25_score(cls, query_terms, chunk_text, avg_dl, k1=1.5, b=0.75):
        tokens = cls._tokenize(chunk_text)
        dl = len(tokens)
        if dl == 0:
            return 0.0
        tf_map = Counter(tokens)
        score = 0.0
        for term in query_terms:
            tf = tf_map.get(term, 0)
            if tf > 0:
                # Simplified BM25 (IDF=1 since single corpus)
                numerator = tf * (k1 + 1)
                denominator = tf + k1 * (1 - b + b * (dl / max(1, avg_dl)))
                score += numerator / denominator
                # Bonus for longer term matches (more specific)
                score += len(term) * 0.1
        return score

    @classmethod
    def retrieve_relevant_chunks(cls, query, chunks, top_k=5):
        """
        BM25-style retrieval of the most relevant chunks for the query.
        Falls back to first chunks if no keyword match found.
        """
        if not chunks:
            return []

        query_terms = cls._tokenize(query)
        if not query_terms:
            # Fallback: use all words
            query_terms = [t.lower() for t in re.findall(r'\b\w+\b', query) if len(t) > 2]

        avg_dl = sum(len(c.get('text', '').split()) for c in chunks) / max(1, len(chunks))

        scored = []
        for chunk in chunks:
            score = cls._bm25_score(query_terms, chunk.get('text', ''), avg_dl)
            if score > 0:
                scored.append((score, chunk))

        scored.sort(key=lambda x: x[0], reverse=True)

        if scored:
            return [item[1] for item in scored[:top_k]]

        # No keyword matches — return first chunks as general context
        return chunks[:min(top_k, len(chunks))]
