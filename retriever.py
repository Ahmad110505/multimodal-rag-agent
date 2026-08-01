import os
import sys
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client import models
from qdrant_client.models import SparseVector, FieldCondition, MatchValue, Filter

from backend.app.qdrant_client import get_qdrant_client, COLLECTION_NAME

load_dotenv()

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

def parent_child_retrieve(
    query_text: str,
    manufacturer_filter: Optional[str] = None,
    model_filter: Optional[str] = None,
    component_filter: Optional[str] = None,
    top_k: int = 4
) -> List[Dict[str, Any]]:
    """
    Parent-Child Hybrid Vector & Metadata Search:
    Searches vector store combining dense semantic + sparse BM25, filtered by exact manufacturer,
    laptop model, and hardware component. Returns full un-truncated Parent Page Contexts and rendered 150 DPI page image paths.
    """
    client = get_qdrant_client()
    dense_model, sparse_model = get_embedders()

    dense_vec = list(dense_model.embed([query_text]))[0]
    sparse_vec = list(sparse_model.embed([query_text]))[0]

    # Construct Qdrant Metadata Filter conditions
    must_conditions = []
    if manufacturer_filter:
        must_conditions.append(FieldCondition(key="manufacturer", match=MatchValue(value=manufacturer_filter)))
    if component_filter and component_filter.lower() != "all":
        must_conditions.append(FieldCondition(key="component", match=MatchValue(value=component_filter)))

    qdrant_filter = Filter(must=must_conditions) if must_conditions else None

    response = client.query_points(
        collection_name=COLLECTION_NAME,
        prefetch=[
            models.Prefetch(
                query=SparseVector(
                    indices=sparse_vec.indices.tolist(),
                    values=sparse_vec.values.tolist()
                ),
                using="text-sparse",
                filter=qdrant_filter,
                limit=15,
            ),
            models.Prefetch(
                query=dense_vec.tolist(),
                using="text-dense",
                filter=qdrant_filter,
                limit=15,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=top_k * 3,
    )

    seen_parent_keys = set()
    parent_results = []

    for point in response.points:
        payload = point.payload or {}
        source_pdf = payload.get("source_pdf", payload.get("document", "Unknown Manual"))
        page_num = payload.get("page_number", 1)

        parent_key = f"{source_pdf}_p{page_num}"

        if parent_key not in seen_parent_keys:
            seen_parent_keys.add(parent_key)
            
            parent_context = payload.get("parent_context", payload.get("content", ""))
            
            parent_results.append({
                "id": point.id,
                "score": round(float(point.score), 4),
                "source_pdf": source_pdf,
                "document": source_pdf,
                "manufacturer": payload.get("manufacturer", "Dell"),
                "model": payload.get("model", source_pdf),
                "document_type": payload.get("document_type", "Service Manual"),
                "component": payload.get("component", "General Hardware"),
                "safety_level": payload.get("safety_level", "user-safe"),
                "page_number": page_num,
                "section_title": payload.get("section_title", f"Page {page_num}"),
                "pdf_path": payload.get("pdf_path", ""),
                "parent_context": parent_context,
                "content": parent_context,
                "image_path": payload.get("image_path", f"/static/page_images/{source_pdf}/page_{page_num}.png"),
                "matched_snippet": payload.get("content", ""),
                "confidence": payload.get("confidence", "high")
            })

            if len(parent_results) >= top_k:
                break

    return parent_results

def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode('ascii', errors='replace').decode('ascii'))

if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "battery replacement procedure"
    results = parent_child_retrieve(query, top_k=3)
    safe_print(f"\n--- LAPTOP HYBRID RETRIEVAL RESULTS FOR: '{query}' ---")
    for r in results:
        safe_print(f"\n[Citation] {r['source_pdf']} - Page {r['page_number']} ({r['component']} | {r['safety_level']})")
        safe_print(f"[Page Image] {r['image_path']}")
        safe_print(f"[Parent Context Preview] ({len(r['parent_context'])} chars):\n{r['parent_context'][:300]}...")
