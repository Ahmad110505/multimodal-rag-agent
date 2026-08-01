import os
import glob
import sys
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client.models import PointStruct, SparseVector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from backend.app.validate_document import validate_pdf_document
except ImportError:
    from app.validate_document import validate_pdf_document

from backend.app.qdrant_client import get_qdrant_client, init_collection, COLLECTION_NAME

load_dotenv()

PDFS_DIR = os.path.join(BASE_DIR, "pdfs")
DOCS_DIR = os.path.join(BASE_DIR, "documents")
DOCS_LIB_DIR = os.path.join(BASE_DIR, "backend", "docs_library")
STATIC_IMG_DIR = os.path.join(BASE_DIR, "backend", "static", "page_images")

COMPONENT_KEYWORDS = {
    "battery": ["battery", "charging", "ac adapter", "power adapter", "dc-in"],
    "display": ["display", "lcd", "screen", "edp", "backlight", "hinge", "oled"],
    "thermal": ["fan", "heatsink", "thermal", "overheating", "temperature", "cooling"],
    "memory": ["ram", "memory", "so-dimm", "dimm"],
    "storage": ["ssd", "nvme", "hdd", "sata", "drive", "storage"],
    "keyboard": ["keyboard", "keys", "backlight keyboard"],
    "touchpad": ["touchpad", "trackpad", "clickpad"],
    "motherboard": ["motherboard", "system board", "mainboard", "power rail", "bios", "cmos"],
    "ports": ["usb", "usb-c", "thunderbolt", "hdmi", "audio", "headphone", "ethernet"]
}

def determine_safety_level(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ["voltmeter", "multimeter", "voltage rail", "short circuit", "pin voltage", "solder"]):
        return "electrical-measurement"
    elif any(k in lower for k in ["remove screws", "disassemble", "disconnect battery", "remove bottom cover", "prying", "peel"]):
        return "technician-disassembly"
    return "user-safe"

def identify_primary_component(text: str) -> str:
    lower = text.lower()
    for comp, keywords in COMPONENT_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return comp.capitalize()
    return "General Hardware"

def extract_tables_as_markdown(page: fitz.Page) -> str:
    table_md_list = []
    try:
        tabs = page.find_tables()
        for tab in tabs:
            df = tab.extract()
            if not df or len(df) < 1:
                continue
            
            header = df[0]
            header_str = "| " + " | ".join([str(c or "").replace("\n", " ").strip() for c in header]) + " |"
            sep_str = "| " + " | ".join(["---"] * len(header)) + " |"
            
            rows_str = []
            for row in df[1:]:
                row_line = "| " + " | ".join([str(c or "").replace("\n", " ").strip() for c in row]) + " |"
                rows_str.append(row_line)
                
            table_md = "\n".join([header_str, sep_str] + rows_str)
            table_md_list.append(table_md)
    except Exception:
        pass
        
    return "\n\n".join(table_md_list)

def render_page_image(page: fitz.Page, pdf_filename: str, page_num: int) -> str:
    pdf_img_dir = os.path.join(STATIC_IMG_DIR, pdf_filename)
    os.makedirs(pdf_img_dir, exist_ok=True)
    
    image_filename = f"page_{page_num}.png"
    save_path = os.path.join(pdf_img_dir, image_filename)
    
    zoom = 150 / 72
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    pix.save(save_path)
    
    return f"/static/page_images/{pdf_filename}/{image_filename}"

def parse_heavy_laptop_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    is_valid, reason, meta = validate_pdf_document(pdf_path)
    if not is_valid:
        print(f"[REJECTED] Skipping invalid non-laptop document '{os.path.basename(pdf_path)}': {reason}")
        return []

    filename = os.path.basename(pdf_path)
    doc = fitz.open(pdf_path)
    manufacturer = meta.get("manufacturer", "Dell")
    model_name = filename.replace("_", " ").replace(".pdf", "").title()
    pages_data = []

    print(f"[PDF INGEST] Parsing verified laptop manual '{filename}' ({len(doc)} pages)...")

    for page_index in range(len(doc)):
        page = doc[page_index]
        page_num = page_index + 1

        raw_text = page.get_text("text").strip()
        table_md = extract_tables_as_markdown(page)

        parent_context = raw_text
        if table_md:
            parent_context += f"\n\n### Extracted Tables (Page {page_num})\n" + table_md

        if not parent_context.strip():
            parent_context = f"[{manufacturer} Laptop Service Manual - Page {page_num} contains visual diagrams or pinouts]"

        web_image_path = render_page_image(page, filename, page_num)
        comp = identify_primary_component(parent_context)
        safety = determine_safety_level(parent_context)

        section_title = f"Page {page_num}"
        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
        if lines and len(lines[0]) < 80:
            section_title = lines[0]

        pages_data.append({
            "source_pdf": filename,
            "manufacturer": manufacturer,
            "model": model_name,
            "document_type": meta.get("document_type", "Service Manual"),
            "component": comp,
            "safety_level": safety,
            "page_number": page_num,
            "section_title": section_title,
            "pdf_path": os.path.abspath(pdf_path),
            "parent_context": parent_context,
            "image_path": web_image_path,
            "confidence": meta.get("confidence", "high")
        })

    doc.close()
    return pages_data

