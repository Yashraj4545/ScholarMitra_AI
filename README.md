# 🎓 ScholarMitra AI: ML-Based Scholarship Eligibility Prediction and Personalized Recommendation System

> *"Discover Scholarships That Match You."*

---

> [!NOTE]
> **Scholarship information is collected from official scholarship portals for academic demonstration. Students should verify the latest eligibility, dates, benefits, and application requirements on the official source before applying.**

---

## 📌 Project Overview

**ScholarMitra AI** is a machine learning-powered scholarship discovery and recommendation platform designed to help students discover, check eligibility for, and rank higher-education scholarships matching their personal, academic, and financial background.

The system combines **deterministic rule-based eligibility filtering** with **Natural Language Processing (NLP)** via TF-IDF vectorization and cosine similarity to deliver transparent, personalized scholarship recommendations with an **AI Match Score**.

---

## 🎯 Key Objectives

1. **Deterministic Eligibility Verification:** Eliminate manual confusion by enforcing rule-based filtering across education level, reservation category, state domicile, gender, income caps, and academic percentages.
2. **Intelligent Profile Matching:** Vectorize student background and scholarship requirements to calculate a percentage-based **AI Match Score** reflecting textual profile alignment.
3. **Transparent Explainability:** Clearly indicate why a scholarship was recommended and provide line-by-line verification of each eligibility criterion.
4. **Application Tracking:** Allow students to save scholarships and update application statuses (`Saved`, `Application Started`, `Submitted`) persistently in SQLite.
5. **Beginner-Friendly Architecture:** Maintain a clean, maintainable, single-file Streamlit navigation architecture suitable for college ML projects and viva presentations.

---

## 📂 Project Architecture

```
ScholarMitra_AI/
│
├── app.py                     # Main Streamlit web application with session-state navigation
├── requirements.txt           # Core Python dependencies
├── README.md                  # Complete project documentation
├── VIVA_NOTES.md              # 16 High-yield viva questions & answers
│
├── data/
│   └── scholarships.csv       # Verified academic scholarship dataset (23 schemes from NSP, UGC, AICTE, MahaDBT)
│
├── model/
│   └── recommendation.py      # Rule-based eligibility filter and TF-IDF cosine similarity engine
│
├── database/
│   ├── database.py            # SQLite schema, CRUD operations, and status tracker
│   └── scholarmitra.db        # Persistent SQLite database file
│
└── utils/
    └── style.css              # Custom Vanilla CSS styling (modern AI/EdTech design tokens)
```

---

## 🧠 Machine Learning Pipeline

```
Student Profile
       ↓
Data Preparation
       ↓
Rule-Based Eligibility Filtering
       ↓
Eligible Scholarships
       ↓
TF-IDF Vectorization
       ↓
Cosine Similarity
       ↓
AI Match Score
       ↓
Ranking
       ↓
Personalized Recommendations
```

### 1. Rule-Based Eligibility Gatekeeper
Before running machine learning similarity, the system verifies 7 mandatory conditions:
- **Education Level:** Student level matches scholarship level (or scholarship is `All`).
- **Category:** Student category matches scholarship category (or scholarship is `General` / `All`).
- **State Domicile:** Student state matches scholarship state (or scholarship is `All`).
- **Gender:** Student gender matches scholarship gender (or scholarship is `All`).
- **Income Ceiling:** Student income $\le$ scholarship maximum income (when specified).
- **Academic Performance:** Student percentage $\ge$ scholarship minimum percentage (when specified).
- **Disability Status:** If disability is required (`Yes`), student disability must be `Yes`.

### 2. TF-IDF & Cosine Similarity ML Ranker
Eligible scholarships are transformed into numerical vectors alongside the student profile text using scikit-learn's `TfidfVectorizer`. Cosine similarity is then calculated:
$$\text{Cosine Similarity}(\mathbf{A}, \mathbf{B}) = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|}$$
$$\text{AI Match Score} = \text{round}(\text{Cosine Similarity} \times 100, 2)$$

> **Important:** The AI Match Score represents similarity between the student's profile and scholarship information. It is not a probability of receiving the scholarship.

---

## 📊 Dataset Description

The dataset is maintained in `data/scholarships.csv` containing **23 verified scholarship records** across School, Diploma, Undergraduate, and Postgraduate tiers with official portals:
- **National Scholarship Portal (NSP):** https://scholarships.gov.in/
- **University Grants Commission (UGC):** https://www.ugc.gov.in/
- **All India Council for Technical Education (AICTE):** https://www.aicte-india.org/
- **MahaDBT Maharashtra:** https://mahadbt.maharashtra.gov.in/

### Columns:
`id`, `name`, `provider`, `education_level`, `category`, `state`, `gender`, `disability_required`, `max_income`, `min_percentage`, `benefit`, `deadline`, `documents`, `description`, `source_url`.

---

## 🚀 Installation & Running

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

---

## 🧪 Sample Test Profile (Neha)

Use the following profile to test and demonstrate the system:

| Field | Value |
|---|---|
| **Full Name** | Neha |
| **Age** | 21 |
| **Education Level** | Undergraduate |
| **Course / Stream** | Computer Engineering |
| **Academic Percentage** | 82.0% |
| **Annual Family Income** | ₹2,00,000 |
| **Category** | OBC |
| **State** | Maharashtra |
| **Gender** | Male |
| **Disability** | No |

### Expected Outcomes:
- **Eligible Scholarships:** Identified correctly (e.g. *Post Matric Scholarship OBC*, *National Merit Scholarship*, *Central Sector Scheme*).
- **AI Match Score:** Accurately calculated via TF-IDF cosine similarity.
- **Explainability:** Displays matching criteria and pipeline flow.
- **Application Tracking:** Saved scholarships appear in Dashboard and Applications with status toggles (`Saved`, `Application Started`, `Submitted`).

---

## 🎓 College ML Viva Summary

> *"ScholarMitra AI is a content-based scholarship recommendation system that first applies rule-based eligibility filtering and then uses TF-IDF and cosine similarity to rank scholarships according to their similarity with a student's profile."*
