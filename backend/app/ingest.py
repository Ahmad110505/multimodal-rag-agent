import os
import glob
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client.models import PointStruct, SparseVector

from backend.app.qdrant_client import get_qdrant_client, init_collection, COLLECTION_NAME

load_dotenv()

STATIC_IMG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "page_images")

def extract_tables_as_markdown(page: fitz.Page) -> str:
    """Extracts tables from a PyMuPDF page and formats them into Markdown tables."""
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
    """Renders 150 DPI page PNG image for visual context and frontend display."""
    pdf_img_dir = os.path.join(STATIC_IMG_DIR, pdf_filename)
    os.makedirs(pdf_img_dir, exist_ok=True)
    
    image_filename = f"page_{page_num}.png"
    save_path = os.path.join(pdf_img_dir, image_filename)
    
    zoom = 150 / 72
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    pix.save(save_path)
    
    return f"/static/page_images/{pdf_filename}/{image_filename}"

def parse_heavy_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    """Iterates through every single page of a PDF without truncation."""
    filename = os.path.basename(pdf_path)
    doc = fitz.open(pdf_path)
    product_name = filename.replace("_", " ").replace(".pdf", "").title()
    pages_data = []

    for page_index in range(len(doc)):
        page = doc[page_index]
        page_num = page_index + 1

        raw_text = page.get_text("text").strip()
        table_md = extract_tables_as_markdown(page)

        parent_context = raw_text
        if table_md:
            parent_context += f"\n\n### Extracted Tables (Page {page_num})\n" + table_md

        if not parent_context.strip():
            parent_context = f"[Page {page_num} visual schematic/diagram with minimal raw text]"

        web_image_path = render_page_image(page, filename, page_num)

        section_title = f"Page {page_num}"
        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
        if lines and len(lines[0]) < 80:
            section_title = lines[0]

        pages_data.append({
            "document": filename,
            "source_pdf": filename,
            "product": product_name,
            "page_number": page_num,
            "section_title": section_title,
            "pdf_path": os.path.abspath(pdf_path),
            "parent_context": parent_context,
            "image_path": web_image_path
        })

    doc.close()
    return pages_data

def parse_markdown_or_text(file_path: str) -> List[Dict[str, Any]]:
    """Parses markdown/text diagnostic guides into parent sections."""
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
                "source_pdf": file_name,
                "product": product_name,
                "page_number": idx + 1,
                "section_title": sec_title,
                "pdf_path": os.path.abspath(file_path),
                "parent_context": sec_text.strip(),
                "image_path": ""
            })
            
    return data

def build_parent_child_chunks(raw_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Splits full parent contexts into small child chunks for vector indexing."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        length_function=len
    )

    child_chunks = []
    for item in raw_docs:
        parent_text = item["parent_context"]
        splits = text_splitter.split_text(parent_text)
        if not splits:
            splits = [parent_text]

        for chunk_idx, chunk_text in enumerate(splits):
            child_chunks.append({
                "document": item["document"],
                "source_pdf": item["source_pdf"],
                "product": item["product"],
                "page_number": item["page_number"],
                "section_title": item.get("section_title", "General"),
                "section": item.get("section_title", "General"),
                "pdf_path": item["pdf_path"],
                "parent_context": item["parent_context"],
                "image_path": item["image_path"],
                "content": chunk_text,
                "chunk_index": chunk_idx
            })

    return child_chunks

def ingest_directory(docs_dir: str = "backend/docs_library") -> Dict[str, Any]:
    """Ingests PDFs, MD, and TXT files from directory into Parent-Child vector store."""
    client = get_qdrant_client()
    init_collection(client)

    all_raw_docs = []
    
    # Process PDF files
    pdf_files = glob.glob(os.path.join(docs_dir, "*.pdf"))
    # Also check ./pdfs if present
    root_pdfs = glob.glob("pdfs/*.pdf")
    all_pdfs = list(set(pdf_files + root_pdfs))

    for pdf in all_pdfs:
        print(f"[PDF] Parsing heavy PDF manual: {os.path.basename(pdf)}")
        all_raw_docs.extend(parse_heavy_pdf(pdf))

    # Process Markdown & Text files
    md_files = glob.glob(os.path.join(docs_dir, "*.md")) + glob.glob(os.path.join(docs_dir, "*.txt"))
    for txt_file in md_files:
        print(f"[MD] Parsing technician guide: {os.path.basename(txt_file)}")
        all_raw_docs.extend(parse_markdown_or_text(txt_file))

    if not all_raw_docs:
        print("[WARNING] No documents found to ingest!")
        return {"status": "warning", "chunks_indexed": 0, "documents": []}

    child_chunks = build_parent_child_chunks(all_raw_docs)
    print(f"[INFO] Created {len(child_chunks)} searchable child chunks across {len(all_raw_docs)} parent sections/pages.")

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

    print(f"[QDRANT] Upserting {len(points)} Parent-Child points into Qdrant Cloud...")
    client.upsert(collection_name=COLLECTION_NAME, points=points)
    
    indexed_docs = list(set(c["document"] for c in child_chunks))
    return {
        "status": "success",
        "chunks_indexed": len(points),
        "documents": indexed_docs
    }

if __name__ == "__main__":
    ingest_directory()
