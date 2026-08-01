import os
import re
import httpx
from typing import TypedDict, Optional, List, Dict, Any
from dotenv import load_dotenv
from PIL import Image

from langgraph.graph import StateGraph, END, START
from backend.app.vision import analyze_hardware_image
from backend.app.retriever import parent_child_retrieve
from backend.app.cases import add_measurement

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

MEASUREMENT_REGEX = [
    r'([A-Za-z0-9_]+)\s+(?:is|reads|measured|reading|=|at)\s+([0-9\.]+\s*(?:v|volts|vcc|mv|ohm|ohms|a|amps|c|degree)?)',
    r'([0-9\.]+\s*(?:v|volts|mv|ohm|a))\s+(?:at|on|for)\s+([A-Za-z0-9_]+)'
]

class AgentState(TypedDict):
    case_id: Optional[str]
    user_query: str
    selected_manufacturer: Optional[str]
    selected_model: Optional[str]
    selected_component: Optional[str]
    measurements_context: Optional[List[Dict[str, Any]]]
    image_path: Optional[str]
    extracted_visual_info: str
    retrieved_context: List[Dict[str, Any]]
    safety_summary: str
    final_answer: str

def parse_natural_language_measurements(query: str, case_id: Optional[str]):
    if not case_id:
        return
    query_lower = query.lower()
    for pattern in MEASUREMENT_REGEX:
        matches = re.findall(pattern, query_lower, re.IGNORECASE)
        for m in matches:
            if len(m) == 2:
                part1, part2 = m[0].strip(), m[1].strip()
                if any(c.isdigit() for c in part1) and not any(k in part1 for k in ['q', 'u', 'd', 'p', 'dc', 'rail', 'pin']):
                    val_str, tp_str = part1, part2
                else:
                    tp_str, val_str = part1, part2

                if len(tp_str) >= 2:
                    print(f"   [Natural Language Extraction] Extracted Measurement: {tp_str} = {val_str}")
                    add_measurement(
                        case_id=case_id,
                        test_point=tp_str.upper(),
                        expected="Authoritative Spec",
                        actual=val_str.upper(),
                        unit="V"
                    )

def vision_node(state: AgentState) -> Dict[str, Any]:
    image_path = state.get("image_path")
    if not image_path or not os.path.exists(image_path):
        return {"extracted_visual_info": ""}

    print("\n[Vision Analysis] Inspecting uploaded user hardware photo...")
    try:
        visual_summary = analyze_hardware_image(image_path, state.get("user_query", ""))
        print(f"   Visual insights preview: {visual_summary[:120]}...")
        return {"extracted_visual_info": visual_summary}
    except Exception as e:
        print(f"[Warning] Vision analysis error: {e}")
        return {"extracted_visual_info": f"Image processing failed: {str(e)}"}

def retriever_node(state: AgentState) -> Dict[str, Any]:
    visual_info = state.get("extracted_visual_info", "")

    if visual_info.startswith("[NON_HARDWARE_IMAGE"):
        print("   [Skip Retrieval] Image is non-hardware / person photo.")
        return {"retrieved_context": []}

    print("\n[Model-Constrained Retriever] Searching verified laptop manuals...")

    search_query = state["user_query"]
    if visual_info:
        search_query += f" {visual_info}"

    mfg_filter = state.get("selected_manufacturer")
    model_filter = state.get("selected_model")
    comp_filter = state.get("selected_component")

    try:
        retrieved_parent_pages = parent_child_retrieve(
            query_text=search_query,
            manufacturer_filter=mfg_filter,
            model_filter=model_filter,
            component_filter=comp_filter,
            top_k=4
        )
        print(f"   Retrieved {len(retrieved_parent_pages)} full Parent PDF pages/sections.")
        return {"retrieved_context": retrieved_parent_pages}
    except Exception as e:
        print(f"[Warning] Parent-Child Retrieval error: {e}")
        return {"retrieved_context": []}

