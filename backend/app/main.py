import os
import shutil
import glob
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.app.agent import agent_app
from backend.app.ingest import ingest_directory
from backend.app.qdrant_client import get_qdrant_client, COLLECTION_NAME

load_dotenv()

app = FastAPI(
    title="Multimodal Hardware Diagnostics RAG Backend",
    description="Production RAG API built with LangGraph, Qdrant Hybrid Search (Dense + BM25), and Gemini Vision",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Multimodal Hardware Diagnostics Agent Backend",
        "version": "2.0.0"
    }

@app.get("/health")
def health_check():
    qdrant_ok = False
    try:
        client = get_qdrant_client()
        qdrant_ok = client.collection_exists(COLLECTION_NAME)
    except Exception:
        qdrant_ok = False

    gemini_ok = bool(os.getenv("GEMINI_API_KEY"))

    return {
        "status": "healthy" if (qdrant_ok and gemini_ok) else "degraded",
        "qdrant_connected": qdrant_ok,
        "gemini_configured": gemini_ok,
        "collection": COLLECTION_NAME
    }

@app.get("/documents")
def list_documents():
    """Returns list of technical manuals in the docs library and vector store stats."""
    docs_dir = "backend/docs_library"
    files = glob.glob(os.path.join(docs_dir, "*.*"))
    doc_names = [os.path.basename(f) for f in files if not f.endswith(".tmp")]

    points_count = 0
    try:
        client = get_qdrant_client()
        if client.collection_exists(COLLECTION_NAME):
            info = client.get_collection(COLLECTION_NAME)
            points_count = info.points_count
    except Exception as e:
        print(f"Collection count error: {e}")

    return {
        "documents": doc_names,
        "total_documents": len(doc_names),
        "total_chunks_indexed": points_count
    }

@app.post("/diagnose")
async def diagnose_hardware(
    user_query: str = Form(...),
    image: Optional[UploadFile] = File(None)
):
    """
    Core RAG Endpoint: Accepts user query and optional image upload.
    Executes LangGraph workflow (Vision Analysis -> Qdrant Hybrid Retrieve -> Answer Generation).
    """
    image_path = None
    if image:
        temp_dir = "temp_uploads"
        os.makedirs(temp_dir, exist_ok=True)
        image_path = os.path.join(temp_dir, image.filename)
        
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

    input_state = {
        "user_query": user_query,
        "image_path": image_path,
        "extracted_visual_info": "",
        "retrieved_context": [],
        "final_answer": ""
    }

    try:
        result = agent_app.invoke(input_state)
        
        return {
            "status": "success",
            "user_query": user_query,
            "has_image": bool(image),
            "visual_insights": result.get("extracted_visual_info"),
            "sources_retrieved": result.get("retrieved_context"),
            "answer": result.get("final_answer")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent workflow error: {str(e)}")
    finally:
        if image_path and os.path.exists(image_path):
            os.remove(image_path)

@app.post("/ingest")
async def upload_and_ingest_document(
    file: Optional[UploadFile] = File(None)
):
    """
    Uploads a new technician manual (PDF, MD, TXT) and triggers multi-document re-indexing into Qdrant.
    """
    docs_dir = "backend/docs_library"
    os.makedirs(docs_dir, exist_ok=True)

    if file:
        file_path = os.path.join(docs_dir, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        print(f"📥 Saved new manual '{file.filename}' to docs library.")

    try:
        res = ingest_directory(docs_dir)
        return {
            "status": "success",
            "message": f"Successfully ingested documents into Qdrant Cloud.",
            "details": res
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
