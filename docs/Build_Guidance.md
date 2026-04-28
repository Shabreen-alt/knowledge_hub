# 🏗️ Sakhi Health: Build Guidance & Deployment Manual

This document provides technical instructions for deploying, maintaining, and scaling the autonomous Knowledge Hub ingestion engine.

---

## 🛠️ 1. Environment & Dependencies

### Prerequisites
- **Python 3.10+**
- **Supabase Account**: With a `sakhi_knowledge_hub` table.
- **Gemini API Key**: From Google AI Studio.

### Core Configuration (`.env`)
Ensure your environment file contains the following critical variables:
```bash
SUPABASE_URL=your_project_url
SUPABASE_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key # Critical for background writes
GEMINI_API_KEY=your_api_key
TRUSTED_SITES=babycenter.com,who.int,unicef.org,nhs.uk,mayoclinic.org
```

---

## 🚀 2. Deployment Architecture

### The "Zero-Touch" Workflow
The system is designed to run in three layers:
1.  **Orchestrator (`auto_updater.py`)**: The master script that manages the crawling loop and AI transformation.
2.  **Silent Wrapper (`Silent_Start.vbs` + `Run_Agent_Silent.bat`)**: Prevents any pop-ups or console windows from appearing while the agent works.
3.  **Scheduled Task**: Windows Task Scheduler triggers the VBS script every 15 days.

### Activation Command (One-time setup)
To register the background service, run this in PowerShell (Admin):
```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force; .\Enable_Auto_Startup.ps1
```

---

## 📂 3. Maintenance & Log Monitoring

### Critical Files
- **`harvest.log`**: Check this file to see real-time activity. Look for `[SUCCESS]` or `[ERROR]` tags.
- **`pid.lock`**: The system uses this file to ensure only one agent runs at a time. If the system crashes, delete this file to restart.
- **`process_manual_input.py`**: Use this for one-off article transformations.

### Error Handling
- **429 (Quota Limit)**: The system automatically falls back to Gemini 1.5 Flash. No manual action is needed.
- **Database Connection**: If Supabase times out, the agent will retry up to 3 times before moving to the next article.

---

## 📈 4. Scaling for High Volume

### Batch Sizing
The current `max_items=200` is optimized for a 15-day cycle. 
- To fetch more, edit line 336 in `auto_updater.py`.
- **Note**: Increasing this significantly may require a paid Gemini API tier.

### Database Performance
- Ensure you have an index on the `slug` column in Supabase for fast upserts.
- The `is_featured` column can be used to manually highlight top-tier articles in your UI.

---

**Version**: 1.0 (April 24, 2026)
**Technical Lead**: Antigravity AI
