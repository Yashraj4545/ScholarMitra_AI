import random
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)

random.seed(42)
np.random.seed(42)

scholarships_df = pd.read_csv("data/scholarships.csv")
print(f"Loaded {len(scholarships_df)} scholarships.")

all_states = sorted([s for s in scholarships_df["state"].unique() if s != "All"])
all_edus = ["Undergraduate", "Postgraduate", "Diploma", "School"]
all_cats = ["General", "OBC", "SC", "ST", "EWS"]
all_genders = ["Female", "Male"]
all_disabilities = ["No", "Yes"]

interactions = []

# Target: 1500 records total
# We will generate:
# Group 1: Clear Eligible (~640)
# Group 2: Borderline Eligible (~110)
# Group 3: Borderline Ineligible (~140)
# Group 4: Single Mismatch Ineligible (~360)
# Group 5: Multiple Mismatch Ineligible (~250)
# Total = 640 + 110 + 140 + 360 + 250 = 1500

# 1. Clear Eligible
for _ in range(640):
    sch = scholarships_df.sample(n=1, random_state=random.randint(1, 1000000)).iloc[0]
    edu = sch["education_level"] if sch["education_level"] != "All" else random.choice(all_edus)
    cat = sch["category"] if sch["category"] not in ["All", "General"] else random.choice(all_cats)
    st = sch["state"] if sch["state"] != "All" else random.choice(all_states)
    gen = sch["gender"] if sch["gender"] != "All" else random.choice(all_genders)
    dis = sch["disability_required"] if sch["disability_required"] == "Yes" else random.choice(["No", "No", "No", "Yes"])

    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 500000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 50.0

    income = round(random.uniform(0.35, 0.88) * max_inc)
    pct = round(random.uniform(min_pct + 3.0, min(96.0, min_pct + 25.0)), 1)

    # 3% chance of documentation / procedural rejection in real life
    doc_fail = random.random() < 0.03
    label = 0 if doc_fail else 1

    interactions.append((edu, cat, st, gen, dis, income, pct, sch, label))

# 2. Borderline Eligible (Within 5% of income cap, or within 2% above percentage bar)
for _ in range(110):
    sch = scholarships_df.sample(n=1, random_state=random.randint(1, 1000000)).iloc[0]
    edu = sch["education_level"] if sch["education_level"] != "All" else random.choice(all_edus)
    cat = sch["category"] if sch["category"] not in ["All", "General"] else random.choice(all_cats)
    st = sch["state"] if sch["state"] != "All" else random.choice(all_states)
    gen = sch["gender"] if sch["gender"] != "All" else random.choice(all_genders)
    dis = sch["disability_required"] if sch["disability_required"] == "Yes" else random.choice(["No", "Yes"])

    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 500000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 50.0

    # Very close to boundaries: e.g. income 95% - 99.8% of limit
    income = round(random.uniform(0.94, 0.998) * max_inc)
    # Marks just 0.2% - 2.0% above min
    pct = round(random.uniform(min_pct + 0.2, min_pct + 2.0), 1)

    # Borderline scrutiny fails ~6% due to gross income / certification discrepancy
    border_fail = random.random() < 0.06
    label = 0 if border_fail else 1

    interactions.append((edu, cat, st, gen, dis, income, pct, sch, label))

# 3. Borderline Ineligible (Income just 0.5% - 8% over limit, or marks 0.2% - 3% below bar)
for _ in range(140):
    sch = scholarships_df.sample(n=1, random_state=random.randint(1, 1000000)).iloc[0]
    edu = sch["education_level"] if sch["education_level"] != "All" else random.choice(all_edus)
    cat = sch["category"] if sch["category"] not in ["All", "General"] else random.choice(all_cats)
    st = sch["state"] if sch["state"] != "All" else random.choice(all_states)
    gen = sch["gender"] if sch["gender"] != "All" else random.choice(all_genders)
    dis = sch["disability_required"] if sch["disability_required"] == "Yes" else "No"

    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 500000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 50.0

    violate_type = random.choice(["income", "percentage", "both"])
    if violate_type == "income":
        income = round(random.uniform(1.005, 1.08) * max_inc)
        pct = round(random.uniform(min_pct + 1.0, min_pct + 15.0), 1)
    elif violate_type == "percentage":
        income = round(random.uniform(0.5, 0.92) * max_inc)
        pct = round(random.uniform(max(35.0, min_pct - 2.5), min_pct - 0.2), 1)
    else:
        income = round(random.uniform(1.005, 1.06) * max_inc)
        pct = round(random.uniform(max(35.0, min_pct - 2.0), min_pct - 0.2), 1)

    label = 0
    interactions.append((edu, cat, st, gen, dis, income, pct, sch, label))

