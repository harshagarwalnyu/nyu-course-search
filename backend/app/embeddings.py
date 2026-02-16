import logging
import json
import numpy as np
from sqlalchemy.orm import Session
from app.database import DBCourse

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)

# Hugging Face Inference API (New Router)
HF_API_URL = "https://router.huggingface.co/hf-inference/models/BAAI/bge-small-en-v1.5"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def generate_embeddings_api(texts: list[str]) -> list[list[float]]:
    """Generate embeddings using Hugging Face Serverless Inference API (Free Tier).
    Model: BAAI/bge-small-en-v1.5 (384 dim) - Matches DB Schema
    """
    if not settings.HF_INFERENCE_API_KEY:
        logger.warning("HF_INFERENCE_API_KEY missing. Returning mock embeddings.")
        return [[0.0] * 384 for _ in texts]  # Mock 384 dim

    headers = {"Authorization": f"Bearer {settings.HF_INFERENCE_API_KEY}"}

    # Standard HF Inference API format
    payload = {"inputs": texts, "options": {"wait_for_model": True}}

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(HF_API_URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            # HF API returns list of lists (embeddings) or error
            if isinstance(data, dict) and "error" in data:
                raise Exception(f"HF API Error: {data['error']}")

            # Ensure it's a list of lists
            if isinstance(data, list) and len(data) > 0:
                # Check if it's the 3-layer output of BGE-M3 or just dense
                # BGE-M3 API usually returns just the dense embedding or a dict
                # Standard TEI/Inference API returns simple list of lists for feature-extraction
                if isinstance(data[0], list):
                    return data
                # Handle edge case where it returns single list for single input?
                # The logic above assumes batch input -> batch output

            return data

    except Exception as e:
        if 'response' in locals():
            logger.error(f"Embedding API failed ({response.status_code}): {response.text}")
        else:
            logger.error(f"Embedding API failed: {e}")
        raise e


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def rerank_courses_jina(query: str, documents: list[dict]) -> list[dict]:
    """Rerank search results using Jina AI Reranker API (jina-reranker-v2).
    Input: query string, list of dicts with 'text' field.
    Output: list of dicts with 'index' and 'relevance_score'.
    """
    if not settings.JINA_API_KEY:
        logger.warning("JINA_API_KEY missing. Skipping rerank.")
        # Return dummy ranks preserving original order
        return [{"index": i, "relevance_score": 1.0 - (i * 0.01)} for i in range(len(documents))]

    url = "https://api.jina.ai/v1/rerank"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.JINA_API_KEY}",
    }

    # Jina accepts { "model": "jina-reranker-v2-base-multilingual", "query": "...", "documents": ["doc1", "doc2"] }
    # Or simplified list of strings for documents
    doc_texts = [d.get("text", "") for d in documents]

    payload = {
        "model": "jina-reranker-v2-base-multilingual",
        "query": query,
        "documents": doc_texts,
        "top_n": len(documents),
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            # Jina returns { "results": [ { "index": 0, "relevance_score": 0.9, "document": {...} }, ... ] }
            return data.get("results", [])

    except Exception as e:
        logger.error(f"Jina Rerank API failed: {e}")
        # Return fallback preserving order
        return [{"index": i, "relevance_score": 0.0} for i in range(len(documents))]


def perform_vector_search(db: Session, query: str, limit: int = 5) -> list[DBCourse]:
    """Perform semantic search: Embed -> Retrieve (Postgres/SQLite) -> Rerank."""
    
    # 1. Embed Query
    try:
        query_vectors = generate_embeddings_api([query])
        query_vector = query_vectors[0]
    except Exception as e:
        logger.error(f"Failed to embed query: {e}")
        raise e

    # 2. Retrieve Candidates
    candidate_limit = limit * 4
    candidates = []
    
    # Check DB dialect
    is_postgres = db.bind and db.bind.dialect.name == "postgresql"

    if is_postgres:
        candidates = (
            db.query(DBCourse)
            .filter(DBCourse.embedding.is_not(None))
            .order_by(DBCourse.embedding.cosine_distance(query_vector))
            .limit(candidate_limit)
            .all()
        )
    else:
        # SQLite Fallback
        logger.warning("Using manual cosine similarity fallback (SQLite detected)")
        all_courses_iter = db.query(DBCourse).filter(DBCourse.embedding.is_not(None))
        all_courses = all_courses_iter.all()
        
        if all_courses:
            def parse_embedding(emb_val):
                 if isinstance(emb_val, list):
                     return np.array(emb_val, dtype=np.float32)
                 if isinstance(emb_val, str):
                     try:
                         return np.array(json.loads(emb_val), dtype=np.float32)
                     except:
                         return None
                 return None

            valid_candidates = []
            q_vec = np.array(query_vector, dtype=np.float32)
            q_norm = np.linalg.norm(q_vec)
            
            for c in all_courses:
                c_vec = parse_embedding(c.embedding)
                if c_vec is None: 
                    continue
                
                dot_product = np.dot(c_vec, q_vec)
                norm_c = np.linalg.norm(c_vec)
                if norm_c == 0 or q_norm == 0:
                    sim = 0
                else:
                    sim = dot_product / (norm_c * q_norm)
                valid_candidates.append((c, sim))

            # Sort
            valid_candidates.sort(key=lambda x: x[1], reverse=True)
            candidates = [x[0] for x in valid_candidates[:candidate_limit]]

    # 3. Rerank
    if settings.JINA_API_KEY and candidates:
        docs_for_rerank = [{"text": f"{c.title}: {c.description}"} for c in candidates]
        rerank_results = rerank_courses_jina(query, docs_for_rerank)
        rerank_results.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        reranked = []
        for res in rerank_results:
            idx = res.get("index")
            if idx is not None and idx < len(candidates):
                reranked.append(candidates[idx])
        return reranked[:limit]

    return candidates[:limit]
