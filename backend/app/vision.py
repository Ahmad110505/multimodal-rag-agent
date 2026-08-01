import os
import base64
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

def encode_image_base64(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def analyze_hardware_image(image_path: str, user_question: str = "") -> str:
    """
    Multi-Provider Multimodal Hardware Inspection:
    Supports Gemini, OpenAI (GPT-4o), Anthropic (Claude 3.5), and Groq (Llama 3.2 Vision).
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    system_prompt = (
        "You are an expert laptop hardware diagnostic technician.\n"
        "FIRST, determine if this image contains computer/laptop hardware, electronic components, diagnostic LEDs, ports, or boards.\n"
        "If the image shows a person, face, human, room, pet, or non-computer object, start your response EXACTLY with:\n"
        "[NON_HARDWARE_IMAGE: The uploaded photo appears to contain a person or non-hardware image rather than a laptop computer component.]\n\n"
        "If the image DOES contain laptop/computer hardware:\n"
        "1. Identify the device type, visible component (e.g. motherboard, battery, screen, DC jack, LED blinks, keyboard).\n"
        "2. Identify any visible damage, connector state, or light blinking patterns.\n"
        "3. Provide a concise technical diagnostic description optimized for laptop service manual search."
    )

    prompt_text = f"{system_prompt}\nUser Query Context: {user_question}" if user_question else system_prompt

    # 1. GOOGLE GEMINI PROVIDER
    if provider == "gemini" or os.getenv("GEMINI_API_KEY"):
        try:
            from google import genai
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                client = genai.Client(api_key=api_key)
                img = Image.open(image_path)
                print(f"[Vision Analysis] Processing image with Gemini Vision...")
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[img, prompt_text]
                )
                return response.text
        except Exception as e:
            print(f"[Warning] Gemini Vision error: {e}")

    # 2. OPENAI PROVIDER (GPT-4o)
    if provider == "openai" or os.getenv("OPENAI_API_KEY"):
        try:
            import httpx
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                print(f"[Vision Analysis] Processing image with OpenAI GPT-4o Vision...")
                b64_img = encode_image_base64(image_path)
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "gpt-4o",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt_text},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                            ]
                        }
                    ],
                    "max_tokens": 600
                }
                res = httpx.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=30.0)
                if res.status_code == 200:
                    return res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[Warning] OpenAI Vision error: {e}")

    # 3. ANTHROPIC PROVIDER (Claude 3.5 Sonnet)
    if provider == "anthropic" or os.getenv("ANTHROPIC_API_KEY"):
        try:
            import httpx
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if api_key:
                print(f"[Vision Analysis] Processing image with Anthropic Claude Vision...")
                b64_img = encode_image_base64(image_path)
                headers = {
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                }
                payload = {
                    "model": "claude-3-5-sonnet-20241022",
                    "max_tokens": 600,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "image/png",
                                        "data": b64_img
                                    }
                                },
                                {"type": "text", "text": prompt_text}
                            ]
                        }
                    ]
                }
                res = httpx.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers, timeout=30.0)
                if res.status_code == 200:
                    return res.json()["content"][0]["text"]
        except Exception as e:
            print(f"[Warning] Anthropic Vision error: {e}")

    # 4. GROQ PROVIDER (Llama 3.2 Vision)
    if provider == "groq" or os.getenv("GROQ_API_KEY"):
        try:
            import httpx
            api_key = os.getenv("GROQ_API_KEY")
            if api_key:
                print(f"[Vision Analysis] Processing image with Groq Llama Vision...")
                b64_img = encode_image_base64(image_path)
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "llama-3.2-11b-vision-preview",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt_text},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                            ]
                        }
                    ],
                    "max_tokens": 600
                }
                res = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=30.0)
                if res.status_code == 200:
                    return res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[Warning] Groq Vision error: {e}")

    return "Unable to perform vision analysis with current provider credentials."
