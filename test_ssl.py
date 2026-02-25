import requests
import os
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("SUPABASE_URL")
if not url:
    print("No URL")
    exit(1)

print(f"Testing connection to {url}")
try:
    resp = requests.get(url, timeout=5)
    print(f"Status: {resp.status_code}")
    print("SSL Cert verification passed.")
except Exception as e:
    print(f"Connection failed: {e}")
