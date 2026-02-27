# Sakhi Health Categorization Guide

This guide documents the specific IDs and concepts used by the automation engine to classify medical content, as confirmed from the production database.

## 👶 Life Stages (`sakhi_life_stages`)
The engine maps articles to one of these five stages based on the clinical focus:

| ID | Stage | Description | Key Focus Areas |
|:---|:---|:---|:---|
| **1** | **Fertility** | Trying to conceive | Ovulation tracking, conception tips, fertility health. |
| **2** | **Pregnancy** | Signs & fetal growth | Trimester guides, labor preparation, prenatal symptoms. |
| **3** | **Postpartum** | Recovery & Care | Pelvic floor health, postpartum recovery, mother's mental health. |
| **4** | **Newborn Care** | Infant care (0-12m) | Breastfeeding, newborn sleep, baby development milestones. |
| **5** | **Early Parenting** | Toddlers & behavior | Behavior guidance, early learning, toddler health. |

---

## 🧭 Perspectives (`sakhi_perspectives`)
Every article is assigned a perspective to help users navigate different aspects of their health journey:

| ID | Perspective | Key Focus Areas |
|:---|:---|:---|
| **1** | **Medical** | Clinical topics: anatomy, diseases, symptoms, treatments. |
| **2** | **Emotional** | Feelings, relationships, sex, mood, stress, mental health. |
| **3** | **Nutritional** | Diet, food safety, vitamins, eating for two, recipes. |
| **4** | **Financial** | Costs, insurance, product prices, baby-related savings. |

---

## 🛡️ Content Integrity
To keep the Knowledge Hub medical-grade and avoid "junk" content (like baby names or shopping guides):
1.  **Strict Blacklist**: Patterns like `baby-names`, `boy-names`, `girl-names`, and `store` are automatically blocked.
2.  **Domain Lock**: Only trusted clinical sources (WHO, NHS, etc.) are crawled.
3.  **AI Verification**: Gemini verifies that every article contains actionable medical or supportive health advice before saving.
