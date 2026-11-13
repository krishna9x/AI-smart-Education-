import os
import re
import json
from pypdf import PdfReader

class RAGService:
    @staticmethod
    def extract_text_from_pdf(file_path):
        """
        Extracts text from a PDF file page by page.
        Returns a list of dicts: [{'page': 1, 'text': '...'}] and full preview text.
        """
        chunks = []
        preview_text = ""
        
        try:
            reader = PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                page_num = idx + 1
                text = page.extract_text() or ""
                # Clean up excess whitespace
                clean_text = re.sub(r'\s+', ' ', text).strip()
                if clean_text:
                    # Break into ~500 word chunk windows if page is long
                    words = clean_text.split()
                    chunk_size = 350
                    for c_idx in range(0, max(1, len(words)), chunk_size):
                        sub_chunk = " ".join(words[c_idx:c_idx + chunk_size])
                        chunks.append({
                            'page': page_num,
                            'chunk_id': f"p{page_num}_c{c_idx // chunk_size + 1}",
                            'text': sub_chunk
                        })
                    if len(preview_text) < 1000:
                        preview_text += clean_text[:400] + "...\n"
                        
            return chunks, preview_text, len(reader.pages)
        except Exception as e:
            print(f"Error parsing PDF {file_path}: {e}")
            return [], f"Error extracting text: {str(e)}", 0

    @staticmethod
    def extract_text_from_txt(file_path):
        """Extracts text from plain text or code files."""
        chunks = []
        preview_text = ""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            clean_text = re.sub(r'\s+', ' ', content).strip()
            words = clean_text.split()
            chunk_size = 350
            for c_idx in range(0, max(1, len(words)), chunk_size):
                sub_chunk = " ".join(words[c_idx:c_idx + chunk_size])
                chunks.append({
                    'page': 1,
                    'chunk_id': f"txt_c{c_idx // chunk_size + 1}",
                    'text': sub_chunk
                })
            preview_text = clean_text[:600]
            return chunks, preview_text, 1
        except Exception as e:
            return [], str(e), 0

    @staticmethod
    def retrieve_relevant_chunks(query, chunks, top_k=4):
        """
        Retrieves the top_k most relevant chunks using BM25/keyword scoring.
        Works reliably without requiring external vector DB services.
        """
        if not chunks:
            return []
            
        # Clean query terms (stopwords filtered)
        stopwords = {'the', 'is', 'at', 'which', 'on', 'a', 'an', 'and', 'or', 'in', 'of', 'for', 'to', 'what', 'how', 'explain', 'tell', 'me'}
        terms = [t.lower() for t in re.findall(r'\w+', query) if t.lower() not in stopwords]
        
        if not terms:
            terms = [t.lower() for t in re.findall(r'\w+', query)]
            
        scored_chunks = []
        for chunk in chunks:
            text = chunk.get('text', '').lower()
            score = 0
            for term in terms:
                # Term frequency
                count = text.count(term)
                if count > 0:
                    score += count * 2 + len(term) * 0.5
                    
            if score > 0:
                scored_chunks.append((score, chunk))
                
        # Sort descending by score
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        # If matches found, return top_k
        if scored_chunks:
            return [item[1] for item in scored_chunks[:top_k]]
            
        # If no strict keyword matches, return first few chunks as context
        return chunks[:top_k]
