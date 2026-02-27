import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

print(f"API Key found: {bool(api_key)}")

try:
    print("Configuring GenAI...")
    genai.configure(api_key=api_key)
    print("Listing models (simple test)...")
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"Found model: {m.name}")
            break
    print("Test successful")
except Exception as e:
    print(f"Exception: {e}")
