import os
from dotenv import load_dotenv
from supabase import create_client
import google.generativeai as genai

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
gemini_key = os.getenv("GEMINI_API_KEY")

print("--- Testing Supabase ---")
try:
    supabase = create_client(url, key)
    # Test select
    print("Testing select...")
    res = supabase.table('sakhi_knowledge_hub').select('id').limit(1).execute()
    print(f"Select OK. Data: {res.data}")
    
    # Test upsert
    print("Testing upsert...")
    row = {"slug": "test-debug", "title": "Test Debug"}
    # Try without .select()
    res = supabase.table('sakhi_knowledge_hub').upsert(row, on_conflict='slug').execute()
    print(f"Upsert OK. Data: {res.data}")
except Exception as e:
    print(f"Supabase Error: {e}")
    import traceback
    traceback.print_exc()

print("\n--- Testing Gemini Embedding ---")
try:
    genai.configure(api_key=gemini_key)
    model = "models/text-embedding-004"
    print(f"Testing embedding with {model}...")
    result = genai.embed_content(
        model=model,
        content="Hello world",
        task_type="retrieval_document"
    )
    print(f"Embedding OK. Dim: {len(result['embedding'])}")
except Exception as e:
    print(f"Gemini Error: {e}")

print("\n--- Testing Gemini Generation ---")
try:
    model = genai.GenerativeModel('gemini-2.0-flash')
    print("Testing generation...")
    response = model.generate_content("Say hi")
    print(f"Generation OK. Response: {response.text}")
except Exception as e:
    print(f"Generation Error: {e}")