# 4. Single Categorical Mismatch (~360 cases)
for _ in range(360):
    sch = scholarships_df.sample(n=1, random_state=random.randint(1, 1000000)).iloc[0]
    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 500000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 50.0

    # Start with matching
    edu = sch["education_level"] if sch["education_level"] != "All" else random.choice(all_edus)
    cat = sch["category"] if sch["category"] not in ["All", "General"] else random.choice(all_cats)
    st = sch["state"] if sch["state"] != "All" else random.choice(all_states)
    gen = sch["gender"] if sch["gender"] != "All" else random.choice(all_genders)
    dis = sch["disability_required"] if sch["disability_required"] == "Yes" else "No"
    income = round(random.uniform(0.4, 0.88) * max_inc)
    pct = round(random.uniform(min_pct + 2.0, min_pct + 20.0), 1)

    # Pick exactly one mismatch
    mismatch_choice = random.choice(["state", "category", "education", "gender", "disability"])
    if mismatch_choice == "state" and sch["state"] != "All":
        diff_states = [s for s in all_states if s != sch["state"]]
        st = random.choice(diff_states)
    elif mismatch_choice == "category" and sch["category"] not in ["All", "General"]:
        diff_cats = [c for c in all_cats if c != sch["category"] and c != "General"]
        cat = random.choice(diff_cats) if diff_cats else "SC"
    elif mismatch_choice == "education" and sch["education_level"] != "All":
        diff_edus = [e for e in all_edus if e != sch["education_level"]]
        edu = random.choice(diff_edus)
    elif mismatch_choice == "gender" and sch["gender"] == "Female":
        gen = "Male"
    elif mismatch_choice == "disability" and sch["disability_required"] == "Yes":
        dis = "No"
    else:
        # Fallback to income slightly high
        income = round(random.uniform(1.05, 1.35) * max_inc)

    label = 0
    interactions.append((edu, cat, st, gen, dis, income, pct, sch, label))

# 5. Multiple Mismatches (~250 cases)
for _ in range(250):
    sch = scholarships_df.sample(n=1, random_state=random.randint(1, 1000000)).iloc[0]
    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 500000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 50.0

    edu = random.choice(all_edus)
    cat = random.choice(all_cats)
    st = random.choice(all_states)
    gen = random.choice(all_genders)
    dis = random.choice(all_disabilities)
    income = round(random.uniform(0.8, 1.8) * max_inc)
    pct = round(random.uniform(40.0, 80.0), 1)

    label = 0
    interactions.append((edu, cat, st, gen, dis, income, pct, sch, label))

print(f"Total interactions generated: {len(interactions)}")
assert len(interactions) == 1500, f"Expected 1500, got {len(interactions)}"

rows = []
for idx, item in enumerate(interactions):
    edu, cat, st, gen, dis, inc, pct, sch, label = item
    
    max_inc = float(sch["max_income"]) if pd.notna(sch["max_income"]) and float(sch["max_income"]) > 0 else 10000000.0
    min_pct = float(sch["min_percentage"]) if pd.notna(sch["min_percentage"]) and float(sch["min_percentage"]) > 0 else 0.0

    inc_ratio = round(inc / max_inc, 3)
    pct_diff = round(pct - min_pct, 2)
    edu_m = 1.0 if (str(sch["education_level"]).lower() == "all" or str(sch["education_level"]).lower() == edu.lower()) else 0.0
    cat_m = 1.0 if (str(sch["category"]).lower() in ["all", "general"] or str(sch["category"]).lower() == cat.lower()) else 0.0
    st_m = 1.0 if (str(sch["state"]).lower() == "all" or str(sch["state"]).lower() == st.lower()) else 0.0
    gen_m = 1.0 if (str(sch["gender"]).lower() == "all" or str(sch["gender"]).lower() == gen.lower()) else 0.0
    dis_m = 1.0 if (str(sch["disability_required"]).lower() == "no" or dis.lower() == "yes") else 0.0

    rows.append({
        "student_id": idx + 1,
        "scholarship_id": sch["id"],
        "student_income": inc,
        "student_percentage": pct,
        "student_education_level": edu,
        "student_category": cat,
        "student_state": st,
        "student_gender": gen,
        "student_disability": dis,
        "scholarship_max_income": int(max_inc),
        "scholarship_min_percentage": float(min_pct),
        "scholarship_education_level": sch["education_level"],
        "scholarship_category": sch["category"],
        "scholarship_state": sch["state"],
        "scholarship_gender": sch["gender"],
        "scholarship_disability_required": sch["disability_required"],
        "income_ratio": inc_ratio,
        "percentage_diff": pct_diff,
        "education_match": edu_m,
        "category_match": cat_m,
        "state_match": st_m,
        "gender_match": gen_m,
        "disability_match": dis_m,
        "is_eligible": label
    })

df_int = pd.DataFrame(rows)
print(f"Interaction dataframe shape: {df_int.shape}")
print(f"Eligible counts: {df_int['is_eligible'].value_counts().to_dict()}")

X = df_int[["income_ratio", "percentage_diff", "education_match", "category_match", "state_match", "gender_match", "disability_match"]]
y = df_int["is_eligible"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, stratify=y, random_state=42)
print(f"X_train: {len(X_train)}, X_test: {len(X_test)}")

dt = DecisionTreeClassifier(max_depth=4, min_samples_split=20, min_samples_leaf=10, random_state=42, class_weight="balanced")
dt.fit(X_train, y_train)
y_pred_dt = dt.predict(X_test)
print(f"Decision Tree Accuracy: {accuracy_score(y_test, y_pred_dt):.4f}")
print(confusion_matrix(y_test, y_pred_dt))

rf = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_split=20, min_samples_leaf=5, random_state=42, class_weight="balanced")
rf.fit(X_train, y_train)
y_pred_rf = rf.predict(X_test)
print(f"Random Forest Accuracy: {accuracy_score(y_pred_rf, y_test):.4f}")
print(confusion_matrix(y_test, y_pred_rf))
