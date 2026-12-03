import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.abspath("."))

import pandas as pd
from model.recommendation import load_scholarships, check_eligibility, recommend_scholarships, get_decision_tree_classifier

# 1. Load dataset
df = load_scholarships()
print(f"Loaded scholarships: {len(df)} records")

# 2. Test student profile from different states
profiles = [
    {"name": "Karnataka Student", "education": "Undergraduate", "course": "Computer Science", "category": "OBC", "state": "Karnataka", "gender": "Female", "income": 250000, "percentage": 78.5, "disability": "No"},
    {"name": "Maharashtra Student", "education": "Diploma", "course": "Mechanical", "category": "SC", "state": "Maharashtra", "gender": "Male", "income": 180000, "percentage": 65.0, "disability": "No"},
    {"name": "UP Student", "education": "Postgraduate", "course": "Physics", "category": "General", "state": "Uttar Pradesh", "gender": "Female", "income": 400000, "percentage": 82.0, "disability": "No"},
    {"name": "Gujarat PwD Student", "education": "Undergraduate", "course": "Commerce", "category": "General", "state": "Gujarat", "gender": "Male", "income": 350000, "percentage": 58.0, "disability": "Yes"}
]

for p in profiles:
    el_df = check_eligibility(
        df,
        education=p["education"],
        category=p["category"],
        state=p["state"],
        income=p["income"],
        percentage=p["percentage"],
        gender=p["gender"],
        disability=p["disability"]
    )
    rec_df = recommend_scholarships(
        el_df,
        education=p["education"],
        course=p["course"],
        category=p["category"],
        state=p["state"],
        gender=p["gender"],
        disability=p["disability"]
    )
    print(f"\nStudent: {p['name']} ({p['state']}, {p['education']}, {p['category']})")
    print(f"Eligible schemes found: {len(el_df)}")
    print(f"Top 3 Recommendations:")
    for idx, (_, r) in enumerate(rec_df.head(3).iterrows()):
        print(f"  #{idx+1} {r['name']} | Match Score: {r['match_score']}% | Benefit: ₹{int(r['benefit']):,}")

# 3. Test Decision Tree classifier model loading
clf = get_decision_tree_classifier()
print(f"\nTrained Decision Tree Classifier loaded: {type(clf)}, Depth: {clf.get_depth()}")

print("\nALL PIPELINE CHECKS PASSED SUCCESSFULLY!")
