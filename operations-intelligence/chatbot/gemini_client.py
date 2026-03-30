from google import genai
from google.genai import types

from config import GOOGLE_API_KEY, GEMINI_MODEL


def initialize_gemini_client():
    client = genai.Client(api_key=GOOGLE_API_KEY)
    return client


def send_message_to_gemini(client_instance, prompt_text: str) -> str:
    response = client_instance.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt_text,
        config=types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=4096,
        ),
    )
    return response.text
