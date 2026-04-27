import os
import sys
from auto_updater import init_engine, run_single_cycle

print("Testing init_engine()...")
success = init_engine()
print(f"Result: {success}")

if not success:
    print("Init failed. Checking credentials...")
    print(f"SUPABASE_URL: {os.getenv('SUPABASE_URL')}")
    print(f"SUPABASE_KEY exists: {bool(os.getenv('SUPABASE_KEY'))}")
    print(f"GEMINI_API_KEY exists: {bool(os.getenv('GEMINI_API_KEY'))}")
else:
    print("Running a test cycle for babycenter.com...")
    stats = run_single_cycle(max_items=1, start_url="https://www.babycenter.com/pregnancy")
    print(f"Stats: {stats}")
