import os
from typing import TypedDict, Optional, List, Dict, Any
from dotenv import load_dotenv

from langgraph.graph import StateGraph, END, START
from google import genai

from backend.app.vision import analyze_hardware_image
from backend.app.retriever import hybrid_retrieve

load_dotenv()

# --- 1. AGENT STATE SCHEMA ---
class AgentState(TypedDict):
    user_query: str
    image_path: Optional[str]
    extracted_visual_info: str
    retrieved_context: List[Dict[str, Any]]
    final_answer: str

# --- 2. GRAPH NODES ---

def vision_node(state: AgentState) -> Dict[str, Any]:
    """Extracts diagnostic visual information from an uploaded hardware image."""
    image_path = state.get("image_path")
    if not image_path or not os.path.exists(image_path):
        return {"extracted_visual_info": ""}

    print(f"\n👁️  [Node: Vision Analysis] Processing '{image_path}'...")
    try:
        visual_summary = analyze_hardware_image(image_path, state.get("user_query", ""))
        print(f"   Visual insights preview: {visual_summary[:120]}...")
        return {"extracted_visual_info": visual_summary}
    except Exception as e:
        print(f"⚠️ Vision analysis error: {e}")
        return {"extracted_visual_info": f"Image processing failed: {str(e)}"}

def retriever_node(state: AgentState) -> Dict[str, Any]:
    """Executes hybrid Qdrant search combining text query + visual insights."""
    print("\n🔍 [Node: Hybrid Retriever] Searching Qdrant Cloud...")

    # Combine text query with vision details for enhanced search
    search_query = state["user_query"]
    if state.get("extracted_visual_info"):
        search_query += f" {state['extracted_visual_info']}"

    try:
        retrieved_chunks = hybrid_retrieve(search_query, top_k=4)
        print(f"   Retrieved {len(retrieved_chunks)} manual context passages.")
        return {"retrieved_context": retrieved_chunks}
    except Exception as e:
        print(f"⚠️ Retrieval error: {e}")
        return {"retrieved_context": []}

def generator_node(state: AgentState) -> Dict[str, Any]:
    """Synthesizes context, vision insights, and user query into a detailed technician answer."""
    print("\n🤖 [Node: Diagnostic Generator] Constructing support response...")

    context_snippets = []
    for c in state.get("retrieved_context", []):
        doc_name = c.get("product", c.get("document", "Manual"))
        page = c.get("page_number", 1)
        sec = c.get("section", "General")
        snippet = c.get("content", "")
        context_snippets.append(f"[{doc_name} | Page {page} | Section: {sec}]\n{snippet}")

    context_str = "\n\n".join(context_snippets) if context_snippets else "No specific context retrieved."
    visual_str = state.get("extracted_visual_info", "No hardware photo uploaded.")

    system_prompt = f"""You are an expert Multimodal Hardware Diagnostics & Support Technician AI.
Help the user troubleshoot their hardware issue accurately using the retrieved documentation context and image analysis.

=== RETRIEVED TECHNICAL MANUAL CONTEXT ===
{context_str}

=== VISUAL IMAGE ANALYSIS ===
{visual_str}

=== USER HARDWARE INQUIRY ===
{state['user_query']}

INSTRUCTIONS:
1. Provide a clear, structured, step-by-step diagnostic guide.
2. Explicitly cite the manual title, section, or page number where appropriate.
3. If an image was provided, incorporate visual findings (LED indicators, ports, component models) into your diagnosis.
4. Format your response cleanly using Markdown (use bolding, bullet points, and code blocks for commands or beep/LED codes)."""

    try:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Missing GEMINI_API_KEY")

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=system_prompt
        )
        return {"final_answer": response.text}
    except Exception as e:
        print(f"⚠️ Generation error: {e}")
        return {"final_answer": f"Error generating answer: {str(e)}"}

# --- 3. CONDITIONAL ROUTING & GRAPH COMPOSITION ---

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
