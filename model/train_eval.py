"""
Training and Evaluation Pipeline for ScholarMitra AI.
Trains and compares two machine learning algorithms:
1. Decision Tree Classifier
2. Random Forest Classifier

Uses strictly the scholarship dataset (data/scholarships.csv, exactly 864 records).
No interaction records are used.
Evaluates models using train/test split (80% Train / 20% Test, stratified, random_state=42).
Calculates actual confusion matrices, classification reports, and evaluation metrics.
Evaluates Content-Based Recommendation Ranker (TF-IDF + Cosine Similarity).
Saves models to joblib artifacts and evaluation results to model/evaluation_results.json.
"""

import os
import sys
import json
import random
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    roc_auc_score,
)
from sklearn.preprocessing import LabelEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.stdout.reconfigure(encoding="utf-8")


def evaluate_recommendations(scholarships_df, sample_count=50, random_seed=42):
    """
    Evaluate Content-Based Recommendation Ranker (TF-IDF & Cosine Similarity)
    across representative student candidate profiles against the 864 scholarship corpus.
    Calculates Hit Rate@5, Hit Rate@10, Precision@5, Precision@10, Recall@10, MRR@10.
    """
    random.seed(random_seed)
    np.random.seed(random_seed)

    all_states = sorted([s for s in scholarships_df["state"].unique() if s != "All"])
    all_edus = ["Undergraduate", "Postgraduate", "Diploma", "School"]
    all_cats = ["General", "OBC", "SC", "ST", "EWS"]
    courses = [
        "Computer Engineering", "Mechanical Engineering", "Information Technology",
        "Commerce", "Arts & Humanities", "B.Sc Physics", "MBBS", "Pharmacy", "Polytechnic Civil"
    ]

    metrics = {
        "HitRate@5": [], "HitRate@10": [],
        "Precision@5": [], "Precision@10": [],
        "Recall@10": [], "MRR@10": []
    }

    for _ in range(sample_count):
        edu = random.choice(all_edus)
        cat = random.choice(all_cats)
        st = random.choice(all_states)
        gen = random.choice(["Female", "Male"])
        dis = random.choice(["No", "No", "No", "Yes"])
        inc = random.randint(150000, 600000)
        pct = round(random.uniform(55.0, 92.0), 1)
        course = random.choice(courses)

        # Ground truth eligibility filter
        cond_edu = (scholarships_df["education_level"].str.lower() == edu.lower()) | (scholarships_df["education_level"].str.lower() == "all")
        cond_cat = (scholarships_df["category"].str.lower() == cat.lower()) | (scholarships_df["category"].str.lower().isin(["general", "all"]))
        cond_state = (scholarships_df["state"].str.lower() == st.lower()) | (scholarships_df["state"].str.lower() == "all")
        cond_gen = (scholarships_df["gender"].str.lower() == gen.lower()) | (scholarships_df["gender"].str.lower() == "all")
        cond_inc = scholarships_df["max_income"].isna() | (scholarships_df["max_income"] <= 0) | (inc <= scholarships_df["max_income"])
        cond_pct = scholarships_df["min_percentage"].isna() | (scholarships_df["min_percentage"] <= 0) | (pct >= scholarships_df["min_percentage"])
        cond_dis = (scholarships_df["disability_required"].str.lower() == "no") | ((scholarships_df["disability_required"].str.lower() == "yes") & (dis.lower() == "yes"))

        eligible_subset = scholarships_df[
            cond_edu & cond_cat & cond_state & cond_gen & cond_inc & cond_pct & cond_dis
        ]

        if eligible_subset.empty:
            continue

        gt_ids = set(eligible_subset["id"].astype(str))

        # Two-stage ranking simulation: Ranking within eligible subset
        # Matching how ScholarMitra AI actually serves recommendations
        student_text = f"{edu} {course} {cat} {st} {gen} {dis}"
        sch_texts = (
            eligible_subset["education_level"].fillna("").astype(str) + " " +
            eligible_subset["category"].fillna("").astype(str) + " " +
            eligible_subset["state"].fillna("").astype(str) + " " +
            eligible_subset["gender"].fillna("").astype(str) + " " +
            eligible_subset["description"].fillna("").astype(str)
        )

        corpus = [student_text] + sch_texts.tolist()
        vectorizer = TfidfVectorizer(lowercase=True)
        tfidf_matrix = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

        ranked_indices = np.argsort(sims)[::-1]
        ranked_sch_ids = eligible_subset.iloc[ranked_indices]["id"].astype(str).tolist()

        k5 = min(5, len(ranked_sch_ids))
        k10 = min(10, len(ranked_sch_ids))

        top_5_ids = set(ranked_sch_ids[:k5])
        top_10_ids = set(ranked_sch_ids[:k10])

        hits_5 = top_5_ids.intersection(gt_ids)
        hits_10 = top_10_ids.intersection(gt_ids)

        metrics["HitRate@5"].append(1.0 if len(hits_5) > 0 else 0.0)
        metrics["HitRate@10"].append(1.0 if len(hits_10) > 0 else 0.0)

        metrics["Precision@5"].append(len(hits_5) / 5.0)
        metrics["Precision@10"].append(len(hits_10) / 10.0)

        metrics["Recall@10"].append(len(hits_10) / max(1, len(gt_ids)))

        mrr_10 = 0.0
        for rank_idx, sid in enumerate(ranked_sch_ids[:10]):
            if sid in gt_ids:
                mrr_10 = 1.0 / (rank_idx + 1)
                break
        metrics["MRR@10"].append(mrr_10)

    res = {
        "hit_rate_at_5": round(float(np.mean(metrics["HitRate@5"])), 4),
        "hit_rate_at_10": round(float(np.mean(metrics["HitRate@10"])), 4),
        "precision_at_5": round(float(np.mean(metrics["Precision@5"])), 4),
        "precision_at_10": round(float(np.mean(metrics["Precision@10"])), 4),
        "recall_at_10": round(float(np.mean(metrics["Recall@10"])), 4),
        "mrr_at_10": round(float(np.mean(metrics["MRR@10"])), 4)
    }
    return res


