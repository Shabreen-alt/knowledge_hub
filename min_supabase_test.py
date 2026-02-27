import supabase
print(f"Supabase version: {supabase.__version__ if hasattr(supabase, '__version__') else 'unknown'}")
from supabase import create_client
print("Import successful")
