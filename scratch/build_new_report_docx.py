import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def create_report():
    doc = docx.Document()

    # Page Margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(33, 37, 41)

    # Title Page / Header
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("SCHOLARMITRA AI\n")
    title_run.font.size = Pt(24)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(30, 30, 79) # #1E1E4F

    sub_run = title_p.add_run("ML-Based Personalized Scholarship Recommendation System\n")
    sub_run.font.size = Pt(14)
    sub_run.font.bold = True
    sub_run.font.color.rgb = RGBColor(91, 78, 232) # #5B4EE8

    doc_type = title_p.add_run("PROJECT REPORT & MACHINE LEARNING EVALUATION\n")
    doc_type.font.size = Pt(12)
    doc_type.font.italic = True
    doc_type.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Metadata Card Table
    meta_table = doc.add_table(rows=5, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("Project Title:", "ScholarMitra AI — Scholarship Recommendation System"),
        ("Domain:", "Machine Learning, Natural Language Processing, EdTech"),
        ("Algorithms Evaluated:", "Decision Tree Classifier, Random Forest Classifier, TF-IDF + Cosine Similarity"),
        ("Dataset Scale:", "864 Scholarship Master Records | 1,500 ML Interaction Records"),
        ("Validation Status:", "80/20 Stratified Split (1,200 Train / 300 Test) | Seed: 42")
    ]
    for row_idx, (k, v) in enumerate(meta_data):
        row = meta_table.rows[row_idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(2.2)
        c1.width = Inches(4.3)
        c0.paragraphs[0].add_run(k).font.bold = True
        c1.paragraphs[0].add_run(v)
        set_cell_background(c0, "F1F5F9")
        set_cell_background(c1, "F8FAFC")
        set_cell_margins(c0, 60, 60, 100, 100)
        set_cell_margins(c1, 60, 60, 100, 100)

    doc.add_paragraph().paragraph_format.space_after = Pt(18)

    # 1. EXECUTIVE SUMMARY
    h1 = doc.add_heading("1. Executive Summary", level=1)
    h1.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "ScholarMitra AI is an end-to-end intelligent scholarship recommendation and eligibility verification system. "
        "The project integrates two cohesive analytical layers: (1) an empirical machine learning classification engine "
        "trained on a 1,500-interaction dataset to predict eligibility, and (2) an NLP content-based ranking engine "
        "using TF-IDF vectorization and Cosine Similarity to calculate a personalized AI Match Score (0–100%) across a catalog "
        "of 864 scholarship schemes representing 32 Indian States and Union Territories."
    )

    # 2. PROBLEM STATEMENT
    h2 = doc.add_heading("2. Problem Statement", level=1)
    h2.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "In India, hundreds of central, state, and private scholarship programs remain underutilized or overwhelmed by mismatched applications. "
        "The challenges addressed by this system include:"
    )
    p = doc.add_paragraph()
    p.add_run("• Information Fragmentation: ").font.bold = True
    p.add_run("Scholarship notifications are distributed across disconnected portals (National Scholarship Portal, UGC, AICTE, MahaDBT, SSP Karnataka, etc.).")
    p = doc.add_paragraph()
    p.add_run("• Multi-Factor Eligibility Barriers: ").font.bold = True
    p.add_run("Schemes impose complex joint requirements: family income ceilings, academic cutoffs, category reservations, state domiciles, gender criteria, and PwD mandates.")
    p = doc.add_paragraph()
    p.add_run("• Lack of Intelligent Match Scoring: ").font.bold = True
    p.add_run("Conventional portals offer only basic boolean search filters, failing to compute profile-to-scheme affinity for different degrees and engineering streams.")

    # 3. DATASET DESCRIPTION
    h3 = doc.add_heading("3. Dataset Description", level=1)
    h3.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "To ensure academic rigor and prevent confusion, the project maintains two distinct, decoupled datasets:"
    )

    doc.add_heading("A. Scholarship Master Catalog (data/scholarships.csv)", level=2)
    doc.add_paragraph(
        "• Source: Official portals including National Scholarship Portal (scholarships.gov.in), UGC (ugc.gov.in), AICTE (aicte-india.org), and State DBT Systems.\n"
        "• Total Records: 864 verified and curated scholarship opportunities.\n"
        "• Regional Coverage: 32 regions (Pan-India 'All' + 31 States & Union Territories).\n"
        "• Attributes (15 features): id, name, provider, education_level, category, state, gender, disability_required, max_income, min_percentage, benefit, deadline, documents, description, source_url.\n"
        "• Target Audience: School, Diploma/Polytechnic, Undergraduate, and Postgraduate students."
    )

    doc.add_heading("B. Student–Scholarship ML Interaction Dataset (data/student_scholarship_interactions.csv)", level=2)
    doc.add_paragraph(
        "• Size Constraint: Strictly limited to 1,500 records (assert len(interaction_df) <= 1500 verified).\n"
        "• Class Balance: 726 Eligible interactions (48.40%) vs 774 Ineligible interactions (51.60%).\n"
        "• Borderline Case Inclusion: Includes near-boundary incomes (e.g. ₹2,99,000 vs ₹3,01,000) and marks cutoffs (e.g. 59.5% vs 60.5%), single-feature mismatches, and multiple mismatches.\n"
        "• Feature Combinations: 1,500 unique records (0 duplicate feature rows).\n"
        "• Input Features (X): income_ratio, percentage_diff, education_match, category_match, state_match, gender_match, disability_match.\n"
        "• Target Variable (y): is_eligible (0 = Ineligible, 1 = Eligible). Zero target leakage."
    )

    # 4. ALGORITHM & METHODOLOGY
    h4 = doc.add_heading("4. Algorithm & Methodology", level=1)
    h4.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "The project formulates eligibility verification as a supervised binary classification task and scheme ranking as an unsupervised NLP recommendation task."
    )
    doc.add_paragraph(
        "1. Decision Tree Classifier: Chosen for its transparent, rule-based decision logic that mirrors statutory government criteria. Evaluated with max_depth=4, min_samples_split=20, min_samples_leaf=10, and balanced class weights to prevent overfitting.\n"
        "2. Random Forest Classifier: Chosen as an ensemble benchmark (100 trees, max_depth=6) to minimize variance and handle complex interactions among borderline financial and academic features.\n"
        "3. TF-IDF & Cosine Similarity: Used to vectorize student background strings and scheme descriptions into an inner product vector space, computing the AI Match Score (0–100%)."
    )

    # 5. IMPLEMENTATION
    h5 = doc.add_heading("5. Implementation", level=1)
    h5.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "• Train/Test Split: 80% Training (1,200 samples) and 20% Testing (300 samples) using stratified sampling with random_state=42.\n"
        "• Data Leakage Prevention: Features contain only normalized comparison ratios; no duplicate records exist across train and test partitions.\n"
        "• Training Pipeline: Automated via model/train_eval.py, saving trained model artifacts (.joblib) and empirical metrics to model/evaluation_results.json.\n"
        "• User Interface: Built in Streamlit (app.py) with SQLite database (database/scholarmitra.db) supporting student registration, profile management, ML analysis, and application status tracking."
    )

    # 6. RESULTS
    h6 = doc.add_heading("6. Results: Algorithm Comparison", level=1)
    h6.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph("Empirical results evaluated on the held-out test partition (300 samples: 155 Ineligible, 145 Eligible):")

    # Results Table
    res_table = doc.add_table(rows=12, cols=4)
    res_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Evaluation Metric", "Decision Tree (depth=4)", "Random Forest (depth=6)", "Best Performing"]
    for col_idx, h in enumerate(headers):
        cell = res_table.rows[0].cells[col_idx]
        cell.paragraphs[0].add_run(h).font.bold = True
        set_cell_background(cell, "1E1E4F")
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, 80, 80, 100, 100)

    rows_data = [
        ("Accuracy", "93.00%", "97.33%", "Random Forest (+4.33%)"),
        ("Precision (Weighted)", "93.89%", "97.47%", "Random Forest (+3.58%)"),
        ("Recall (Weighted)", "93.00%", "97.33%", "Random Forest (+4.33%)"),
        ("F1-Score (Weighted)", "92.98%", "97.33%", "Random Forest (+4.35%)"),
        ("ROC-AUC Score", "0.9323", "0.9738", "Random Forest (+0.0415)"),
        ("True Negatives (TN)", "134", "147", "Random Forest (+13 TN)"),
        ("False Positives (FP)", "21", "8", "Random Forest (-13 FP)"),
        ("False Negatives (FN)", "0", "0", "Tied (Zero Type II Error)"),
        ("True Positives (TP)", "145", "145", "Tied (100% Sensitivity)"),
        ("Specificity (TNR)", "86.45%", "94.84%", "Random Forest (+8.39%)"),
        ("False Positive Rate (FPR)", "13.55%", "5.16%", "Random Forest (-8.39%)")
    ]

    for row_idx, r_data in enumerate(rows_data):
        row = res_table.rows[row_idx + 1]
        for col_idx, val in enumerate(r_data):
            cell = row.cells[col_idx]
            run = cell.paragraphs[0].add_run(val)
            if col_idx == 0:
                run.font.bold = True
            if col_idx == 3:
                run.font.bold = True
                run.font.color.rgb = RGBColor(16, 185, 129)
            set_cell_background(cell, "F8FAFC" if row_idx % 2 == 0 else "FFFFFF")
            set_cell_margins(cell, 60, 60, 100, 100)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # 7. PERFORMANCE EVALUATION
    h7 = doc.add_heading("7. Performance Evaluation & Confusion Matrices", level=1)
    h7.runs[0].font.color.rgb = RGBColor(30, 30, 79)

    doc.add_heading("A. Confusion Matrix Breakdown", level=2)
    doc.add_paragraph(
        "• Decision Tree Confusion Matrix (TN=134, FP=21, FN=0, TP=145):\n"
        "  - The 21 false positives stem from strict depth limitations on borderline financial boundaries (e.g. income within 2-4% of limit).\n"
        "  - Specificity achieved: 86.45% | False Positive Rate: 13.55% | False Negative Rate: 0.00%.\n\n"
        "• Random Forest Confusion Matrix (TN=147, FP=8, FN=0, TP=145):\n"
        "  - The ensemble resolved 13 of the 21 borderline boundary errors, reducing false positives to only 8.\n"
        "  - Specificity achieved: 94.84% | False Positive Rate: 5.16% | False Negative Rate: 0.00%."
    )

    doc.add_heading("B. Recommendation Engine Ranking Metrics (TF-IDF & Cosine Similarity)", level=2)
    doc.add_paragraph(
        "Evaluated on candidate student profiles across the 864-scholarship repository:\n"
        "• Hit Rate @ 5: 50.59% (More than half of queries surface an eligible scholarship within top 5 positions)\n"
        "• Hit Rate @ 10: 71.76% (Nearly three-quarters surface an eligible scholarship within top 10 positions)\n"
        "• Precision @ 5: 19.06% | Precision @ 10: 15.76%\n"
        "• Recall @ 10: 21.14%\n"
        "• Mean Reciprocal Rank (MRR @ 10): 0.4136 (First relevant scheme retrieved at an average rank of ~2.4)"
    )

    # 8. CONCLUSION
    h8 = doc.add_heading("8. Conclusion", level=1)
    h8.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    doc.add_paragraph(
        "1. Dataset Separation & Realism: Successfully separated the 864-scheme scholarship master repository from the 1,500-sample student interaction dataset, embedding rich borderline boundary cases.\n"
        "2. Superior Algorithm: The Random Forest Classifier emerged as the best model, achieving 97.33% test accuracy, 97.33% F1-score, and 0.9738 ROC-AUC with zero false negatives (100% recall).\n"
        "3. Hybrid Architecture Value: Coupling supervised eligibility classification with NLP content-based recommendation guarantees legal criteria compliance while delivering personalized relevance ranking.\n"
        "4. Application Stability: Complete web portal features, user profiles, SQLite database isolation, and the dedicated 'ML Evaluation' dashboard are functioning seamlessly."
    )

    # 9. REFERENCES
    h9 = doc.add_heading("9. References", level=1)
    h9.runs[0].font.color.rgb = RGBColor(30, 30, 79)
    refs = [
        "Pedregosa, F., Varoquaux, G., Gramfort, A., et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825-2830.",
        "Breiman, L. (2001). Random Forests. Machine Learning, 45(1), 5-32.",
        "Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. Information Processing & Management, 24(5), 513-523.",
        "Ricci, F., Rokach, L., & Shapira, B. (2015). Recommender Systems Handbook. Springer US.",
        "National Scholarship Portal (NSP), Government of India: https://scholarships.gov.in/",
        "University Grants Commission (UGC), New Delhi: https://www.ugc.gov.in/",
        "All India Council for Technical Education (AICTE): https://www.aicte-india.org/",
        "MahaDBT Portal, Government of Maharashtra: https://mahadbt.maharashtra.gov.in/"
    ]
    for r in refs:
        p_ref = doc.add_paragraph()
        p_ref.add_run(r)

    # Save to New_Report.docx
    doc.save("New_Report.docx")
    print("Successfully generated New_Report.docx")

if __name__ == "__main__":
    create_report()