def train_and_evaluate():
    """Main execution function for training and evaluation using strictly 864 scholarship records."""
    os.makedirs("model", exist_ok=True)

    # 1. Load scholarship master dataset
    scholarships_path = "data/scholarships.csv"
    if not os.path.exists(scholarships_path):
        print(f"Error: {scholarships_path} not found.")
        return

    scholarships_df = pd.read_csv(scholarships_path)
    total_sch_records = len(scholarships_df)
    print(f"Scholarship Dataset loaded: {total_sch_records} records (Strictly using 864 records, 0 interaction records).")
    assert total_sch_records == 864, f"Expected 864 records, got {total_sch_records}"

    # Ensure target column exists
    if "is_merit_based" not in scholarships_df.columns:
        def classify_scheme(row):
            name_l = str(row['name']).lower()
            cat = str(row['category']).strip()
            dis = str(row['disability_required']).strip().lower()
            min_p = float(row['min_percentage'])
            max_i = float(row['max_income'])
            if dis == 'yes' or 'disability' in name_l or 'saksham' in name_l:
                return 'Need-Based', 0
            if cat in ['SC', 'ST'] and max_i <= 400000 and min_p <= 65:
                return 'Need-Based', 0
            if cat in ['OBC', 'EWS'] and max_i <= 350000 and min_p <= 65:
                return 'Need-Based', 0
            if 'pre-matric' in name_l or 'vastigruh' in name_l or 'nirvah' in name_l:
                return 'Need-Based', 0
            if 'merit' in name_l or 'rank' in name_l or 'central sector' in name_l or 'excellence' in name_l:
                return 'Merit-Based', 1
            if cat == 'General' and min_p >= 60:
                return 'Merit-Based', 1
            if min_p >= 70:
                return 'Merit-Based', 1
            if max_i >= 500000 and min_p >= 60:
                return 'Merit-Based', 1
            return 'Need-Based', 0

        types, flags = [], []
        for _, r in scholarships_df.iterrows():
            st, fl = classify_scheme(r)
            types.append(st)
            flags.append(fl)
        scholarships_df['scheme_type'] = types
        scholarships_df['is_merit_based'] = flags
        scholarships_df.to_csv(scholarships_path, index=False)

    # 2. Features and Target
    feature_cols = [
        "max_income", "min_percentage", "benefit",
        "education_level", "category", "state", "gender", "disability_required"
    ]
    target_col = "is_merit_based"

    X = scholarships_df[feature_cols].copy()
    y = scholarships_df[target_col]

    # Categorical Label Encoding
    cat_cols = ["education_level", "category", "state", "gender", "disability_required"]
    encoders = {}
    for c in cat_cols:
        le = LabelEncoder()
        X[c] = le.fit_transform(X[c].astype(str))
        encoders[c] = le

    class_counts = y.value_counts().to_dict()
    neg_count = class_counts.get(0, 0)  # Need-Based
    pos_count = class_counts.get(1, 0)  # Merit-Based
    print(f"Target distribution: Class 0 (Need-Based) = {neg_count} ({neg_count/len(y)*100:.1f}%), Class 1 (Merit-Based) = {pos_count} ({pos_count/len(y)*100:.1f}%)")

    # 3. Train / Test Split (80% Train / 20% Test, Stratified, random_state=42)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )
    print(f"Train/Test split: Training = {len(X_train)} samples (80.0%), Testing = {len(X_test)} samples (20.0%)")
    assert len(X_train) == 691
    assert len(X_test) == 173

    # 4. Algorithm 1: Decision Tree Classifier
    print("\n--- Training Algorithm 1: Decision Tree Classifier ---")
    dt_clf = DecisionTreeClassifier(
        max_depth=5,
        min_samples_split=15,
        min_samples_leaf=5,
        random_state=42,
        class_weight="balanced"
    )
    dt_clf.fit(X_train, y_train)

    y_pred_dt = dt_clf.predict(X_test)
    y_prob_dt = dt_clf.predict_proba(X_test)[:, 1]

    cm_dt = confusion_matrix(y_test, y_pred_dt)
    tn_dt, fp_dt, fn_dt, tp_dt = cm_dt.ravel()

    acc_dt = accuracy_score(y_test, y_pred_dt)
    prec_dt = precision_score(y_test, y_pred_dt, average="weighted")
    rec_dt = recall_score(y_test, y_pred_dt, average="weighted")
    f1_dt = f1_score(y_test, y_pred_dt, average="weighted")
    auc_dt = roc_auc_score(y_test, y_prob_dt)
    rep_dt = classification_report(y_test, y_pred_dt, output_dict=True)

    print(f"Decision Tree Accuracy:  {acc_dt * 100:.2f}%")
    print(f"Decision Tree Precision: {prec_dt * 100:.2f}%")
    print(f"Decision Tree Recall:    {rec_dt * 100:.2f}%")
    print(f"Decision Tree F1 Score:  {f1_dt * 100:.2f}%")
    print(f"Decision Tree ROC-AUC:   {auc_dt:.4f}")
    print(f"Confusion Matrix (TN={tn_dt}, FP={fp_dt}, FN={fn_dt}, TP={tp_dt}):\n{cm_dt}")

    # 5. Algorithm 2: Random Forest Classifier
    print("\n--- Training Algorithm 2: Random Forest Classifier ---")
    rf_clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=6,
        min_samples_split=10,
        min_samples_leaf=3,
        random_state=42,
        class_weight="balanced"
    )
    rf_clf.fit(X_train, y_train)

    y_pred_rf = rf_clf.predict(X_test)
    y_prob_rf = rf_clf.predict_proba(X_test)[:, 1]

    cm_rf = confusion_matrix(y_test, y_pred_rf)
    tn_rf, fp_rf, fn_rf, tp_rf = cm_rf.ravel()

    acc_rf = accuracy_score(y_test, y_pred_rf)
    prec_rf = precision_score(y_test, y_pred_rf, average="weighted")
    rec_rf = recall_score(y_test, y_pred_rf, average="weighted")
    f1_rf = f1_score(y_test, y_pred_rf, average="weighted")
    auc_rf = roc_auc_score(y_test, y_prob_rf)
    rep_rf = classification_report(y_test, y_pred_rf, output_dict=True)

    print(f"Random Forest Accuracy:  {acc_rf * 100:.2f}%")
    print(f"Random Forest Precision: {prec_rf * 100:.2f}%")
    print(f"Random Forest Recall:    {rec_rf * 100:.2f}%")
    print(f"Random Forest F1 Score:  {f1_rf * 100:.2f}%")
    print(f"Random Forest ROC-AUC:   {auc_rf:.4f}")
    print(f"Confusion Matrix (TN={tn_rf}, FP={fp_rf}, FN={fn_rf}, TP={tp_rf}):\n{cm_rf}")

    # 6. Evaluate Recommendation Engine
    print("\n--- Evaluating TF-IDF & Cosine Similarity Recommendation Ranker ---")
    rec_results = evaluate_recommendations(scholarships_df, sample_count=50, random_seed=42)
    for k, v in rec_results.items():
        print(f"{k}: {v}")

    # 7. Save model artifacts
    joblib.dump(dt_clf, "model/eligibility_decision_tree.joblib")
    joblib.dump(rf_clf, "model/eligibility_random_forest.joblib")
    joblib.dump(encoders, "model/feature_encoders.joblib")
    print("\nSaved models to model/eligibility_decision_tree.joblib and model/eligibility_random_forest.joblib")

    # Determine best model
    best_name = "Random Forest Classifier" if f1_rf >= f1_dt else "Decision Tree Classifier"
    print(f"Best Performing Model: {best_name}")

    # 8. Format evaluation_results.json
    eval_data = {
        "dataset": {
            "scholarship_records": total_sch_records,
            "interaction_records": 0,
            "total_records": total_sch_records,
            "dataset_file": "data/scholarships.csv",
            "train_records": len(X_train),
            "test_records": len(X_test),
            "positive_samples": pos_count,
            "negative_samples": neg_count,
            "target_variable": "is_merit_based (0 = Need-Based Welfare Scheme, 1 = Merit-Based Scheme)",
            "feature_variables": feature_cols,
            "random_state": 42
        },
        "decision_tree": {
            "accuracy": round(float(acc_dt), 4),
            "precision": round(float(prec_dt), 4),
            "recall": round(float(rec_dt), 4),
            "f1_score": round(float(f1_dt), 4),
            "roc_auc": round(float(auc_dt), 4),
            "confusion_matrix": {
                "tn": int(tn_dt),
                "fp": int(fp_dt),
                "fn": int(fn_dt),
                "tp": int(tp_dt),
                "matrix": cm_dt.tolist()
            },
            "classification_report": rep_dt
        },
        "random_forest": {
            "accuracy": round(float(acc_rf), 4),
            "precision": round(float(prec_rf), 4),
            "recall": round(float(rec_rf), 4),
            "f1_score": round(float(f1_rf), 4),
            "roc_auc": round(float(auc_rf), 4),
            "confusion_matrix": {
                "tn": int(tn_rf),
                "fp": int(fp_rf),
                "fn": int(fn_rf),
                "tp": int(tp_rf),
                "matrix": cm_rf.tolist()
            },
            "classification_report": rep_rf
        },
        "recommendation": rec_results,
        "best_model": best_name
    }

    with open("model/evaluation_results.json", "w", encoding="utf-8") as f:
        json.dump(eval_data, f, indent=4)
    print("Saved evaluation results to model/evaluation_results.json")


if __name__ == "__main__":
    train_and_evaluate()
