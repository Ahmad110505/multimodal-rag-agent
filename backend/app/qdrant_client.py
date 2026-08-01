import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, SparseVectorParams

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

COLLECTION_NAME = "hardware_manuals"

def get_qdrant_client() -> QdrantClient:
    """Returns an authenticated Qdrant client instance with extended HTTP timeout."""
    url = os.getenv("QDRANT_URL")
    api_key = os.getenv("QDRANT_API_KEY")
    if not url or not api_key:
        raise ValueError("Missing QDRANT_URL or QDRANT_API_KEY in environment variables!")
    return QdrantClient(url=url, api_key=api_key, timeout=120.0)

def init_collection(client: QdrantClient = None) -> bool:
    """Ensures the hybrid vector collection exists in Qdrant."""
    if client is None:
        client = get_qdrant_client()

    if client.collection_exists(collection_name=COLLECTION_NAME):
        print(f"Collection '{COLLECTION_NAME}' already exists on Qdrant Cloud.")
        return True

    print(f"Creating collection '{COLLECTION_NAME}' on Qdrant Cloud...")
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config={
            "text-dense": VectorParams(
                size=384,  # BAAI/bge-small-en-v1.5 embedding dimension
                distance=Distance.COSINE
            )
        },
        sparse_vectors_config={
            "text-sparse": SparseVectorParams()
        }
    )
    print(f"[SUCCESS] Collection '{COLLECTION_NAME}' created successfully!")
    return True

if __name__ == "__main__":
    init_collection()
