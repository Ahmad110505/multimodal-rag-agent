import os
import glob
import requests
from typing import List, Dict, Any, Optional
import fitz  # PyMuPDF
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client.models import PointStruct, SparseVector

from backend.app.qdrant_client import get_qdrant_client, init_collection, COLLECTION_NAME

load_dotenv()

# Official Apple PDF fallback URL
APPLE_PDF_URL = "https://cdsassets.apple.com/live/6GJYWVAV/user/apple-tv-remote.pdf"

def ensure_sample_documents(docs_dir: str):
    """Ensures sample documentation directory exists and contains reference manuals."""
    os.makedirs(docs_dir, exist_ok=True)
    apple_pdf = os.path.join(docs_dir, "apple_tv_remote.pdf")
    
    # Check if legacy PDF exists in app/DB/ and copy, else download
    legacy_pdf = os.path.join("app", "DB", "apple_tv_remote.pdf")
    if not os.path.exists(apple_pdf):
        if os.path.exists(legacy_pdf):
            print("Copying existing Apple TV Remote PDF to docs library...")
            with open(legacy_pdf, "rb") as f_in, open(apple_pdf, "wb") as f_out:
                f_out.write(f_in.read())
        else:
            print(f"Downloading official Apple PDF from {APPLE_PDF_URL}...")
            try:
                res = requests.get(APPLE_PDF_URL, timeout=15)
                if res.status_code == 200:
                    with open(apple_pdf, "wb") as f:
                        f.write(res.content)
                    print("Download complete!")
            except Exception as e:
                print(f"Warning: Could not download Apple PDF: {e}")

def parse_pdf_file(pdf_path: str) -> List[Dict[str, Any]]:
    """Extracts text page-by-page from a PDF document."""
    doc = fitz.open(pdf_path)
    file_name = os.path.basename(pdf_path)
    product_name = file_name.replace("_", " ").replace(".pdf", "").title()
    pages_data = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            pages_data.append({
                "document": file_name,
                "product": product_name,
                "page_number": page_num + 1,
                "content": text.strip()
            })
    return pages_data

def parse_markdown_or_text(file_path: str) -> List[Dict[str, Any]]:
    """Parses text/markdown technician guides into structured sections."""
    file_name = os.path.basename(file_path)
    product_name = file_name.replace("_", " ").replace(".md", "").replace(".txt", "").title()
    
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    sections = content.split("\n## ")
    data = []
    
    for idx, sec in enumerate(sections):
        sec_title = "General"
        sec_text = sec
        if "\n" in sec:
            lines = sec.split("\n", 1)
            sec_title = lines[0].strip("# ").strip()
            sec_text = lines[1] if len(lines) > 1 else lines[0]
            
        if sec_text.strip():
            data.append({
                "document": file_name,
                "product": product_name,
                "page_number": idx + 1,
                "section": sec_title,
                "content": sec_text.strip()
            })
            
    return data

def chunk_document_data(docs_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Splits document data into optimized RAG chunks."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=450,
        chunk_overlap=60,
        length_function=len
    )

    chunks = []
    for item in docs_data:
        split_texts = text_splitter.split_text(item["content"])
        for chunk_text in split_texts:
            chunks.append({
                "document": item["document"],
                "product": item["product"],
                "page_number": item["page_number"],
                "section": item.get("section", "General"),
                "content": chunk_text
            })
    return chunks

def ingest_directory(docs_dir: str = "backend/docs_library") -> Dict[str, Any]:
    """Scans docs_dir, parses all supported files, generates dense & sparse vectors, and upserts to Qdrant."""
    ensure_sample_documents(docs_dir)
    client = get_qdrant_client()
    init_collection(client)

    all_raw_docs = []
    
    # Process PDF files
    pdf_files = glob.glob(os.path.join(docs_dir, "*.pdf"))
    for pdf in pdf_files:
        print(f"[PDF] Parsing PDF manual: {os.path.basename(pdf)}")
        all_raw_docs.extend(parse_pdf_file(pdf))

    # Process Markdown & Text files
    md_files = glob.glob(os.path.join(docs_dir, "*.md")) + glob.glob(os.path.join(docs_dir, "*.txt"))
    for txt_file in md_files:
        print(f"[MD] Parsing technician guide: {os.path.basename(txt_file)}")
        all_raw_docs.extend(parse_markdown_or_text(txt_file))

    if not all_raw_docs:
        print("[WARNING] No documents found to ingest!")
        return {"status": "warning", "chunks_indexed": 0, "documents": []}

    # Chunk text
    chunks = chunk_document_data(all_raw_docs)
    print(f"[INFO] Created {len(chunks)} searchable chunks across {len(set(c['document'] for c in chunks))} documents.")

    # Embed chunks using FastEmbed
    print("[INFO] Generating Dense (bge-small-en) & Sparse (BM25) Embeddings...")
    dense_model = TextEmbedding("BAAI/bge-small-en-v1.5")
    sparse_model = SparseTextEmbedding("Qdrant/bm25")

    raw_texts = [c["content"] for c in chunks]
    dense_embeddings = list(dense_model.embed(raw_texts))
    sparse_embeddings = list(sparse_model.embed(raw_texts))

    points = []
    for idx, (chunk, d_emb, s_emb) in enumerate(zip(chunks, dense_embeddings, sparse_embeddings)):
        points.append(
            PointStruct(
                id=idx + 1,
                vector={
                    "text-dense": d_emb.tolist(),
                    "text-sparse": SparseVector(
                        indices=s_emb.indices.tolist(),
                        values=s_emb.values.tolist()
                    )
                },
                payload=chunk
            )
        )

    print(f"[QDRANT] Upserting {len(points)} vector points into Qdrant Cloud...")
    client.upsert(collection_name=COLLECTION_NAME, points=points)
    
    indexed_docs = list(set(c["document"] for c in chunks))
    print(f"[SUCCESS] Ingestion complete! {len(points)} chunks indexed for documents: {indexed_docs}")
    
    return {
        "status": "success",
        "chunks_indexed": len(points),
        "documents": indexed_docs
    }

if __name__ == "__main__":
    ingest_directory()
