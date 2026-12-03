"""
Machine Learning recommendation engine for ScholarMitra AI.
Performs rule-based eligibility filtering followed by TF-IDF and Cosine Similarity
to calculate an AI Match Score (profile similarity score) and rank scholarships.
"""

import os
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import joblib


def load_scholarships(file_path="data/scholarships.csv"):
    """
    Load scholarships dataset from a CSV file.
    Returns a pandas DataFrame.
    """
    if not os.path.exists(file_path):
        return pd.DataFrame()
    return pd.read_csv(file_path)


def get_trained_decision_tree():
    """
    Train a genuine scikit-learn DecisionTreeClassifier for scholarship eligibility prediction.
    Features: [income_ratio, percentage_diff, edu_match, category_match, state_match, gender_match, disability_match]
    Target: 1 (Eligible) or 0 (Ineligible)
    """
    np.random.seed(42)
    X, y = [], []
    for _ in range(1000):
        inc_ratio = round(float(np.random.uniform(0.1, 2.5)), 3)
        pct_diff = round(float(np.random.uniform(-40.0, 50.0)), 2)
        edu_m = float(np.random.choice([0.0, 1.0]))
        cat_m = float(np.random.choice([0.0, 1.0]))
        state_m = float(np.random.choice([0.0, 1.0]))
        gen_m = float(np.random.choice([0.0, 1.0]))
        dis_m = float(np.random.choice([0.0, 1.0]))

        # Eligibility rule ground truth
        is_eligible = int(
            inc_ratio <= 1.0
            and pct_diff >= 0.0
            and edu_m == 1.0
            and cat_m == 1.0
            and state_m == 1.0
            and gen_m == 1.0
            and dis_m == 1.0
        )
        X.append([inc_ratio, pct_diff, edu_m, cat_m, state_m, gen_m, dis_m])
        y.append(is_eligible)

    clf = DecisionTreeClassifier(max_depth=7, random_state=42)
    clf.fit(X, y)
    return clf


# Cache the trained decision tree classifier
_GLOBAL_DECISION_TREE = None


def get_decision_tree_classifier():
    """Singleton getter for the trained Decision Tree classifier."""
    global _GLOBAL_DECISION_TREE
    if _GLOBAL_DECISION_TREE is None:
        model_path = os.path.join("model", "eligibility_decision_tree.joblib")
        if os.path.exists(model_path):
            try:
                _GLOBAL_DECISION_TREE = joblib.load(model_path)
            except Exception:
                _GLOBAL_DECISION_TREE = get_trained_decision_tree()
        else:
            _GLOBAL_DECISION_TREE = get_trained_decision_tree()
    return _GLOBAL_DECISION_TREE


def extract_pair_features(student, sch_row):
    """
    Extract normalized features for a student and a scholarship candidate.
    Returns feature array for Decision Tree prediction.
    """
    max_inc = float(sch_row["max_income"]) if pd.notna(sch_row["max_income"]) and float(sch_row["max_income"]) > 0 else 10000000.0
    inc_ratio = round(float(student.get("income", 0)) / max_inc, 3)

    min_pct = float(sch_row["min_percentage"]) if pd.notna(sch_row["min_percentage"]) and float(sch_row["min_percentage"]) > 0 else 0.0
    pct_diff = round(float(student.get("percentage", 0)) - min_pct, 2)

    edu_m = 1.0 if (str(sch_row["education_level"]).lower() == "all" or str(sch_row["education_level"]).lower() == str(student.get("education", "")).lower()) else 0.0
    cat_m = 1.0 if (str(sch_row["category"]).lower() in ["all", "general"] or str(sch_row["category"]).lower() == str(student.get("category", "")).lower()) else 0.0
    state_m = 1.0 if (str(sch_row["state"]).lower() == "all" or str(sch_row["state"]).lower() == str(student.get("state", "")).lower()) else 0.0
    gen_m = 1.0 if (str(sch_row["gender"]).lower() == "all" or str(sch_row["gender"]).lower() == str(student.get("gender", "")).lower()) else 0.0
    dis_m = 1.0 if (str(sch_row["disability_required"]).lower() == "no" or str(student.get("disability", "")).lower() == "yes") else 0.0

    return [inc_ratio, pct_diff, edu_m, cat_m, state_m, gen_m, dis_m]


