# Sakhi Health: Autonomous Knowledge Hub Documentation

This document provides a comprehensive overview of the functionalities and technical architecture implemented in the Knowledge Hub automation system.

---

## 🏗️ 1. "Core Four" Architecture
The system follows a streamlined, high-performance database strategy focused on production readiness.

*   **`sakhi_knowledge_hub`**: Stores medical articles in both English and Telugu.
*   **`sakhi_life_stages`**: Categorizes content into 5 stages (Fertility, Pregnancy, Postpartum, Newborn, Early Parenting).
*   **`sakhi_perspectives`**: Viewpoint categorization (Medical, Emotional, Nutritional, Financial).
*   **`crawl_state`**: The robot's persistent memory. Tracks URLs, content hashes, and failure counts.

---

## 🦾 2. v2.0 Resilience & Cost Control
Major upgrades to ensure the system is efficient and robust.

*   **SHA256 Content Hashing**: The engine hashes article content. If the content hasn't changed, it **skips AI processing**, saving significant Gemini API costs.
*   **Failure Control**: Tracks `failure_count` per URL. After 3 failures (HTTP error or AI crash), the system permanently skips the URL to avoid wasting resources.
*   **Detailed Status Tracking**: Tracks every URL's journey through states like `processed`, `skipped_unchanged`, `invalid_content`, and `failed`.

---

## 🛡️ 3. Safety & Medical Lockdown
The system is "Concept-Locked" to ensure only high-quality medical content is ingested.

*   **Strict Domain Lock**: Enforces a rigid domain lock using the `TRUSTED_SITES` list in `.env`. Absolutely refuses to follow links to untrusted sites.
*   **AI Gatekeeper**: Gemini is programmed to return an `INVALID` signal for non-medical topics (Baby Names, Shopping). The engine automatically discards these.
*   **Content Blacklist**: Automatic blocking of URLs containing `names`, `shop`, `community`, or `store`.

---

## ⚡ 4. Zero-Touch Automation
Designed for "Set and Forget" operation on Windows.

*   **Live Config Reloading**: The scheduler re-reads `.env` at the start of every cycle. Add sites or change timers without restarting the script.
*   **One-Click Launcher**: Start the entire system via [**`START_SAKHI_AUTOMATION.bat`**](file:///c:/Users/adrad/OneDrive/Desktop/Knowledge-hub_Automation/START_SAKHI_AUTOMATION.bat).
*   **AI Gap Detection**: Automatically brainstorms missing topics every 7 days based on your trusted sites.

---

## 🛠️ 5. Utility Suite
*   **Nuclear Burn Script**: `final_purge.py` wipes any content not perfectly aligned with the 5x4 medical grid.
*   **Centralized Logging**: `automation.log` tracks all activity in real-time.
