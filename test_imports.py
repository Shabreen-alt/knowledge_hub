print("Importing os, time, certifi...")
import os
import time
import certifi
print("Importing supabase...")
from supabase import create_client, Client
print("Importing dotenv...")
from dotenv import load_dotenv
print("All imports successful")

print(f"certifi.where(): {certifi.where()}")
os.environ['SSL_CERT_FILE'] = certifi.where()
print("Set SSL_CERT_FILE")
