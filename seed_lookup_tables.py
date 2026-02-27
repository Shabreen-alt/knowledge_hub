"""Seed the sakhi_life_stages and sakhi_perspectives lookup tables with required data."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ Missing Supabase credentials in .env")
    exit(1)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Seed Life Stages
life_stages = [
    {"id": 1, "name": "Fertility", "description": "Trying to conceive, ovulation, fertility tracking", "sort_order": 1},
    {"id": 2, "name": "Pregnancy", "description": "Symptoms, fetal development, trimesters, labor", "sort_order": 2},
    {"id": 3, "name": "Postpartum", "description": "Care after delivery, recovery, pelvic floor", "sort_order": 3},
    {"id": 4, "name": "Newborn Care", "description": "Infant care 0-12 months, breastfeeding", "sort_order": 4},
    {"id": 5, "name": "Early Parenting", "description": "Toddlers, behavior, schools", "sort_order": 5},
]

# Seed Perspectives
perspectives = [
    {"id": 1, "name": "Medical", "description": "Clinical topics: anatomy, diseases, symptoms, treatments", "sort_order": 1},
    {"id": 2, "name": "Emotional", "description": "Feelings, relationships, sex, mood, stress, mental health", "sort_order": 2},
    {"id": 3, "name": "Nutritional", "description": "Diet, food safety, vitamins, eating for two, recipes", "sort_order": 3},
    {"id": 4, "name": "Financial", "description": "Costs, insurance, product prices, savings", "sort_order": 4},
]

print("Seeding sakhi_life_stages...")
try:
    supabase.table("sakhi_life_stages").upsert(life_stages, on_conflict="id").execute()
    print(f"  ✅ Inserted/updated {len(life_stages)} life stages")
except Exception as e:
    print(f"  ❌ Error: {e}")

print("Seeding sakhi_perspectives...")
try:
    supabase.table("sakhi_perspectives").upsert(perspectives, on_conflict="id").execute()
    print(f"  ✅ Inserted/updated {len(perspectives)} perspectives")
except Exception as e:
    print(f"  ❌ Error: {e}")

print("\n✅ Lookup tables seeded successfully!")
