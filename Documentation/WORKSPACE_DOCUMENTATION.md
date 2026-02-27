# 📚 Knowledge-Hub Automation — Complete Workspace Documentation

> **Version**: 2.0 (Level-5 Autonomous) | **Last Updated**: 2026-02-26
> **Repo**: `Knowledge-hub_Automation`
> **Purpose**: A self-evolving, quota-resilient system that scrapes, reviews, deduplicates, and graphs health knowledge for the **Sakhi Health** platform.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture & Data Flow](#2-architecture--data-flow)
3. [Folder Structure (Every File Explained)](#3-folder-structure-every-file-explained)
4. [Database Schema (Supabase)](#4-database-schema-supabase)
5. [Core Pipeline — Step by Step](#5-core-pipeline--step-by-step)
6. [Configuration & Environment Variables](#6-configuration--environment-variables)
7. [How to Run (All Methods)](#7-how-to-run-all-methods)
8. [Dependencies](#8-dependencies)
9. [Debug & Test Utilities](#9-debug--test-utilities)
10. [Known Issues & Limitations](#10-known-issues--limitations)
11. [Level-5 Autonomous Features (New)](#11-level-5-autonomous-features)

---

## 1. Project Overview

### What Does This Do?

This workspace is a **complete content automation pipeline** that:

1. **Crawls** a target health website (default: `babycenter.com/pregnancy`)
2. **Extracts** clean article content (title, body text) from HTML
3. **Transforms** content using **Google Gemini AI** — paraphrases, re-brands (removes "BabyCenter", replaces with "Sakhi Health"), and structures it
4. **Translates** all content into **Telugu** (तెలుగు) for bilingual support
5. **Classifies** each article by **Life Stage** (Fertility → Early Parenting) and **Perspective** (Medical, Emotional, Nutritional, Financial)
6. **Stores** everything in a **Supabase PostgreSQL** database (`sakhi_knowledge_hub` table)
7. **Deduplicates** automatically using `upsert` on unique `slug` keys

### Who Is This For?

The **Sakhi Health** platform — a pregnancy and maternal health portal that needs a knowledge base populated with medically accurate, paraphrased, and translated health content.

---

## 2. Architecture & Data Flow

### High-Level Pipeline

```
┌─────────────────┐     ┌──────────────────┐     ┌────────────────────┐     ┌──────────────┐
│  Target Website  │────▶│  Hierarchical    │────▶│  AI Processor      │────▶│  Supabase DB │
│  (BabyCenter)    │     │  Crawler         │     │  (Gemini + Google  │     │  sakhi_       │
│                  │     │  (BeautifulSoup) │     │   Translate)       │     │  knowledge_  │
│                  │     │                  │     │                    │     │  hub         │
└─────────────────┘     └──────────────────┘     └────────────────────┘     └──────────────┘
                              │                          │
                              │  Discovers links         │  Paraphrases (EN)
                              │  Extracts text           │  Translates (TE)
                              │  Filters junk            │  Classifies (LS/PS)
                              │  Removes branding        │  Cleans branding
```

### Detailed Data Flow

```
1. START → Read .env (TARGET_URL, credentials)
       │
2. CRAWL → HierarchicalCrawler.discover_hierarchy()
       │    ├── BFS traversal of website
       │    ├── Priority: "See All" / "Trimester" / "Week" links → FRONT of queue
       │    ├── Standard article links → BACK of queue
       │    └── Filter: Stay within /pregnancy, /getting-pregnant, /baby, etc.
       │
3. EXTRACT → HierarchicalCrawler.extract_content()
       │    ├── Find article body (<div class="article-body">, <article>, <main>)
       │    ├── Remove junk: ads, sidebars, social buttons, citations, TOC
       │    ├── Strip external links (keep text, remove <a> tags)
       │    ├── Replace "BabyCenter" → "Sakhi Health"
       │    └── Skip if content < 200 characters (it's a menu page, not an article)
       │
4. TRANSFORM → ContentTransformer.transform_content()
       │    ├── PRIMARY: Send to Gemini 2.0 Flash with detailed prompt
       │    │     ├── Task 0: Remove all source branding
       │    │     ├── Task 1: Full paraphrase (same length, markdown formatted)
       │    │     ├── Task 2: Generate 2-3 sentence summary
       │    │     ├── Task 3: Translate to Telugu
       │    │     └── Task 4: Classify → life_stage_id + perspective_id
       │    │
       │    └── FALLBACK (if Gemini fails/rate-limited):
       │          ├── Use Google Translate API for Telugu translation
       │          ├── Summary = first 300 characters
       │          └── No paraphrasing (original text with branding cleanup only)
       │
5. CLASSIFY → Heuristic fallback classification (if AI doesn't return IDs)
       │    ├── Title keyword scan for perspective_id:
       │    │     sex/mood/feeling → Emotional (2)
       │    │     diet/food/vitamin → Nutritional (3)
       │    │     cost/money/budget → Financial (4)
       │    │     else → Medical (1)
       │    └── Title keyword scan for life_stage_id:
       │          ovulation/fertility → Fertility (1)
       │          pregnancy/trimester → Pregnancy (2)
       │          postpartum → Postpartum (3)
       │          newborn/breastfeeding → Newborn Care (4)
       │          toddler → Early Parenting (5)
       │
6. SAVE → Supabase upsert to sakhi_knowledge_hub (conflict on 'slug')
       │    └── Fields: slug, title, summary, content, title_te, summary_te,
       │               content_te, life_stage_id, perspective_id, author_name,
       │               updated_at
       │
7. REPEAT → Next URL in queue (with 0.5–1s polite delay between requests)
```

---

## 3. Folder Structure (Every File Explained)

### 📁 Root Directory

```
Knowledge-hub_Automation/
│
├── .env                          # Environment variables (credentials, config)
├── .gitignore                    # Git ignore rules
├── requirements.txt              # Python dependencies
│
├── ─── CORE PIPELINE & AGENTS ─────────────────────────────────────
│
├── hierarchical_crawler.py       # Web crawler engine (BFS, content extraction)
├── ai_processor.py               # AI transformation (Gemini + Google Translate fallback)
├── bulk_sync.py                  # Quick sitemap-based bulk scrape
├── auto_updater.py               # Main Supervisor Agent (Loops, Quota Logic, State)
│
├── ─── LEVEL-5 AGENTS ─────────────────────────────────────────────
│
├── ai_reviewer.py               # Qualtiy Reviewer (Scores 0-100, Medical Risk Flagging)
├── semantic_guard.py             # Semantic Deduplicator (Embeddings, Vector Similarity)
├── gap_detector.py               # Intelligence Layer (Finds missing topics in DB)
├── source_router.py              # Routing Agent (Finds external sources for gaps)
├── knowledge_graph.py            # Graph Builder (Extracts Symptoms, Relations)
├── supervisor.py                 # System Monitor (Health checks and state control)
│
├── ─── UI & VERIFICATION ─────────────────────────────────────────
│
├── scraper_app.py                # Full-featured Streamlit UI for harvesting
├── dashboard.py                  # Simplified Streamlit dashboard
├── seed_lookup_tables.py         # Seeds life_stages & perspectives
├── verify_content.py             # Queries and displays saved articles
│
├── ─── SQL SCHEMAS ──────────────────────────────────────────────
│
├── setup.sql                     # Complete database setup (all 3 tables)
├── active_schema.sql             # Current production schema (reference)
├── fix_schema.sql                # Migration script to add missing columns
│
├── ─── DEBUG SCRIPTS ────────────────────────────────────────────
│
├── debug_scraper.py              # End-to-end scraper debugging
├── debug_insert.py               # Test basic Supabase insert
├── debug_upsert.py               # Test Supabase upsert with verification
├── debug_schema_minimal.py       # Test minimal payload insert
├── debug_ssl_fix.py              # Test SSL certificate fix for Supabase
│
├── ─── TEST & VERIFY SCRIPTS ───────────────────────────────────
│
├── test_crawler_logic.py         # Test crawler discovery (limited to 3 items)
├── test_deps.py                  # Check if all imports work
├── test_ssl.py                   # Test SSL connectivity
├── check_all_reqs.py             # Verify all required packages are installed
├── verify_column.py              # Check if 'url' column exists in DB
├── verify_logic.py               # Test content extraction depth
│
├── ─── BATCH FILES (Windows) ───────────────────────────────────
│
├── Run_App.bat                   # Double-click to launch scraper_app.py
├── Run_Background_Update.bat     # Double-click to run auto_updater.py
├── Push_To_Github.bat            # One-click git push to GitHub
├── update_desktop.bat            # Copy project to Desktop/BabyAuto
│
├── ─── DOCUMENTATION ───────────────────────────────────────────
│
├── AUTOMATION_LOGIC.md           # How the crawler brain works
├── PROMPT_FOR_AI_STUDIO.md       # Original AI Studio prompt for this project
├── Documentation/
│   ├── index.html                # HTML documentation homepage
│   ├── 1_Project_Requirements.html
│   ├── 2_Development_Journey.html
│   └── 3_Building_and_Running.html
│
└── __pycache__/                  # Python bytecode cache (auto-generated)
```

---

### File-by-File Breakdown

#### 🔵 `hierarchical_crawler.py` — The Crawler Engine

| Aspect | Detail |
|---|---|
| **Class** | `HierarchicalCrawler` |
| **Strategy** | Breadth-First Search (BFS) with priority queueing |
| **URL Filtering** | Must be on `www.babycenter.com`, no videos, no login/signup pages |
| **Section Filtering** | Only crawls `/pregnancy`, `/getting-pregnant`, `/baby`, `/parenting`, `/newborn` |
| **Content Extraction** | Searches for `<div class="article-body">`, `<article>`, `<div class="content">`, `<main>` |
| **Junk Removal** | Removes: scripts, styles, iframes, ads, social buttons, sidebars, TOC, citations, author bios |
| **Link Cleaning** | Strips all hyperlinks from article body (keeps text, removes `<a>` tags) |
| **Minimum Content** | Skips pages with < 200 characters of clean text |
| **Polite Delay** | 0.5 seconds between page fetches |

#### 🟣 `ai_processor.py` — The AI Brain

| Aspect | Detail |
|---|---|
| **Class** | `ContentTransformer` |
| **AI Model** | Google Gemini 2.0 Flash (was `gemini-pro`, updated due to deprecation) |
| **Fallback** | `deep_translator` (Google Translate API) when Gemini fails/rate-limited |
| **Output Format** | JSON with: `title_en`, `summary_en`, `content_en`, `title_te`, `summary_te`, `content_te`, `life_stage_id`, `perspective_id` |
| **Branding Cleanup** | `nuclear_clean()` — replaces "BabyCenter" → "Sakhi Health", strips URLs |
| **Safety Settings** | All harm categories set to `BLOCK_ONLY_HIGH` to avoid blocking health content |
| **Content Minimum** | Skips content < 50 characters |

#### 🟢 `bulk_sync.py` — Phase 1: Quick Sitemap Scrape

| Aspect | Detail |
|---|---|
| **Purpose** | Fast initial population of database using sitemap discovery |
| **Library** | `trafilatura` — discovers URLs via sitemap, extracts article text |
| **Table** | Writes to `articles` table (basic: source_url, title, author, full_body_text, published_at) |
| **Dedup Key** | `source_url` (unique) |
| **No AI** | This phase does NOT use Gemini or translation — raw content only |
| **Ignore Patterns** | Skips URLs matching patterns in `IGNORE_PATTERNS` env var |

#### 🟠 `auto_updater.py` — Phase 2: Deep AI Harvest

| Aspect | Detail |
|---|---|
| **Purpose** | AI-powered content processing with translation and classification |
| **Table** | Writes to `sakhi_knowledge_hub` table (full schema with Telugu translations) |
| **Modes** | `--once` (single cycle, max 20 items) or continuous (200 items/cycle, 30 min sleep) |
| **PID Tracking** | Creates `.automation_pid` file for process management |
| **Logging** | Writes to `automation.log` and stdout |
| **Dedup Key** | `slug` (derived from URL path) |

#### 🔴 `dashboard.py` — Simplified Controller

| Aspect | Detail |
|---|---|
| **Framework** | Streamlit |
| **Tab 1: Configuration** | Form to edit `.env` variables (TARGET_URL, SUPABASE_URL, SUPABASE_KEY, GEMINI_API_KEY, IGNORE_PATTERNS) |
| **Tab 2: Control Panel** | "Run Bulk Sync" button (runs `bulk_sync.py`) + "Start Auto Updater" button (runs `auto_updater.py --once`) |
| **Tab 3: Database Setup** | Displays `setup.sql` content for copy-paste into Supabase SQL Editor |
| **Encoding Fix** | Uses `encoding="utf-8"` + `PYTHONIOENCODING=utf-8` in subprocess to handle emoji on Windows |

#### 🟡 `scraper_app.py` — Full-Featured Harvest UI

| Aspect | Detail |
|---|---|
| **Framework** | Streamlit |
| **Features** | Real-time progress (current URL, breadcrumb trail, articles saved count), live log console, Start/Stop buttons, Background Agent management |
| **Inline Processing** | Runs the crawler + AI transformer directly in the Streamlit process (not subprocess) |
| **Session State** | Tracks `is_scraping`, `logs`, `stats` across Streamlit reruns |
| **Sidebar** | Settings for Entry Hub URL, Supabase URL, Supabase Key + Save Config button |

#### 🛠️ `seed_lookup_tables.py` — Database Seeder

| Purpose | Populates the two lookup tables required by foreign key constraints |
|---|---|
| **`sakhi_life_stages`** | 5 rows: Fertility, Pregnancy, Postpartum, Newborn Care, Early Parenting |
| **`sakhi_perspectives`** | 4 rows: Medical, Emotional, Nutritional, Financial |
| **Method** | `upsert` on `id` — safe to run multiple times |

---

## 4. Database Schema (Supabase)

### Entity Relationship

```
┌─────────────────────┐      ┌─────────────────────────────┐      ┌──────────────────────┐
│ sakhi_life_stages    │      │ sakhi_knowledge_hub          │      │ sakhi_perspectives   │
├─────────────────────┤      ├─────────────────────────────┤      ├──────────────────────┤
│ id (PK, serial)     │◀────▶│ id (PK, serial)              │◀────▶│ id (PK, serial)      │
│ name (text)         │  FK  │ slug (unique, text)           │  FK  │ name (text)          │
│ description (text)  │      │ title (text, NOT NULL)        │      │ description (text)   │
│ sort_order (int)    │      │ summary (text)                │      │ sort_order (int)     │
└─────────────────────┘      │ content (text, NOT NULL)      │      └──────────────────────┘
                             │ life_stage_id (FK → stages)   │
                             │ perspective_id (FK → persp.)  │
                             │ author_name (text)            │
                             │ read_time_minutes (int, def=5)│
                             │ is_featured (bool, def=false) │
                             │ published_at (timestamp)      │
                             │ updated_at (timestamp)        │
                             │ title_te (text)               │
                             │ summary_te (text)             │
                             │ content_te (text)             │
                             │ url (text, unique)            │
                             └─────────────────────────────┘
```

### Lookup Table Values

**`sakhi_life_stages`**

| ID | Name | Description |
|----|------|-------------|
| 1 | Fertility | Trying to conceive, ovulation, fertility tracking |
| 2 | Pregnancy | Symptoms, fetal development, trimesters, labor |
| 3 | Postpartum | Care after delivery, recovery, pelvic floor |
| 4 | Newborn Care | Infant care 0-12 months, breastfeeding |
| 5 | Early Parenting | Toddlers, behavior, schools |

**`sakhi_perspectives`**

| ID | Name | Description |
|----|------|-------------|
| 1 | Medical | Anatomy, diseases, symptoms, treatments |
| 2 | Emotional | Feelings, relationships, mood, mental health |
| 3 | Nutritional | Diet, food safety, vitamins, recipes |
| 4 | Financial | Costs, insurance, products, savings |

### Legacy Table

There is also an `articles` table used only by `bulk_sync.py` for Phase 1 raw scraping:

| Column | Type | Notes |
|--------|------|-------|
| source_url | text, UNIQUE | Primary dedup key |
| title | text | |
| author | text | |
| full_body_text | text | |
| published_at | timestamp | |

---

## 5. Core Pipeline — Step by Step

### Phase 1: Bulk Sync (Quick Population)

```
Command:  py bulk_sync.py
Purpose:  Fast initial scrape using sitemap discovery
Output:   Raw articles → "articles" table
AI Used:  ❌ None
```

1. Reads `TARGET_URL` from `.env`
2. Uses `trafilatura.sitemaps.sitemap_search()` to discover all URLs from the site's sitemap
3. Downloads each URL, extracts text using `trafilatura.extract()`
4. Saves raw `{source_url, title, author, full_body_text, published_at}` to `articles` table
5. Skips URLs matching `IGNORE_PATTERNS` (e.g., `/baby-names`, `/shop`)

### Phase 2: Deep AI Harvest (Quality Content)

```
Command:  py auto_updater.py --once       (single cycle, 20 items max)
          py auto_updater.py              (continuous, 200 items/cycle, loops every 30 min)
Output:   AI-processed articles → "sakhi_knowledge_hub" table
AI Used:  ✅ Gemini 2.0 Flash + Google Translate fallback
```

1. Initializes `HierarchicalCrawler` + `ContentTransformer`
2. Crawler performs BFS from `TARGET_URL`, yielding `(url, type, breadcrumb_path)` tuples
3. For each `potential_article`:
   - Extract clean content via `extract_content()`
   - Run through `ContentTransformer.transform_content()`:
     - **Success**: Returns paraphrased EN text + Telugu translations + classification IDs
     - **Fallback**: Returns original cleaned text + Google-translated Telugu + heuristic classification
4. Build `db_row` with slug, title, summary, content (EN + TE), metadata
5. Upsert into `sakhi_knowledge_hub` on `slug` conflict

---

## 6. Configuration & Environment Variables

### `.env` File

```
TARGET_URL=https://www.babycenter.com/pregnancy
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
GEMINI_API_KEY=your-gemini-api-key
IGNORE_PATTERNS=/baby-names, /shop, /forum
```

| Variable | Required | Used By | Description |
|----------|----------|---------|-------------|
| `TARGET_URL` | ✅ | All scripts | Starting URL for web crawling |
| `SUPABASE_URL` | ✅ | All scripts | Supabase project REST API URL |
| `SUPABASE_KEY` | ✅ | All scripts | Supabase service role key (full access) |
| `GEMINI_API_KEY` | ✅ for AI mode | auto_updater, scraper_app | Google Gemini API key |
| `IGNORE_PATTERNS` | ❌ optional | bulk_sync | Comma-separated URL path patterns to skip |

---

## 7. How to Run (All Methods)

### Method 1: Dashboard (Recommended)

```bash
py -m streamlit run dashboard.py
```
Open `http://localhost:8501` → Use the **Control Panel** tab to trigger operations.

### Method 2: Command Line

```bash
# Phase 1: Bulk sitemap scrape
py bulk_sync.py

# Phase 2: Single AI harvest cycle (20 articles)
py auto_updater.py --once

# Phase 2: Continuous AI harvest (200/cycle, repeats every 30 min)
py auto_updater.py

# Seed lookup tables (run once)
py seed_lookup_tables.py

# Verify saved content
py verify_content.py
```

### Method 3: Batch Files (Double-Click)

| File | Action |
|------|--------|
| `Run_App.bat` | Launches `scraper_app.py` (full-featured Streamlit UI) |
| `Run_Background_Update.bat` | Runs `auto_updater.py` in continuous mode |
| `Push_To_Github.bat` | Initializes git, commits, and pushes to GitHub |
| `update_desktop.bat` | Copies project to `Desktop/BabyAuto` using `robocopy` |

### Method 4: Full Scraper UI

```bash
py -m streamlit run scraper_app.py
```
Real-time harvest with live logs, breadcrumb trails, and article count.

---

## 8. Dependencies

### `requirements.txt`

| Package | Version | Purpose |
|---------|---------|---------|
| `streamlit` | latest | Dashboard & scraper UI framework |
| `requests` | latest | HTTP requests for web crawling |
| `beautifulsoup4` | latest | HTML parsing and content extraction |
| `supabase` | latest | Supabase Python client (PostgreSQL) |
| `python-dotenv` | latest | Load `.env` file into environment variables |
| `pandas` | latest | Data processing (used by Streamlit internally) |
| `google-generativeai` | latest | Google Gemini AI for content transformation |
| `deep-translator` | latest | Google Translate API for Telugu translation |
| `trafilatura` | latest | Sitemap discovery and text extraction (bulk_sync) |
| `certifi` | latest | SSL certificate bundle (fixes Windows SSL errors) |

### Install Command

```bash
pip install -r requirements.txt
```

---

## 9. Debug & Test Utilities

These scripts were created during development to isolate and diagnose specific issues:

| Script | Purpose | What It Tests |
|--------|---------|---------------|
| `debug_scraper.py` | End-to-end scraper test | Full pipeline: crawl → extract → transform → insert |
| `debug_insert.py` | Database write test | Inserts a dummy row into `sakhi_knowledge_hub` |
| `debug_upsert.py` | Upsert logic test | Tests upsert on `slug` conflict + verification query |
| `debug_schema_minimal.py` | Minimal payload test | Tests insert with only required fields (slug, title, content) |
| `debug_ssl_fix.py` | SSL certificate test | Validates `certifi` SSL fix resolves Windows certificate errors |
| `test_crawler_logic.py` | Crawler discovery test | Runs crawler for 3 items to verify link discovery + extraction |
| `test_deps.py` | Dependency check | Verifies all Python imports work |
| `test_ssl.py` | SSL connectivity test | Tests HTTPS connectivity |
| `check_all_reqs.py` | Package verification | Checks that all required packages are importable |
| `verify_column.py` | Schema validation | Verifies `url` column exists in `sakhi_knowledge_hub` |
| `verify_logic.py` | Extraction depth test | Tests content extraction on a specific BabyCenter article |
| `verify_content.py` | Database content check | Queries and displays all articles in `sakhi_knowledge_hub` |

---

## 10. Known Issues & Limitations

### Current Issues

| Issue | Severity | Workaround |
|-------|----------|------------|
| Gemini API free-tier rate limit (429) | Medium | Falls back to offline Google Translate; upgrade API plan for AI paraphrasing |
| `google.generativeai` package deprecated | Low | Warning only; migrate to `google.genai` package in the future |
| Windows `charmap` codec error | Fixed ✅ | Added `encoding="utf-8"` to subprocess in `dashboard.py` |
| Foreign key constraint errors | Fixed ✅ | Created `seed_lookup_tables.py` to populate lookup tables |
| `gemini-pro` model removed | Fixed ✅ | Updated to `gemini-2.0-flash` in `ai_processor.py` |

### Design Limitations

| Limitation | Detail |
|------------|--------|
| **Site-specific heuristics** | Crawler is tuned for BabyCenter's HTML structure; different sites may need different selectors |
| **No JavaScript rendering** | Uses `requests` + `BeautifulSoup` — cannot handle JS-rendered SPAs |
| **Telugu only** | Translation is hardcoded to Telugu (`te`); extending to other languages requires code changes |
| **No incremental updates** | Crawler always starts from the root URL; no tracking of "last crawled" state |
| **Single-threaded** | All crawling is sequential; no parallel/async fetching |

---

---
10. Known Issues & Limitations
...
---

## 11. Level-5 Autonomous Features

The 2026-02-26 update transformed the system from a "Crawler" into a **Self-Evolving Knowledge Agent**.

### 🧠 Intelligence Layer
- **Gap Detector (`gap_detector.py`)**: Periodically scans the `sakhi_knowledge_hub` table and compares your titles against medical "Must-Have" lists. It identifies what's missing (e.g., "Preeclampsia symptoms").
- **Source Router (`source_router.py`)**: Uses AI to search for the best external sources to fill identified gaps, then guides the crawler to those URLs.

### 🔬 Quality & Science Layer
- **AI Reviewer (`ai_reviewer.py`)**: Every article is graded on a scale of 0-100. It checks for "Medical Hallucinations" and "High Risk" language.
- **Semantic Guard (`semantic_guard.py`)**: Uses Gemini Embeddings (`embedding-001`) to prevent duplication. It won't save an article if it already has a "conceptually identical" one in the DB.
- **Knowledge Graph (`knowledge_graph.py`)**: Automatically breaks down articles into entities (Folic Acid, Labor) and relationships (Supports, Causes) to power advanced search in the future.

### 🦾 Quota Resilience (The "Safe Mode")
- **Fast-Fail Logic**: If Gemini hits a rate limit (429), the system doesn't stop. It instantly switches to a **High-Quality Offline Fallback** (Direct translation + nuclear brand cleaning).
- **Indentation & State Management**: Fixed deep logic bugs to ensure articles are processed and saved **immediately** after discovery, preventing data loss if the script is interrupted.

---

*Document generated by Antigravity — 2026-02-26*
