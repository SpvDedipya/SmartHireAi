import numpy as np
import os
from typing import List, Dict, Tuple, Any

# Try importing sentence_transformers and faiss. Use custom fallback if not available or fails.
USE_FALLBACK = False
try:
    from sentence_transformers import SentenceTransformer
    import faiss
except ImportError:
    USE_FALLBACK = True

# Fallback TF-IDF vector space model
class SimpleTFIDFfallback:
    def __init__(self):
        self.vocab = {}
        self.idf = {}
        self.doc_count = 0
        
    def fit(self, texts: List[str]):
        if not texts:
            return
        self.doc_count = len(texts)
        term_docs = {}
        for text in texts:
            words = set(self._tokenize(text))
            for word in words:
                term_docs[word] = term_docs.get(word, 0) + 1
        
        # Calculate IDF
        for word, count in term_docs.items():
            self.idf[word] = np.log((1 + self.doc_count) / (1 + count)) + 1
            
        # Build vocabulary
        self.vocab = {word: idx for idx, word in enumerate(self.idf.keys())}
        
    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r'\b\w{2,}\b', text.lower())
        
    def transform(self, text: str) -> np.ndarray:
        words = self._tokenize(text)
        vec = np.zeros(len(self.vocab) if self.vocab else 1)
        if not self.vocab:
            return vec
        for word in words:
            if word in self.vocab:
                vec[self.vocab[word]] += 1
        # Multiply TF by IDF
        for word, idx in self.vocab.items():
            vec[idx] *= self.idf[word]
        # L2 normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec

import re

# Global embedder singleton
_model = None

def get_embedder():
    global _model, USE_FALLBACK
    if USE_FALLBACK:
        return None
    if _model is None:
        try:
            # Prevent tokenizers warning
            os.environ["TOKENIZERS_PARALLELISM"] = "false"
            _model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as e:
            print(f"Failed to load SentenceTransformer: {e}. Falling back to simple matching.")
            USE_FALLBACK = True
    return _model

class LocalVectorStore:
    def __init__(self):
        global USE_FALLBACK
        self.embedder = get_embedder()
        self.chunks_data = [] # Stores list of dicts {"candidate_id": str, "text": str}
        self.index = None
        self.vector_dim = 384 # all-MiniLM-L6-v2 output dimension
        
        if not USE_FALLBACK:
            try:
                self.index = faiss.IndexFlatIP(self.vector_dim) # Inner Product for cosine similarity
            except Exception as e:
                print(f"FAISS init failed: {e}. Using fallback.")
                USE_FALLBACK = True


    def clear(self):
        self.chunks_data = []
        if not USE_FALLBACK and self.index:
            self.index.reset()

    def chunk_text(self, text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
        """Splits a document into overlapping word-level chunks."""
        words = text.split()
        if len(words) <= chunk_size:
            return [text]
            
        chunks = []
        i = 0
        while i < len(words):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
            i += (chunk_size - overlap)
        return chunks

    def add_candidate(self, candidate_id: str, raw_text: str):
        """Chunks candidate resume and inserts into FAISS / local index."""
        chunks = self.chunk_text(raw_text)
        
        if USE_FALLBACK:
            for c in chunks:
                self.chunks_data.append({"candidate_id": candidate_id, "text": c})
            return
            
        embeddings = []
        for chunk in chunks:
            try:
                emb = self.embedder.encode(chunk, normalize_embeddings=True)
                embeddings.append(emb)
                self.chunks_data.append({"candidate_id": candidate_id, "text": chunk})
            except Exception as e:
                print(f"Error encoding chunk: {e}")
                
        if embeddings:
            emb_matrix = np.array(embeddings).astype('float32')
            self.index.add(emb_matrix)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Searches vector index for matching candidate chunks."""
        if not self.chunks_data:
            return []
            
        if USE_FALLBACK:
            # Fallback simple search: TF-IDF cosine similarity
            tfidf = SimpleTFIDFfallback()
            all_texts = [item["text"] for item in self.chunks_data]
            tfidf.fit(all_texts + [query])
            
            q_vec = tfidf.transform(query)
            scores = []
            for item in self.chunks_data:
                item_vec = tfidf.transform(item["text"])
                # Cosine similarity
                dot_prod = np.dot(q_vec, item_vec)
                scores.append((dot_prod, item))
                
            scores.sort(key=lambda x: x[0], reverse=True)
            results = []
            for score, item in scores[:top_k]:
                results.append({
                    "candidate_id": item["candidate_id"],
                    "text": item["text"],
                    "score": float(score) * 100
                })
            return results

        # FAISS search
        try:
            q_emb = self.embedder.encode(query, normalize_embeddings=True).reshape(1, -1).astype('float32')
            k = min(top_k, len(self.chunks_data))
            if k <= 0:
                return []
                
            distances, indices = self.index.search(q_emb, k)
            
            results = []
            for dist, idx in zip(distances[0], indices[0]):
                if idx < len(self.chunks_data) and idx >= 0:
                    item = self.chunks_data[idx]
                    # Map cosine similarity inner product to 0-100 range
                    score = float(max(0.0, min(1.0, dist))) * 100
                    results.append({
                        "candidate_id": item["candidate_id"],
                        "text": item["text"],
                        "score": score
                    })
            return results
        except Exception as e:
            print(f"Search failed: {e}")
            return []