def generator_node(state: AgentState) -> Dict[str, Any]:
    """
    Multi-Provider Diagnostic Reasoning Engine:
    Routes queries across Gemini, OpenAI, Anthropic, or Groq based on configured LLM_PROVIDER.
    """
    visual_info = state.get("extracted_visual_info", "")
    parse_natural_language_measurements(state["user_query"], state.get("case_id"))

    if visual_info.startswith("[NON_HARDWARE_IMAGE"):
        clean_msg = (
            "📷 **Non-Laptop Image Detected**\n\n"
            "The photo captured/uploaded appears to be a person or non-computer image rather than a laptop hardware component or diagnostic LED indicator.\n\n"
            "**To analyze a hardware issue:**\n"
            "1. Use the camera 📷 or attachment 📎 button to take a photo of your **laptop hardware** (e.g. motherboard, power LED, charging port, battery, screen, or keyboard).\n"
            "2. Or enter your specific laptop model and hardware problem in the chat prompt below."
        )
        return {
            "safety_summary": "USER-SAFE TROUBLESHOOTING",
            "final_answer": clean_msg
        }

    print("\n[Multi-Provider Diagnostic Generator] Synthesizing diagnostic dialogue...")

    retrieved_context = state.get("retrieved_context", [])
    context_text_blocks = []
    page_images_to_feed = []
    safety_levels = set()

    for idx, c in enumerate(retrieved_context):
        pdf_name = c.get("source_pdf", c.get("document", "Manual.pdf"))
        page_num = c.get("page_number", 1)
        sec_title = c.get("section_title", "General")
        parent_text = c.get("parent_context", c.get("content", ""))
        img_rel_path = c.get("image_path", "")
        safety = c.get("safety_level", "user-safe")
        safety_levels.add(safety)

        block_header = f"=== SOURCE DOCUMENT [{idx+1}]: {pdf_name} - Page {page_num} ({sec_title} | Safety: {safety}) ==="
        context_text_blocks.append(f"{block_header}\n{parent_text}")

        if img_rel_path:
            clean_rel = img_rel_path.lstrip("/").replace("/", os.sep)
            abs_img_path = os.path.join(BASE_DIR, "backend", clean_rel)
            if not os.path.exists(abs_img_path):
                abs_img_path = os.path.join(BASE_DIR, clean_rel)

            if os.path.exists(abs_img_path):
                try:
                    pil_img = Image.open(abs_img_path)
                    page_images_to_feed.append((f"{pdf_name} - Page {page_num}", pil_img))
                except Exception as img_err:
                    print(f"[Warning] Failed to load rendered page image '{abs_img_path}': {img_err}")

    context_str = "\n\n".join(context_text_blocks) if context_text_blocks else "NO_VERIFIED_DOCUMENTATION_RETRIEVED"

    measurements = state.get("measurements_context", [])
    meas_str = "None logged yet"
    if measurements:
        meas_lines = []
        for m in measurements:
            meas_lines.append(f"- {m.get('test_point')}: Expected {m.get('expected')}, Actual {m.get('actual')} -> Result: {m.get('result')}")
        meas_str = "\n".join(meas_lines)

    safety_warning = "USER-SAFE TROUBLESHOOTING"
    if "electrical-measurement" in safety_levels:
        safety_warning = "CRITICAL SAFETY HAZARD: HIGH-RISK ELECTRICAL MEASUREMENT REQUIRED (QUALIFIED TECHNICIAN ONLY)"
    elif "technician-disassembly" in safety_levels:
        safety_warning = "TECHNICIAN WARNING: INTERNAL HARDWARE DISASSEMBLY REQUIRED (ESD PRECAUTIONS REQUIRED)"

    system_prompt = f"""You are an expert senior laptop hardware repair engineer conversing with a technician in a chat-style interface.
Guide the user through diagnosing their laptop issue conversationally, step-by-step.

=== RETRIEVED AUTHORITATIVE LAPTOP SERVICE MANUAL CONTEXT ===
{context_str}

=== LOGGED MEASUREMENT HISTORY ===
{meas_str}

=== HARDWARE PHOTO VISUAL ANALYSIS ===
{visual_info if visual_info else "No user photo uploaded."}

=== TARGET MODEL & QUERY ===
Model: {state.get('selected_model') or 'Specified Laptop Model'}
Query: {state['user_query']}

CHAT DIALOGUE CONSTRAINTS:
1. CONVERSATIONAL TONE: Write naturally like an expert repair engineer pair-programming/diagnosing with the technician.
2. STEP-BY-STEP GUIDANCE: Ask clear diagnostic follow-ups (e.g. *"Let's test the power input first. Do you have a multimeter available?"*).
3. INLINE DIAGNOSTIC CARDS: Insert compact markdown elements naturally inside your message when helpful:
   - Compact Measurement Card:
     ```
     ────────────────────────
     ### Measurement: Q501 Source → Ground
     Expected: ~19V | Actual: 0V | Result: FAIL
     ────────────────────────
     ```
   - Compact Finding Card:
     ```
     ────────────────────────
     ### Diagnostic Finding
     🔴 Possible input power-path fault (Confidence: High)
     ────────────────────────
     ```
4. CONCISE SAFETY WARNING: Include brief contextual safety warnings when recommending disassembly or live voltage checks (e.g. *"⚠️ Disconnect AC power and battery before measuring resistance."*).
5. NATURAL CITATIONS: Cite service manuals inside your conversational response naturally: **[dell_inspiron_15_3552_service_manual.pdf - Page 10]**.
6. ZERO HALLUCINATION: If specific specs or pinouts are not in the retrieved manual, explicitly state:
   "Not verified in the available service documentation for this model." """

    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    answer_text = ""

    # 1. GEMINI PROVIDER
    if provider == "gemini" or os.getenv("GEMINI_API_KEY"):
        try:
            from google import genai
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                client = genai.Client(api_key=api_key)
                contents: List[Any] = [system_prompt]
                if page_images_to_feed:
                    contents.append("\n--- RENDERED SOURCE PDF PAGE SCHEMATICS FOR VISUAL INSPECTION ---")
                    for label, img_obj in page_images_to_feed:
                        contents.append(f"\nRendered Page Image: {label}")
                        contents.append(img_obj)
                res = client.models.generate_content(model="gemini-2.5-flash", contents=contents)
                answer_text = res.text
        except Exception as e:
            print(f"⚠️ Gemini text generation error: {e}")

    # 2. OPENAI PROVIDER (GPT-4o / GPT-4o-mini)
    if not answer_text and (provider == "openai" or os.getenv("OPENAI_API_KEY")):
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "gpt-4o",
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": state["user_query"]}],
                    "max_tokens": 1200
                }
                res = httpx.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=45.0)
                if res.status_code == 200:
                    answer_text = res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"⚠️ OpenAI text generation error: {e}")

    # 3. ANTHROPIC PROVIDER (Claude 3.5 Sonnet)
    if not answer_text and (provider == "anthropic" or os.getenv("ANTHROPIC_API_KEY")):
        try:
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if api_key:
                headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
                payload = {
                    "model": "claude-3-5-sonnet-20241022",
                    "max_tokens": 1200,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": state["user_query"]}]
                }
                res = httpx.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers, timeout=45.0)
                if res.status_code == 200:
                    answer_text = res.json()["content"][0]["text"]
        except Exception as e:
            print(f"⚠️ Anthropic text generation error: {e}")

    # 4. GROQ PROVIDER (Llama 3.3 70B Versatile)
    if not answer_text and (provider == "groq" or os.getenv("GROQ_API_KEY")):
        try:
            api_key = os.getenv("GROQ_API_KEY")
            if api_key:
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": state["user_query"]}],
                    "max_tokens": 1200
                }
                res = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=45.0)
                if res.status_code == 200:
                    answer_text = res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"⚠️ Groq text generation error: {e}")

    if not answer_text:
        answer_text = "Diagnostic generation failed. Please verify your selected AI Provider API Key in Settings."

    return {
        "safety_summary": safety_warning,
        "final_answer": answer_text
    }

def route_input(state: AgentState) -> str:
    if state.get("image_path") and os.path.exists(state["image_path"]):
        return "vision"
    return "retriever"

workflow = StateGraph(AgentState)

workflow.add_node("vision", vision_node)
workflow.add_node("retriever", retriever_node)
workflow.add_node("generator", generator_node)

workflow.add_conditional_edges(
    START,
    route_input,
    {
        "vision": "vision",
        "retriever": "retriever"
    }
)
workflow.add_edge("vision", "retriever")
workflow.add_edge("retriever", "generator")
workflow.add_edge("generator", END)

agent_app = workflow.compile()
