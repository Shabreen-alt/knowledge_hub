# 🎨 Sakhi Health: Design Guidance & UX Strategy

This document provides architectural and visual guidance for building a premium, empathetic, and highly readable Knowledge Hub for Sakhi Health (Janmasethu).

---

## 🏛️ 1. Design Philosophy: "Empathetic Clarity"
The Knowledge Hub deals with sensitive medical and parenting information. The design must feel **Calm, Authoritative, and Supportive.**

- **Colors**: Use a "Soft Professional" palette.
    - **Primary**: Deep Navy or Teal (Trust).
    - **Secondary**: Sage Green (Health/Growth) or Soft Rose (Pregnancy/Warmth).
    - **Background**: Off-white or extremely light grey (to reduce eye strain).
- **Aesthetics**: Glassmorphism or subtle shadows to create depth without visual clutter.

---

## 📖 2. Typography for Long-Form Reading
Since we now store **Full Articles**, the reading experience is critical.

- **English Font**: Clean sans-serif (e.g., *Inter*, *Outfit*, or *Roboto*).
- **Telugu Font**: High-readability fonts (e.g., *Nirmala UI* or *Mandali*).
- **Line Height**: Use at least `1.6` for paragraph text to prevent lines from feeling "cramped".
- **Markdown Support**: Ensure the frontend renders `##` headers as bold, larger text and `**` as strong highlights.

---

## 🌍 3. The Bilingual User Experience (Bilingual Patterns)
Managing two languages (English & Telugu) requires smart UI patterns.

- **The "Floating Toggle"**: A persistent button in the bottom right to switch the entire page language instantly.
- **Side-by-Side (Desktop only)**: For educational purposes, allow a "Split View" where English is on the left and Telugu on the right.
- **Parenthetical English**: Respect the automation logic—ensure the UI highlights or styles the English words in parentheses `(Uterus)` slightly differently to show they are "reference terms".

---

## 📱 4. Mobile-First Component Guidelines

### A. The Article Card
- **Visuals**: Use a representative image for the life stage (e.g., a "Newborn" icon for life_stage_id 4).
- **Badges**: Show "Medical", "Nutrition", or "Life Stage" as small, colorful pills at the top of the card.
- **Read Time**: Display the automated `read_time_minutes` to set user expectations.

### B. Navigation & Filtering
- **Life Stage Filter**: A horizontal scroll bar at the top (Fertility -> Pregnancy -> Postpartum -> Newborn -> Parenting).
- **Search**: A prominent, fast search bar that queries both English and Telugu titles.

---

## 🚀 5. UX Performance
- **Skeleton Screens**: Show skeleton loaders while fetching the 200+ articles from Supabase to make the app feel "instant".
- **Infinite Scroll**: Use lazy loading to handle the large volume of articles we are automatically fetching every 15 days.

---

**Version**: 1.0 (April 24, 2026)
**Design Lead**: Antigravity AI
