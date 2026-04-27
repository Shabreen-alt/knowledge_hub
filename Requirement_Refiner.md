# 📋 Sakhi Health: Requirement Refiner & Standard Operating Procedures (SOP)

This document serves as the official reference for the functional and non-functional requirements of the Janmasethu Knowledge Hub Automation.

---

## 🎯 1. Content Quality Requirements (The "Gold Standard")

### A. Linguistic Standards
- **Colloquial Telugu**: All translations must use spoken-style Telugu that is easily understood by non-medical users.
- **Bilingual Nuance**: Technical medical terms MUST be followed by their English equivalent in parentheses.
    - *Example*: `గర్భాశయానికి (Uterus)`, `బ్లీడింగ్ (Bleeding)`.
- **Tone**: Friendly, empathetic, and professional (6th-grade reading level).

### B. Formatting Standards
- **Markdown Headers**: Articles must use `##` for sections to ensure clean rendering in the mobile/web app.
- **Medical Warning**: Every article MUST include a bold "⚠️ IMPORTANT NOTE" at the bottom.
- **Branding**: No external source names (WHO/Mayo/etc.) should appear in the simplified text. All references must be replaced with "Sakhi Health" or "our specialists".

---

## ⚙️ 2. Automation & Reliability Requirements

### A. Fetching Logic
- **Interval**: 15-day autonomous execution cycle.
- **Batch Size**: Target 200 articles per cycle to maintain a steady growth of the hub.
- **Domain Lock**: Only fetch from the white-listed domains in `.env` to ensure medical accuracy.

### B. System Resilience
- **Model Fallback**: If Gemini 2.0 Flash is throttled, the system must automatically try Gemini 1.5 Flash before failing.
- **Silent Operation**: The agent must run entirely in the background without user intervention.
- **Deduplication**: Use slug-based hash checking to ensure the same article is never saved twice unless its content has changed.

---

## 📊 3. Data & Metadata Requirements

### A. Database Schema
- **Primary Table**: `sakhi_knowledge_hub`.
- **Key Fields**: `slug`, `title`, `content`, `title_te`, `content_te`, `summary`, `summary_te`.
- **Classification**: Every article must be tagged with:
    - `life_stage_id`: (1:Fertility, 2:Pregnancy, 3:Postpartum, 4:Newborn, 5:Parenting).
    - `perspective_id`: (1:Medical, 2:Nutritional, 3:Lifestyle, 4:Warning).

---

## 🚀 4. Future Refinement Targets

- **UI Filter Integration**: Update the frontend to utilize the `perspective_id` for "Expert Tips" vs "Medical Alerts" categories.
- **User Feedback Loop**: Implement a way for users to "Like" or "Flag" a translation for human review.
- **Advanced Source Routing**: Add logic to handle "Multi-part" articles that span multiple web pages.

---

**Version**: 1.1 (April 24, 2026)
**Owner**: Sakhi Health Engineering
