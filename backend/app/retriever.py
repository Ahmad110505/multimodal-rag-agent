import os
from typing import List, Dict, Any
from dotenv import load_dotenv
from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client import models
from qdrant_client.models import SparseVector
from backend.app.qdrant_client import get_qdrant_client, COLLECTION_NAME

load_dotenv()

# Global FastEmbed model instances (lazy initialized for performance)
_dense_model = None
_sparse_model = None

def get_embedders():
    global _dense_model, _sparse_model
    if _dense_model is None:
        print("[FastEmbed] Loading BAAI/bge-small-en-v1.5 dense model...")
        _dense_model = TextEmbedding("BAAI/bge-small-en-v1.5")
    if _sparse_model is None:
        print("[FastEmbed] Loading Qdrant/bm25 sparse model...")
        _sparse_model = SparseTextEmbedding("Qdrant/bm25")
    return _dense_model, _sparse_model

def hybrid_retrieve(query_text: str, top_k: int = 4) -> List[Dict[str, Any]]:
    """
    Performs hybrid vector search combining Dense Semantic Embeddings + Sparse BM25 Keywords
    fused via Reciprocal Rank Fusion (RRF) on Qdrant Cloud.
    """
    client = get_qdrant_client()
    dense_model, sparse_model = get_embedders()

    # Generate dense and sparse query vectors
    dense_vec = list(dense_model.embed([query_text]))[0]
    sparse_vec = list(sparse_model.embed([query_text]))[0]

    # Qdrant Prefetch + RRF Fusion
    response = client.query_points(
        collection_name=COLLECTION_NAME,
        prefetch=[
            models.Prefetch(
                query=SparseVector(
                    indices=sparse_vec.indices.tolist(),
                    values=sparse_vec.values.tolist()
                ),
                using="text-sparse",
                limit=10,
            ),
            models.Prefetch(
                query=dense_vec.tolist(),
                using="text-dense",
                limit=10,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=top_k,
    )

    retrieved = []
    for point in response.points:
        payload = point.payload or {}
        retrieved.append({
            "id": point.id,
            "score": round(float(point.score), 4),
            "document": payload.get("document", "Unknown Document"),
            "product": payload.get("product", payload.get("document", "Hardware Manual")),
            "page_number": payload.get("page_number", 1),
            "content": payload.get("content", ""),
            "section": payload.get("section", "General")
        })

    return retrieved
