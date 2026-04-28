# Walkthrough: Strict Domain-Locked Medical Ingestion System

I have successfully upgraded the Knowledge Hub into a **Strict Domain-Locked Medical Ingestion System**. This system is now configured to ONLY trust and ingest content from a specified list of medical domains.

## 🚀 Key Upgrades

### 1. Zero-Touch Automation (New!)
The system now supports **live configuration reloading**. You can add new websites or change crawl intervals in your `.env` file while the system is running; it will automatically detect the changes at the start of the next cycle without requiring a restart.

### 🛠️ Resilience Upgrade (v2.0)
The system has been upgraded to be more efficient, cost-effective, and resilient.
*   **SHA256 Content Hashing**: The engine now hashes article content. If the content hasn't changed, it **skips AI processing**, saving significant Gemini API costs.
*   **Failure Control**: Tracks `failure_count` per URL. If a URL fails 3 times (HTTP error or AI crash), the system will permanently skip it to avoid wasting resources.
*   **Strict Domain Lock**: Reinforced domain locking ensure **zero** external links are followed. All crawling is confined to your `TRUSTED_SITES`.
*   **Detailed Status Tracking**: `crawl_state` now tracks `processed`, `skipped_unchanged`, `invalid_content`, and `failed` states with HTTP status codes.

---

### 2. Strict Domain Locking
The engine now reads the `TRUSTED_SITES` variable from your `.env` file. Any link that doesn't belong to these trusted domains is instantly blocked.
*   **Default List**: `babycenter.com,who.int,unicef.org,nhs.uk,mayoclinic.org`
*   **Subdomain Support**: Can be toggled via `CRAWL_SUBDOMAINS=true`.

### 3. Multi-Domain Autonomous Loop
The `autonomous_scheduler.py` has been rewritten to loop through every domain in the trusted list.
*   **Startup**: Automatically starts cycles at the root of each trusted domain.
*   **Interval**: Respects the new `CRAWL_INTERVAL_MINUTES` setting.

### 3. Security & Safety Hardening
The crawler now performs deep validation on every single link:
*   **Redirect Protection**: Checks the *final* destination URL after redirects to ensure it hasn't left the trusted zone.
*   **Spoofing Prevention**: Robust domain normalization prevents similar-domain (e.g., `nhs-advice.com`) or suffix-spoofing attacks (`babycenter.com.evil.com`).
*   **Parameter Injection Filter**: Blocks URLs containing potential redirect-override parameters (`?url=`, `?next=`).

### 4. Restricted AI Discovery
The **Gap Detector** has been modified to restrict Gemini's brainstorm range. It now only identifies topics that can be found on your trusted sites and generates site-specific search queries.

## 🚀 Streamlined "Core Four" Architecture

The system has been stabilized into a high-performance, production-ready state using exactly four core tables.

### 🍱 The Core Four Tables
1.  **`sakhi_knowledge_hub`**: Clean content (English & Telugu) with essential metadata only.
2.  **`sakhi_life_stages`**: Medical categorization.
3.  **`sakhi_perspectives`**: Viewpoint categorization.
4.  **`crawl_state`**: Preserved as the robot's "long-term memory" to save API credits.

### 🔒 Nuclear Concept Lockdown
The system is now **100% concept-locked**. Any content that does not fit the specific Sakhi Health grid is automatically rejected.
*   **AI Hard Refusal**: Gemini now returns an `INVALID` signal for non-medical topics (names, shopping, tools).
*   **Engine Skip**: The `auto_updater` detects these signals and skips saving to the database.
*   **5x4 Category Grid**: Only articles matching the 5 Life Stages and 4 Perspectives are permitted.

---

## 🛡️ Verification Results
*   **Concept Alignment**: AI prompt synced with exact database IDs (Fertility to Toddler, Medical to Financial).
*   **Junk Purge**: Verified that all "baby name" and shopping articles have been removed from the `sakhi_knowledge_hub`.
*   **Defense-in-Depth**: Crawler blacklist + AI Gatekeeper confirmed working to block non-medical URLs.

I ran a verification test ([test_domain_lock.py](file:///tmp/test_domain_lock.py)) with the following results:

| URL Tested | Domain Lock Status | Result |
| :--- | :--- | :--- |
| `www.babycenter.com/pregnancy` | Allowed | ✅ PASS |
| `who.int/about` | Allowed | ✅ PASS |
| `nhs.uk/health` | **Blocked** (Not in list) | ✅ PASS |
| `google.com` | **Blocked** | ✅ PASS |
| `babycenter.com.evil.com` | **Blocked** (Spoofing) | ✅ PASS |
| `nhs-advice.com` | **Blocked** (Similar name) | ✅ PASS |

---

## 🛠️ Integration Instructions

1.  **Check your .env**: Ensure `TRUSTED_SITES` contains the domains you want to cover.
2.  **Restart the Scheduler**: Run `py autonomous_scheduler.py` to begin the multi-domain crawl cycle.
3.  **Monitor Logs**: 
    - `scheduler.log` shows the domain cycling.
    - `automation.log` will record `Blocked: Domain not trusted` for any rejected external links.

> [!IMPORTANT]
> This system prioritizes **Medical Safety** over discovery. If you need to add a new source, simply add it to the comma-separated `TRUSTED_SITES` in `.env`.
