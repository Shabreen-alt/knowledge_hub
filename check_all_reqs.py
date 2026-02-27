import sys

requirements = [
    "streamlit",
    "requests",
    "bs4",
    "supabase",
    "dotenv",
    "pandas",
    "google.generativeai"
]

print(f"Python: {sys.executable}")
missing = []
for req in requirements:
    try:
        __import__(req)
        print(f"[OK] {req} found")
    except ImportError as e:
        print(f"[MISSING] {req} MISSING: {e}")
        missing.append(req)

if missing:
    sys.exit(1)
else:
    print("All good!")
