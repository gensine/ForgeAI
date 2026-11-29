"""Hybrid retrieval indexing using ChromaDB (dense) and RankBM25 (lexical).
Combines dense and lexical retrieval via Reciprocal Rank Fusion (RRF).
"""

import hashlib
import re
import uuid
from typing import List, Dict, Any, Tuple
import chromadb
from rank_bm25 import BM25Okapi
from .chunker import Chunk


def _tokenize(text: str) -> List[str]:
    """Simple alphanumeric tokenizer for BM25."""
    return re.findall(r"\w+", text.lower())


class HybridIndex:
    def __init__(self, collection_name: str = "forgeai_kb"):
        self.client = chromadb.Client()
        # Unique suffix prevents concurrent/subsequent builds from deleting an active runner's collection
        self.collection_name = f"{collection_name}_{uuid.uuid4().hex[:8]}"
        self.chroma_coll = self.client.create_collection(name=self.collection_name)
        self.chunks: List[Chunk] = []
        self.chunk_by_id: Dict[str, Chunk] = {}
        self.bm25: BM25Okapi = None
        self.corpus_tokenized: List[List[str]] = []

    def build(self, chunks: List[Chunk]) -> None:
        """Populate Chroma vector store and BM25 index."""
        self.chunks = chunks
        self.chunk_by_id = {c.chunk_id: c for c in chunks}
        
        if not chunks:
            return

        # 1. Dense index in Chroma
        ids = [c.chunk_id for c in chunks]
        docs = [c.text for c in chunks]
        metadatas = [{"doc_id": c.doc_id, "page": c.page, "heading": c.heading} for c in chunks]
        self.chroma_coll.add(ids=ids, documents=docs, metadatas=metadatas)

        # 2. Lexical index in BM25
        self.corpus_tokenized = [_tokenize(c.text) for c in chunks]
        self.bm25 = BM25Okapi(self.corpus_tokenized)

    def retrieve(
        self,
        query: str,
        mode: str = "hybrid",
        top_k: int = 4,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Retrieve chunks using dense, lexical, or hybrid (RRF) search."""
        if not self.chunks:
            return []

        top_k = min(top_k, len(self.chunks))

        # BM25 scores
        query_tokens = _tokenize(query)
        bm25_scores = self.bm25.get_scores(query_tokens)
        bm25_ranked = sorted(
            range(len(self.chunks)), key=lambda i: bm25_scores[i], reverse=True
        )

        if mode == "bm25":
            results = []
            for rank, idx in enumerate(bm25_ranked[:top_k]):
                chunk = self.chunks[idx]
                results.append({
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "page": chunk.page,
                    "heading": chunk.heading,
                    "text": chunk.text,
                    "score": float(bm25_scores[idx])
                })
            return results

        # Dense Chroma scores (auto-recover collection if ever missing)
        try:
            chroma_res = self.chroma_coll.query(query_texts=[query], n_results=top_k * 2)
        except Exception:
            self.collection_name = f"{self.collection_name}_{uuid.uuid4().hex[:6]}"
            self.chroma_coll = self.client.create_collection(name=self.collection_name)
            self.chroma_coll.add(
                ids=[c.chunk_id for c in self.chunks],
                documents=[c.text for c in self.chunks],
                metadatas=[{"doc_id": c.doc_id, "page": c.page, "heading": c.heading} for c in self.chunks]
            )
            chroma_res = self.chroma_coll.query(query_texts=[query], n_results=top_k * 2)
        dense_ids = chroma_res["ids"][0] if chroma_res["ids"] else []
        dense_distances = chroma_res["distances"][0] if chroma_res.get("distances") else []

        if mode == "dense":
            results = []
            for rank, cid in enumerate(dense_ids[:top_k]):
                chunk = self.chunk_by_id.get(cid)
                if chunk:
                    dist = dense_distances[rank] if rank < len(dense_distances) else 1.0
                    score = max(0.0, 1.0 - (dist / 2.0))
                    results.append({
                        "chunk_id": chunk.chunk_id,
                        "doc_id": chunk.doc_id,
                        "page": chunk.page,
                        "heading": chunk.heading,
                        "text": chunk.text,
                        "score": round(score, 4)
                    })
            return results

        # Hybrid: Reciprocal Rank Fusion (RRF)
        # RRF_score = 1 / (60 + rank_dense) + 1 / (60 + rank_bm25)
        rrf_scores: Dict[str, float] = {}

        for rank, cid in enumerate(dense_ids):
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (60.0 + rank + 1.0))

        for rank, idx in enumerate(bm25_ranked[:top_k * 2]):
            cid = self.chunks[idx].chunk_id
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (60.0 + rank + 1.0))

        # Sort by RRF score descending
        sorted_cids = sorted(rrf_scores.keys(), key=lambda c: rrf_scores[c], reverse=True)
        results = []
        for cid in sorted_cids[:top_k]:
            chunk = self.chunk_by_id.get(cid)
            if chunk:
                norm_score = round(rrf_scores[cid] * 30.0, 4) # scaled for readability
                if norm_score >= score_threshold:
                    results.append({
                        "chunk_id": chunk.chunk_id,
                        "doc_id": chunk.doc_id,
                        "page": chunk.page,
                        "heading": chunk.heading,
                        "text": chunk.text,
                        "score": norm_score
                    })
        return results
