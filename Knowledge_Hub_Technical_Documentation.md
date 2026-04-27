# Sakhi Health Knowledge Hub: Technical Documentation

This document provides a verified breakdown of the autonomous medical knowledge pipeline developed for Sakhi Health.

## 1. System Overview
The Knowledge Hub is an autonomous "Collect-and-Transform" engine. It scans trusted medical authorities, extracts raw data, transforms it using Gemini AI, and delivers bilingual medical insights to a Supabase database.

---

## 2. Core Components (Codebase Verification)

### A. The Orchestrator (`auto_updater.py`)
- **Role**: The "Heart" of the system. It manages the execution loop and coordinates all other scripts.
- **Logic**:
    - Runs in "Continuous Mode" (every 30 mins) or "Single Cycle" (`--once`).
    - Implements **Multi-Site Discovery**: Automatically iterates through WHO, NHS, UNICEF, Mayo Clinic, and BabyCenter.
    - Manages **Deduplication**: Uses the `url` column as a unique constraint to prevent duplicate articles.

### B. The Brain (`ai_processor.py`)
- **Role**: Handles content transformation and translation.
- **Key Feature: API Key Rotation**: 
    - Implements `APIKeyManager` which supports a comma-separated list of keys (`GEMINI_API_KEYS`).
    - **Auto-Failover**: If a key hits its quota (Error 429), the system rotates to the next key without stopping.
- **Transformation Logic**:
    - Converts complex medical jargon into 6th-grade level English.
    - Generates **Colloquial Telugu** (spoken-style) with bilingual terms in parentheses.
    - Automatically generates a 4-6 line actionable summary.

### C. The Discovery Engine (`hierarchical_crawler.py`)
- **Role**: Navigates websites and extracts clean text.
- **Safety Filters (Media & Noise)**:
    - **Blacklist**: Automatically skips legal pages, privacy policies, and help centers.
    - **Media Purge**: Strictly deletes all `<img>`, `<video>`, `<iframe>`, and `<audio>` tags.
    - **Content Guard**: Minimum threshold of **800 characters** to ensure no "empty" or "thin" articles are saved.

### D. The Topic Manager (`gap_detector.py` & `source_router.py`)
- **Gap Detection**: Analyzes current database coverage and identifies missing clinical topics.
- **Intelligent Routing**: Uses AI to decide which trusted source is best for a specific topic (e.g., routing clinical policy to WHO and parenting to UNICEF).

---

## 3. Database Architecture (Supabase)

### Table: `sakhi_knowledge_hub`
| Column | Description |
| :--- | :--- |
| `id` | Unique Identifier (Serial) |
| `slug` | URL-friendly title |
| `title` / `title_te` | English and Telugu Article Titles |
| `summary` / `summary_te` | 4-8 line concise summaries |
| `content` / `content_te` | Full, cleaned medical text (Bilingual) |
| `url` | **Unique Constraint**: The source link (Prevents Duplicates) |
| `life_stage_id` | Categorization (1:Fertility, 2:Pregnancy, 3:Postpartum, etc.) |
| `updated_at` | Timestamp of last AI sync |

---

## 4. Operational Procedures

### Starting the System
Run the main automation loop:
```powershell
python auto_updater.py
```

### Forcing a Fresh Fetch
If articles were deleted or a fresh start is needed:
1. Run `python reset_crawler.py` (Clears the memory).
2. Run `python auto_updater.py --once` (Starts a new cycle immediately).

### Monitoring Performance
Check the `automation.log` for real-time status:
- `[SUCCESS]`: Article saved to database.
- `🔄 Rotating`: System switched to a backup API key.
- `Skipped`: Content was too thin or a duplicate.

---

## 5. Security & Compliance
- **Strict Domain Lock**: The system is hard-coded to ONLY fetch from specified trusted medical domains.
- **Service Role Security**: Uses Supabase Service Role keys for secure, authenticated database writing.
- **Bilingual Accuracy**: Uses Gemini 2.0 Flash for medical-grade translation accuracy.
