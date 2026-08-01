import os
from dotenv import load_dotenv
from PIL import Image
from google import genai

load_dotenv()

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in environment variables!")
    return genai.Client(api_key=api_key)

def analyze_hardware_image(image_path: str, user_question: str = "") -> str:
    """
    Analyzes an uploaded image of hardware (e.g. PCB, motherboard, remote, LED lights, port)
    and extracts key diagnostic characteristics to enhance RAG context retrieval.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    client = get_gemini_client()
    img = Image.open(image_path)

    system_prompt = (
        "You are an expert hardware diagnostic technician. Analyze this image carefully.\n"
        "Identify:\n"
        "1. Hardware category, device type, and specific model/version if visible.\n"
        "2. Physical controls, button labels, connectors, ICs, LED indicator states, or port layouts.\n"
        "3. Any visible physical issue, component state, light blinking pattern, or damage.\n\n"
        "Provide a concise diagnostic description optimized for technical manual search."
    )

    contents = [
        img,
        system_prompt,
        f"User Query Context: {user_question}" if user_question else "User Query Context: Hardware component inspection"
    ]

    print(f"👁️  [Vision Analysis] Processing image '{image_path}' with Gemini Vision...")
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents
    )

    return response.text