def build_parent_child_chunks(pages_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        length_function=len
    )

    child_chunks = []
    for page_data in pages_data:
        parent_text = page_data["parent_context"]
        splits = text_splitter.split_text(parent_text)

        if not splits:
            splits = [parent_text]

        for chunk_idx, chunk_text in enumerate(splits):
            child_chunks.append({
                "source_pdf": page_data["source_pdf"],
                "manufacturer": page_data["manufacturer"],
                "model": page_data["model"],
                "document_type": page_data["document_type"],
                "component": page_data["component"],
                "safety_level": page_data["safety_level"],
                "page_number": page_data["page_number"],
                "section_title": page_data["section_title"],
                "pdf_path": page_data["pdf_path"],
                "parent_context": page_data["parent_context"],
                "image_path": page_data["image_path"],
                "confidence": page_data["confidence"],
                "content": chunk_text,
                "chunk_index": chunk_idx
            })

    return child_chunks

def ingest_pdfs(target_dirs: Optional[List[str]] = None) -> Dict[str, Any]:
    if target_dirs is None:
        target_dirs = [PDFS_DIR, DOCS_DIR, DOCS_LIB_DIR]

    pdf_files = []
    for d in target_dirs:
        if os.path.exists(d):
            for root, _, files in os.walk(d):
                for f in files:
                    if f.endswith(".pdf"):
                        pdf_files.append(os.path.join(root, f))

    pdf_files = list(set(pdf_files))

    if not pdf_files:
        print(f"[WARNING] No PDF files found in search directories.")
        return {"status": "warning", "chunks_indexed": 0, "documents": []}

    client = get_qdrant_client()
    init_collection(client)

    all_pages_data = []
    for pdf_path in pdf_files:
        pages_data = parse_heavy_laptop_pdf(pdf_path)
        all_pages_data.extend(pages_data)

    if not all_pages_data:
        print("[WARNING] No valid laptop documents were successfully extracted!")
        return {"status": "warning", "chunks_indexed": 0, "documents": []}

    child_chunks = build_parent_child_chunks(all_pages_data)
    print(f"[INFO] Created {len(child_chunks)} searchable child chunks across {len(all_pages_data)} total laptop PDF pages.")

    print("[INFO] Generating Dense (bge-small-en) & Sparse (BM25) Embeddings...")
    dense_model = TextEmbedding("BAAI/bge-small-en-v1.5")
    sparse_model = SparseTextEmbedding("Qdrant/bm25")

    raw_texts = [c["content"] for c in child_chunks]
    dense_embeddings = list(dense_model.embed(raw_texts))
    sparse_embeddings = list(sparse_model.embed(raw_texts))

    points = []
    for idx, (chunk, d_emb, s_emb) in enumerate(zip(child_chunks, dense_embeddings, sparse_embeddings)):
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

    # Upsert in small batches of 35 points with explicit 180s timeout
    batch_size = 35
    total_points = len(points)
    total_batches = (total_points + batch_size - 1) // batch_size
    print(f"[QDRANT] Upserting {total_points} vector points in {total_batches} batches (batch_size={batch_size}) into Qdrant Cloud...")

    for i in range(0, total_points, batch_size):
        batch = points[i:i + batch_size]
        client.upsert(collection_name=COLLECTION_NAME, points=batch, timeout=180.0)
        print(f"   [BATCH SUCCESS] {i//batch_size + 1}/{total_batches} ({len(batch)} points upserted)")

    indexed_docs = list(set(c["source_pdf"] for c in child_chunks))
    print(f"[SUCCESS] Ingestion complete! {total_points} child chunks indexed for laptop manuals: {indexed_docs}")

    return {
        "status": "success",
        "total_pages": len(all_pages_data),
        "chunks_indexed": total_points,
        "documents": indexed_docs
    }

if __name__ == "__main__":
    ingest_pdfs()
