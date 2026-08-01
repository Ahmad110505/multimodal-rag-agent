import os
import shutil
import glob
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv, set_key

from backend.app.agent import agent_app
from backend.app.ingest import ingest_directory
from ingest_pdfs import ingest_pdfs
from backend.app.qdrant_client import get_qdrant_client, COLLECTION_NAME
from backend.app.cases import (
    create_case, get_case, list_all_cases, add_measurement, add_technician_note, update_case_diagnosis
)

load_dotenv()

app = FastAPI(
    title="Laptop Hardware Diagnostic API",
    description="Production API for Laptop Troubleshooting, Measurement Ledgers, Evidence Attribution, and Parent-Child Manual RAG",
    version="5.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
PAGE_IMG_DIR = os.path.join(STATIC_DIR, "page_images")
os.makedirs(PAGE_IMG_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class CreateCaseRequest(BaseModel):
    model: Optional[str] = "Dell Inspiron 15 3552"
    manufacturer: Optional[str] = "Dell"
    symptoms: Optional[List[str]] = None
    dropped: Optional[bool] = False
    liquid_damage: Optional[bool] = False
    charger_replaced: Optional[bool] = False
    bios_updated: Optional[bool] = False

class AddMeasurementRequest(BaseModel):
    test_point: str
    expected: str
    actual: str
    unit: Optional[str] = "V"

class AddNoteRequest(BaseModel):
    note: str

class SettingsUpdateRequest(BaseModel):
    llm_provider: Optional[str] = None
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    qdrant_url: Optional[str] = None
    qdrant_api_key: Optional[str] = None

def _mask_val(val: Optional[str]) -> str:
    if not val:
        return "Not Configured"
    if len(val) > 10:
        return val[:6] + "..." + val[-4:]
    return "***"

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Laptop Hardware Diagnostic API",
        "version": "5.0.0"
    }

@app.get("/health")
def health_check():
    qdrant_ok = False
    try:
        client = get_qdrant_client()
        qdrant_ok = client.collection_exists(COLLECTION_NAME)
    except Exception:
        qdrant_ok = False

    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    has_llm = bool(
        os.getenv("GEMINI_API_KEY") or
        os.getenv("OPENAI_API_KEY") or
        os.getenv("ANTHROPIC_API_KEY") or
        os.getenv("GROQ_API_KEY")
    )

    return {
        "status": "healthy" if (qdrant_ok and has_llm) else "degraded",
        "provider": provider,
        "qdrant_connected": qdrant_ok,
        "llm_configured": has_llm,
        "collection": COLLECTION_NAME
    }

# --- DYNAMIC SETTINGS ENDPOINTS ---

@app.get("/api/settings")
def get_settings():
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
    groq_key = os.getenv("GROQ_API_KEY", "")
    qdrant_url = os.getenv("QDRANT_URL", "")
    qdrant_key = os.getenv("QDRANT_API_KEY", "")

    return {
        "llm_provider": provider,
        "gemini_api_key_configured": bool(gemini_key),
        "masked_gemini_key": _mask_val(gemini_key),
        "openai_api_key_configured": bool(openai_key),
        "masked_openai_key": _mask_val(openai_key),
        "anthropic_api_key_configured": bool(anthropic_key),
        "masked_anthropic_key": _mask_val(anthropic_key),
        "groq_api_key_configured": bool(groq_key),
        "masked_groq_key": _mask_val(groq_key),
        "qdrant_url_configured": bool(qdrant_url),
        "qdrant_url": qdrant_url or "Default Local",
        "qdrant_key_configured": bool(qdrant_key),
        "masked_qdrant_key": _mask_val(qdrant_key)
    }

@app.post("/api/settings")
def update_settings(req: SettingsUpdateRequest):
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
    updated_fields = []

    if req.llm_provider and req.llm_provider.strip():
        val = req.llm_provider.strip().lower()
        os.environ["LLM_PROVIDER"] = val
        try: set_key(env_path, "LLM_PROVIDER", val)
        except Exception: pass
        updated_fields.append("AI Provider")

    if req.gemini_api_key and req.gemini_api_key.strip():
        val = req.gemini_api_key.strip()
        os.environ["GEMINI_API_KEY"] = val
        try: set_key(env_path, "GEMINI_API_KEY", val)
        except Exception: pass
        updated_fields.append("Gemini API Key")

    if req.openai_api_key and req.openai_api_key.strip():
        val = req.openai_api_key.strip()
        os.environ["OPENAI_API_KEY"] = val
        try: set_key(env_path, "OPENAI_API_KEY", val)
        except Exception: pass
        updated_fields.append("OpenAI API Key")

    if req.anthropic_api_key and req.anthropic_api_key.strip():
        val = req.anthropic_api_key.strip()
        os.environ["ANTHROPIC_API_KEY"] = val
        try: set_key(env_path, "ANTHROPIC_API_KEY", val)
        except Exception: pass
        updated_fields.append("Anthropic API Key")

    if req.groq_api_key and req.groq_api_key.strip():
        val = req.groq_api_key.strip()
        os.environ["GROQ_API_KEY"] = val
        try: set_key(env_path, "GROQ_API_KEY", val)
        except Exception: pass
        updated_fields.append("Groq API Key")

    if req.qdrant_url and req.qdrant_url.strip():
        val = req.qdrant_url.strip()
        os.environ["QDRANT_URL"] = val
        try: set_key(env_path, "QDRANT_URL", val)
        except Exception: pass
        updated_fields.append("Qdrant Cluster URL")

    if req.qdrant_api_key and req.qdrant_api_key.strip():
        val = req.qdrant_api_key.strip()
        os.environ["QDRANT_API_KEY"] = val
        try: set_key(env_path, "QDRANT_API_KEY", val)
        except Exception: pass
        updated_fields.append("Qdrant API Key")

    if not updated_fields:
        raise HTTPException(status_code=400, detail="No settings values provided.")

    return {
        "status": "success",
        "message": f"Updated settings: {', '.join(updated_fields)}.",
        "settings": get_settings()
    }

# --- CASE MANAGEMENT ENDPOINTS ---

@app.post("/api/cases")
def api_create_case(req: CreateCaseRequest):
    flags = {
        "dropped": req.dropped or False,
        "liquid_damage": req.liquid_damage or False,
        "charger_replaced": req.charger_replaced or False,
        "bios_updated": req.bios_updated or False
    }
    case_data = create_case(
        model=req.model or "Dell Inspiron 15 3552",
        manufacturer=req.manufacturer or "Dell",
        symptoms=req.symptoms or ["Laptop won't power on"],
        context_flags=flags
    )
    return {"status": "success", "case": case_data}

@app.get("/api/cases")
def api_list_cases():
    cases = list_all_cases()
    return {"cases": cases, "total": len(cases)}

@app.get("/api/cases/{case_id}")
def api_get_case(case_id: str):
    case_data = get_case(case_id)
    if not case_data:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    return {"case": case_data}

@app.post("/api/cases/{case_id}/measurements")
def api_add_measurement(case_id: str, req: AddMeasurementRequest):
    updated = add_measurement(
        case_id=case_id,
        test_point=req.test_point,
        expected=req.expected,
        actual=req.actual,
        unit=req.unit or "V"
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    return {"status": "success", "case": updated}

@app.post("/api/cases/{case_id}/notes")
def api_add_note(case_id: str, req: AddNoteRequest):
    updated = add_technician_note(case_id=case_id, note_text=req.note)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    return {"status": "success", "case": updated}

@app.get("/api/models")
def get_verified_models():
    models_list = [
        {"manufacturer": "Dell", "family": "Inspiron", "model": "Dell Inspiron 15 3552", "verification_status": "VERIFIED", "doc": "dell_inspiron_15_3552_service_manual.pdf"},
        {"manufacturer": "Dell", "family": "Latitude", "model": "Dell Latitude E6410", "verification_status": "VERIFIED", "doc": "dell_latitude_e6410_service_manual.pdf"},
        {"manufacturer": "Dell", "family": "Hardware Guide", "model": "Dell Laptop Hardware Maintenance", "verification_status": "VERIFIED", "doc": "dell_hardware_maintenance_guide.md"},
        {"manufacturer": "Apple", "family": "MacBook Pro", "model": "Apple MacBook Pro 16", "verification_status": "VERIFIED", "doc": "macbook_hardware_diagnostic_guide.md"},
        {"manufacturer": "HP", "family": "EliteBook", "model": "HP EliteBook Hardware Maintenance", "verification_status": "VERIFIED", "doc": "hp_hardware_maintenance_guide.md"},
        {"manufacturer": "ASUS", "family": "ROG / ZenBook", "model": "ASUS Laptop Diagnostic Guide", "verification_status": "VERIFIED", "doc": "asus_hardware_diagnostic_guide.md"}
    ]
    return {"verified_models": models_list, "total": len(models_list)}

@app.get("/api/components")
def get_hardware_components():
    components = [
        {"id": "power", "name": "Power & AC Adapter", "icon": "zap"},
        {"id": "battery", "name": "Battery & Charging", "icon": "battery-charging"},
        {"id": "display", "name": "Display, LCD & eDP Cable", "icon": "monitor"},
        {"id": "thermal", "name": "Cooling Fan & Overheating", "icon": "thermometer"},
        {"id": "memory", "name": "RAM & SO-DIMM", "icon": "cpu"},
        {"id": "storage", "name": "SSD, NVMe & SATA Storage", "icon": "hard-drive"},
        {"id": "keyboard", "name": "Keyboard & Backlight", "icon": "keyboard"},
        {"id": "touchpad", "name": "Touchpad & Trackpad", "icon": "mouse-pointer"},
        {"id": "motherboard", "name": "Motherboard & Power Rails", "icon": "server"},
        {"id": "ports", "name": "USB, USB-C & HDMI Ports", "icon": "usb"}
    ]
    return {"components": components}

@app.get("/documents")
def list_documents():
    pdf_dir = "pdfs"
    doc_dir = "documents"
    legacy_dir = "backend/docs_library"
    
    files = glob.glob(os.path.join(pdf_dir, "*.pdf")) + glob.glob(os.path.join(legacy_dir, "*.*"))
    doc_names = list(set([os.path.basename(f) for f in files if not f.endswith(".tmp") and not f.endswith(".py")]))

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

@app.get("/page_image/{doc_name}/{page_num}")
def get_page_image(doc_name: str, page_num: int):
    img_path = os.path.join(PAGE_IMG_DIR, doc_name, f"page_{page_num}.png")
    if not os.path.exists(img_path):
        raise HTTPException(status_code=404, detail=f"Rendered image for {doc_name} page {page_num} not found.")
    return FileResponse(img_path, media_type="image/png")

@app.post("/diagnose")
async def diagnose_hardware(
    user_query: str = Form(...),
    case_id: Optional[str] = Form(None),
    selected_manufacturer: Optional[str] = Form(None),
    selected_model: Optional[str] = Form(None),
    selected_component: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    image_path = None
    if image:
        temp_dir = "temp_uploads"
        os.makedirs(temp_dir, exist_ok=True)
        image_path = os.path.join(temp_dir, image.filename)
        
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

    measurements = []
    if case_id:
        cdata = get_case(case_id)
        if cdata:
            measurements = cdata.get("measurements", [])
            if not selected_model and cdata.get("device_info"):
                selected_model = cdata["device_info"].get("model")

    input_state = {
        "case_id": case_id,
        "user_query": user_query,
        "selected_manufacturer": selected_manufacturer,
        "selected_model": selected_model,
        "selected_component": selected_component,
        "measurements_context": measurements,
        "image_path": image_path,
        "extracted_visual_info": "",
        "retrieved_context": [],
        "safety_summary": "",
        "final_answer": ""
    }

    try:
        result = agent_app.invoke(input_state)
        
        raw_sources = result.get("retrieved_context", [])
        enriched_sources = []
        for src in raw_sources:
            source_pdf = src.get("source_pdf", src.get("document", "Manual.pdf"))
            page_num = src.get("page_number", 1)
            img_path = src.get("image_path", f"/static/page_images/{source_pdf}/page_{page_num}.png")
            
            enriched_sources.append({
                "source_pdf": source_pdf,
                "manufacturer": src.get("manufacturer", "Dell"),
                "model": src.get("model", source_pdf),
                "citation": f"{source_pdf} - Page {page_num}",
                "page_number": page_num,
                "component": src.get("component", "General Hardware"),
                "safety_level": src.get("safety_level", "user-safe"),
                "section_title": src.get("section_title", f"Page {page_num}"),
                "parent_context": src.get("parent_context", src.get("content", "")),
                "image_url": img_path,
                "relevance_score": src.get("score", 0.0)
            })

        if case_id:
            update_case_diagnosis(
                case_id=case_id,
                diagnosis=result.get("final_answer", "")[:300],
                confidence="HIGH" if enriched_sources else "MEDIUM",
                repair_procedure=["See full workstation report"],
                state="DIAGNOSIS_READY"
            )

        return {
            "status": "success",
            "case_id": case_id,
            "user_query": user_query,
            "selected_model": selected_model,
            "has_image": bool(image),
            "safety_level": result.get("safety_summary"),
            "visual_insights": result.get("extracted_visual_info"),
            "sources_retrieved": enriched_sources,
            "answer": result.get("final_answer")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Diagnostic execution failed: {str(e)}")
    finally:
        if image_path and os.path.exists(image_path):
            os.remove(image_path)

@app.post("/ingest")
async def upload_and_ingest_document(
    file: Optional[UploadFile] = File(None)
):
    docs_dir = "documents"
    pdfs_dir = "pdfs"
    os.makedirs(docs_dir, exist_ok=True)
    os.makedirs(pdfs_dir, exist_ok=True)

    if file:
        target_folder = pdfs_dir if file.filename.lower().endswith(".pdf") else docs_dir
        file_path = os.path.join(target_folder, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        print(f"📥 Saved manual '{file.filename}' for validation.")

    try:
        pdf_res = ingest_pdfs([pdfs_dir, docs_dir])
        doc_res = ingest_directory()
        return {
            "status": "success",
            "message": "Processed and indexed verified laptop service documentation.",
            "pdf_details": pdf_res,
            "general_details": doc_res
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