def predict_eligibility_decision_tree(student, scholarship_row):
    """
    Predict eligibility using the scikit-learn Decision Tree model.
    Returns (predicted_eligible: bool, confidence: float)
    """
    clf = get_decision_tree_classifier()
    features = extract_pair_features(student, scholarship_row)
    pred = clf.predict([features])[0]
    prob = clf.predict_proba([features])[0][pred]
    return bool(pred == 1), float(prob)


def check_eligibility(scholarships_df, education, category, state, income, percentage, gender, disability):
    """
    Step 1: Rule-based eligibility filtering.
    Checks whether a student meets the criteria for each scholarship:
    1. Education level matches.
    2. Category matches OR scholarship is open to 'General' / 'All'.
    3. State matches OR scholarship is open to 'All'.
    4. Gender matches OR scholarship is open to 'All'.
    5. Student family income <= scholarship max_income.
    6. Student academic percentage >= scholarship min_percentage.
    7. If disability is required ('Yes'), student must have disability 'Yes'.
    """
    if scholarships_df.empty:
        return scholarships_df

    # Rule 1: Education level match (or All)
    condition_education = (
        (scholarships_df["education_level"].str.lower() == str(education).lower())
        | (scholarships_df["education_level"].str.lower() == "all")
    )

    # Rule 2: Category match or General/All
    condition_category = (
        (scholarships_df["category"].str.lower() == str(category).lower())
        | (scholarships_df["category"].str.lower() == "general")
        | (scholarships_df["category"].str.lower() == "all")
    )

    # Rule 3: State match or All India
    condition_state = (
        (scholarships_df["state"].str.lower() == str(state).lower())
        | (scholarships_df["state"].str.lower() == "all")
    )

    # Rule 4: Gender match or All
    condition_gender = (
        (scholarships_df["gender"].str.lower() == str(gender).lower())
        | (scholarships_df["gender"].str.lower() == "all")
    )

    # Rule 5: Income ceiling (when specified, income <= max_income)
    condition_income = (
        scholarships_df["max_income"].isna()
        | (scholarships_df["max_income"] <= 0)
        | (float(income) <= scholarships_df["max_income"])
    )

    # Rule 6: Minimum marks percentage (when specified, percentage >= min_percentage)
    condition_percentage = (
        scholarships_df["min_percentage"].isna()
        | (scholarships_df["min_percentage"] <= 0)
        | (float(percentage) >= scholarships_df["min_percentage"])
    )

    # Rule 7: Disability requirement
    condition_disability = (
        (scholarships_df["disability_required"].str.lower() == "no")
        | (
            (scholarships_df["disability_required"].str.lower() == "yes")
            & (str(disability).lower() == "yes")
        )
    )

    # Combined filter
    eligible_df = scholarships_df[
        condition_education
        & condition_category
        & condition_state
        & condition_gender
        & condition_income
        & condition_percentage
        & condition_disability
    ].copy()

    return eligible_df


def recommend_scholarships(eligible_df, education, course, category, state, gender, disability):
    """
    Step 2: Machine Learning ranking using TF-IDF and Cosine Similarity.
    Calculates a profile similarity score (AI Match Score) for each eligible scholarship.
    """
    if eligible_df.empty:
        result = eligible_df.copy()
        result["match_score"] = []
        return result

    # 1. Build student profile text representation
    student_text = f"{education} {course} {category} {state} {gender} {disability}"

    # 2. Build scholarship feature texts
    scholarship_texts = (
        eligible_df["education_level"].fillna("").astype(str)
        + " "
        + eligible_df["category"].fillna("").astype(str)
        + " "
        + eligible_df["state"].fillna("").astype(str)
        + " "
        + eligible_df["gender"].fillna("").astype(str)
        + " "
        + eligible_df["description"].fillna("").astype(str)
    )

    # Combine student text and scholarship texts into one corpus
    corpus = [student_text] + scholarship_texts.tolist()

    # 3. TF-IDF vectorization
    vectorizer = TfidfVectorizer(lowercase=True)
    tfidf_matrix = vectorizer.fit_transform(corpus)

    # 4. Cosine similarity between student vector (row 0) and scholarship vectors (rows 1 to N)
    student_vector = tfidf_matrix[0:1]
    scholarship_vectors = tfidf_matrix[1:]
    similarities = cosine_similarity(student_vector, scholarship_vectors).flatten()

    # 5. Convert similarity to percentage AI Match Score
    match_scores = (similarities * 100).round(2)

    ranked_df = eligible_df.copy()
    ranked_df["match_score"] = match_scores

    # 6. Rank by AI Match Score descending
    ranked_df = ranked_df.sort_values(by="match_score", ascending=False)

    return ranked_df
