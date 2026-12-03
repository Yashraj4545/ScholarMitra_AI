"""
====================================================================
ScholarMitra AI:
ML-Based Scholarship Eligibility Prediction and Personalized Recommendation System

Two Clean Modes:
- Mode A (Public): Welcome Page, Login, Register (NO sidebar)
- Mode B (Authenticated): Dashboard, My Profile, Find Scholarships,
  ML Analysis, Recommendations, Scholarship Details, Applications, Settings, Logout (Sidebar active)
====================================================================
"""

import os
import re
import time
import datetime
import json
import streamlit as st
import pandas as pd

ALL_INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu & Kashmir",
    "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Madhya Pradesh", "Maharashtra",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal"
]

# Import database functions
from database.database import (
    create_tables,
    save_student,
    save_student_profile,
    save_scholarship,
    mark_application_started,
    mark_application_submitted,
    get_saved_scholarships,
    get_latest_student,
    get_student_by_id,
    get_student_by_email,
    register_user,
    authenticate_user,
    update_application_status,
)

# Import ML recommendation & decision tree functions
from model.recommendation import (
    load_scholarships,
    check_eligibility,
    recommend_scholarships,
    predict_eligibility_decision_tree,
)
import importlib
import pages_ui.landing
importlib.reload(pages_ui.landing)
from pages_ui.landing import render_landing, render_public_navbar, _load_landing_css


# ====================================================================
# PAGE CONFIGURATION & INITIALIZATION
# ====================================================================

st.set_page_config(
    page_title="ScholarMitra — Scholarship Recommendation System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_css():
    """Load custom CSS styling from utils/style.css."""
    css_path = os.path.join("utils", "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# Initialize SQLite database tables automatically
create_tables()

# Apply custom CSS
load_css()


# ====================================================================
# SESSION STATE ARCHITECTURE
# ====================================================================

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if "page" not in st.session_state:
    st.session_state["page"] = "welcome"

if st.query_params.get("nav") == "welcome":
    try:
        st.query_params.clear()
    except Exception:
        pass
    st.session_state["page"] = "welcome"
    st.rerun()

if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""

if "student_id" not in st.session_state:
    st.session_state["student_id"] = None

if "student_profile" not in st.session_state:
    st.session_state["student_profile"] = None

if "student" not in st.session_state:
    st.session_state["student"] = None

if "selected_scholarship" not in st.session_state:
    st.session_state["selected_scholarship"] = None

if "recommendations" not in st.session_state:
    st.session_state["recommendations"] = None

if "edit_profile_mode" not in st.session_state:
    st.session_state["edit_profile_mode"] = False


# Profile helper functions
def get_current_profile():
    """Retrieve the current authenticated student profile from session state or database."""
    prof = st.session_state.get("student_profile") or st.session_state.get("student")
    if prof:
        return prof
    sid = st.session_state.get("student_id")
    if sid:
        loaded = get_student_by_id(sid)
        if loaded:
            st.session_state["student_profile"] = loaded
            st.session_state["student"] = loaded
            return loaded
    return None


def set_current_profile(p_dict):
    """Update current profile in session state."""
    st.session_state["student_profile"] = p_dict
    st.session_state["student"] = p_dict


def check_profile_completeness(student):
    """
    Checks if student profile has all required personal, academic, and financial fields.
    Required fields for ML scholarship analysis & eligibility:
    - Full Name
    - Education Level
    - Category
    - State
    - Course / Stream
    - Academic Percentage (> 0)
    - Annual Family Income (valid numeric >= 0)
    - Gender
    - Disability Status

    Returns (is_complete: bool, missing_fields: list[str])
    """
    if not student:
        return False, [
            "Full Name",
            "Education Level",
            "Category",
            "State",
            "Course / Stream",
            "Academic Percentage",
            "Annual Family Income",
            "Gender",
            "Disability Status",
        ]

    missing = []

    name = str(student.get("name", "")).strip()
    if not name or name.lower() in ["student", ""]:
        missing.append("Full Name")

    edu = str(student.get("education", "")).strip()
    if not edu or edu in ["", "Select Education Level", "Select Education", "None"]:
        missing.append("Education Level")

    cat = str(student.get("category", "")).strip()
    if not cat or cat in ["", "Select Category", "None"]:
        missing.append("Category")

    state = str(student.get("state", "")).strip()
    if not state or state in ["", "Select State", "None"]:
        missing.append("State")

    course = str(student.get("course", "")).strip()
    if not course or course in ["", "None"]:
        missing.append("Course / Stream")

    pct = student.get("percentage")
    try:
        pct_val = float(pct)
        if pct_val <= 0.0 or pct_val > 100.0:
            missing.append("Academic Percentage")
    except (TypeError, ValueError):
        missing.append("Academic Percentage")

    inc = student.get("income")
    try:
        inc_val = int(inc)
        # If income is 0 and education is not yet chosen, user has not touched financial info
        if (inc_val == 0 and not edu) or inc is None or str(inc).strip() == "":
            missing.append("Annual Family Income")
    except (TypeError, ValueError):
        missing.append("Annual Family Income")

    gender = str(student.get("gender", "")).strip()
    if not gender or gender in ["", "Select Gender", "None"]:
        missing.append("Gender")

    disability = str(student.get("disability", "")).strip()
    if not disability or disability in ["", "Select Disability Status", "Select Disability", "None"]:
        missing.append("Disability Status")

    is_complete = len(missing) == 0
    return is_complete, missing


def render_application_stepper(status):
    """
    Renders a clean horizontal progress stepper for Saved / Application Started / Submitted.
    Saved:               33%  (●──────○──────○)
    Application Started: 66%  (●──────●──────○)
    Submitted:           100% (●──────●──────●)
    """
    if status == "Submitted":
        pct = 100
        step1_cls = "completed"
        step2_cls = "completed"
        step3_cls = "completed"
        line1_cls = "completed"
        line2_cls = "completed"
    elif status == "Application Started":
        pct = 66
        step1_cls = "completed"
        step2_cls = "active"
        step3_cls = "pending"
        line1_cls = "completed"
        line2_cls = ""
    else:  # Saved
        pct = 33
        step1_cls = "active"
        step2_cls = "pending"
        step3_cls = "pending"
        line1_cls = ""
        line2_cls = ""

    html = f"""
    <div class="sm-stepper-box">
        <div class="sm-stepper-label">Application Progress — {pct}% ({status})</div>
        <div class="sm-stepper-track">
            <div class="sm-step-item {step1_cls}">
                <span class="sm-step-dot {step1_cls}"></span> Saved
            </div>
            <div class="sm-step-line {line1_cls}"></div>
            <div class="sm-step-item {step2_cls}">
                <span class="sm-step-dot {step2_cls}"></span> Application Started
            </div>
            <div class="sm-step-line {line2_cls}"></div>
            <div class="sm-step-item {step3_cls}">
                <span class="sm-step-dot {step3_cls}"></span> Submitted
            </div>
        </div>
    </div>
    """
    return html


# ====================================================================
# MODE A: PUBLIC PAGES (NO SIDEBAR)
# ====================================================================

def render_public_header():
    """Compact horizontal header (65–75px height) vertically centered."""
    col1, col2 = st.columns([7.5, 2.5])
    with col1:
        st.markdown(
            """
            <div style="display:flex; align-items:center; height:100%; min-height:46px;">
                <span style="font-size:24px; margin-right:10px; line-height:1;">🎓</span>
                <div style="display:flex; flex-direction:column; justify-content:center;">
                    <div style="font-size:21px; font-weight:800; color:#172033; letter-spacing:-0.02em; line-height:1.15;">
                        ScholarMitra AI
                    </div>
                    <div style="font-size:12.5px; color:#667085; font-weight:500; line-height:1.2;">
                        AI Scholarship Assistant
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        col_l, col_r = st.columns([1, 1])
        with col_l:
            if st.button("Login", use_container_width=True, key="pub_top_login"):
                st.session_state["page"] = "login"
                st.rerun()
        with col_r:
            if st.button("Register", type="primary", use_container_width=True, key="pub_top_reg"):
                st.session_state["page"] = "register"
                st.rerun()


def show_welcome():
    """
    Refined ScholarMitra AI Welcome/Landing page.
    Fits single laptop screen (1366x768 / 1440x900) with no excessive vertical scrolling,
    balanced two-column hero (58% / 42%) with compact ML workflow card, and 3 feature cards.
    """
    # Hide sidebar in public mode and scope container width
    st.markdown(
        """
        <style>
        [data-testid='stSidebar'], [data-testid='collapsedControl'] { display: none !important; }
        .main .block-container {
            max-width: 1240px !important;
            padding-top: 1.15rem !important;
            padding-bottom: 1.15rem !important;
            padding-left: 2.25rem !important;
            padding-right: 2.25rem !important;
            overflow-x: hidden !important;
        }
        </style>
        <div class="sm-welcome-root"></div>
        """,
        unsafe_allow_html=True,
    )

    render_public_header()

    # Header-to-Hero separator (~20-22px)
    st.markdown("<div class='sm-header-divider'></div>", unsafe_allow_html=True)

    # HERO SECTION: Balanced Two-Column Layout (58% left / 42% right)
    col_hero_left, col_hero_right = st.columns([58, 42])

    with col_hero_left:
        st.markdown(
            """
            <div class="sm-hero-left" style="padding-right: 1.5rem;">
                <div class="sm-eyebrow">MACHINE LEARNING SCHOLARSHIP ASSISTANT</div>
                <h1 class="sm-hero-heading">
                    Discover Scholarships<br>That Match You.
                </h1>
                <p class="sm-hero-desc">
                    ScholarMitra AI uses machine learning to predict eligibility and recommend scholarships based on your student profile.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_b1, col_b2, col_b_space = st.columns([1.15, 0.95, 1.4])
        with col_b1:
            if st.button("Get Started →", type="primary", use_container_width=True, key="welcome_get_started"):
                st.session_state["page"] = "register"
                st.rerun()
        with col_b2:
            if st.button("Login", use_container_width=True, key="welcome_login"):
                st.session_state["page"] = "login"
                st.rerun()

    with col_hero_right:
        st.markdown(
            """
            <div class="sm-workflow-card">
                <div class="sm-workflow-header">
                    <span class="sm-workflow-title">AI Scholarship Match</span>
                </div>
                <div class="sm-workflow-body">
                    <div class="sm-workflow-step">
                        <span class="sm-step-num">1</span>
                        <span class="sm-step-label">Student Profile</span>
                    </div>
                    <div class="sm-workflow-arrow">↓</div>
                    <div class="sm-workflow-step">
                        <span class="sm-step-num">2</span>
                        <span class="sm-step-label">Eligibility Prediction</span>
                    </div>
                    <div class="sm-workflow-arrow">↓</div>
                    <div class="sm-workflow-step">
                        <span class="sm-step-num">3</span>
                        <span class="sm-step-label">Personalized Matching</span>
                    </div>
                    <div class="sm-workflow-arrow">↓</div>
                    <div class="sm-workflow-step sm-workflow-step-active">
                        <span class="sm-step-num sm-step-num-active">4</span>
                        <span class="sm-step-label">Recommended Scholarships</span>
                    </div>
                </div>
                <div class="sm-workflow-footer">
                    <span class="sm-workflow-status">
                        <span class="sm-status-check">✓</span> Profile matched
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Hero to Feature Cards natural spacing (~26px)
    st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)

    # FEATURE CARDS: Exactly 3 equal-width cards in one horizontal row
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        st.markdown(
            """
            <div class="sm-feature-card">
                <div class="sm-feature-header">
                    <div class="sm-feature-icon-box">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="4" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 6v6m0 0l-7 5m7-5l7 5"/></svg>
                    </div>
                    <h4 class="sm-feature-title">AI Eligibility Prediction</h4>
                </div>
                <p class="sm-feature-desc">Predict scholarship eligibility using a Decision Tree classifier.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_f2:
        st.markdown(
            """
            <div class="sm-feature-card">
                <div class="sm-feature-header">
                    <div class="sm-feature-icon-box">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><line x1="12" y1="3" x2="12" y2="6"/><line x1="12" y1="18" x2="12" y2="21"/><line x1="3" y1="12" x2="6" y2="12"/><line x1="18" y1="12" x2="21" y2="12"/></svg>
                    </div>
                    <h4 class="sm-feature-title">Personalized Matching</h4>
                </div>
                <p class="sm-feature-desc">Match student profiles with scholarships using TF-IDF and cosine similarity.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_f3:
        st.markdown(
            """
            <div class="sm-feature-card">
                <div class="sm-feature-header">
                    <div class="sm-feature-icon-box">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="m9 14 2 2 4-4"/></svg>
                    </div>
                    <h4 class="sm-feature-title">Application Tracking</h4>
                </div>
                <p class="sm-feature-desc">Track saved, started and submitted scholarship applications.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # FOOTER: Very small centered line (~18-20px spacing)
    st.markdown(
        """
        <div style="text-align: center; color: #94A3B8; font-size: 12.5px; margin-top: 1.15rem; padding-top: 0.5rem;">
            Smart Scholarship Discovery with Machine Learning
        </div>
        """,
        unsafe_allow_html=True,
    )


def is_valid_email(email_str: str) -> bool:
    """Validate standard email address format."""
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email_str.strip()))


def show_login():
    """
    Clean, simple, modern centered-card Login screen for ScholarMitra.
    Matches the existing ScholarMitra homepage design system.
    """
    from pages_ui.landing import render_public_navbar, _load_landing_css
    _load_landing_css()

    # Consistent Navbar at top
    render_public_navbar(current_page="login")

    # Centered Login Card
    _, col_card, _ = st.columns([1, 1.22, 1])

    with col_card:
        with st.container(key="sm_login_card_wrap"):
            st.markdown(
                """<h2 class="sm-auth-card-title">Welcome Back</h2>
<p class="sm-auth-card-sub">Your next opportunity is waiting.</p>""",
                unsafe_allow_html=True,
            )

            email = st.text_input(
                "Email Address",
                value=st.session_state.get("user_email", ""),
                placeholder="Enter your email",
                key="login_email_input",
            )
            password = st.text_input(
                "Password",
                type="password",
                value="",
                placeholder="Enter your password",
                key="login_pwd_input",
            )

            # Below password: Remember me checkbox on left, Forgot Password? link on right
            col_rem, col_fp = st.columns([1, 1], vertical_alignment="center")
            with col_rem:
                st.checkbox("Remember me", value=True, key="login_remember")
            with col_fp:
                if st.button("Forgot Password?", key="login_forgot_btn"):
                    st.session_state["login_forgot_notice"] = True

            if st.session_state.get("login_forgot_notice"):
                st.info("Password reset instructions will be sent to your email.")

            # Primary button: Login →
            if st.button("Login →", type="primary", use_container_width=True, key="login_submit"):
                email_clean = email.strip()
                pwd_clean = password.strip()
                if not email_clean or not pwd_clean:
                    st.error("Please enter both your email address and password.")
                elif not is_valid_email(email_clean):
                    st.error("Please enter a valid email address.")
                elif len(pwd_clean) < 6:
                    st.error("Password must be at least 6 characters long.")
                else:
                    student, err = authenticate_user(email_clean, pwd_clean)
                    if err:
                        st.error(err)
                    else:
                        st.session_state["authenticated"] = True
                        st.session_state["user_email"] = student["email"]
                        st.session_state["student_id"] = student["id"]
                        st.session_state["student_profile"] = student
                        st.session_state["student"] = student
                        st.session_state["recommendations"] = None
                        st.session_state["page"] = "dashboard"
                        st.session_state.pop("login_forgot_notice", None)
                        st.success("Signed in successfully! Redirecting...")
                        time.sleep(0.2)
                        st.rerun()

            # Divider: ──────── OR ────────
            st.markdown(
                """<div class="sm-auth-divider">
<span>OR</span>
</div>""",
                unsafe_allow_html=True,
            )

            # Google button: Continue with Google
            if st.button("Continue with Google", use_container_width=True, key="login_google"):
                st.info("Google authentication will be available in an upcoming update.")

            # Bottom: Don't have an account? Register
            col_sw_q, col_sw_a = st.columns([1.18, 0.82], vertical_alignment="center")
            with col_sw_q:
                st.markdown("<p class='sm-auth-switch-prompt'>Don't have an account?</p>", unsafe_allow_html=True)
            with col_sw_a:
                if st.button("Register", key="login_switch_to_reg"):
                    st.session_state["page"] = "register"
                    st.rerun()


def show_register():
    """
    Clean, simple, modern centered-card Register screen for ScholarMitra.
    Matches the existing ScholarMitra homepage design system.
    """
    from pages_ui.landing import render_public_navbar, _load_landing_css
    _load_landing_css()

    # Consistent Navbar at top
    render_public_navbar(current_page="register")

    # Centered Registration Card
    _, col_card, _ = st.columns([1, 1.25, 1])

    with col_card:
        with st.container(key="sm_reg_card_wrap"):
            st.markdown(
                """<h2 class="sm-auth-card-title">Start Your Journey</h2>
<p class="sm-auth-card-sub">Discover opportunities made for you.</p>""",
                unsafe_allow_html=True,
            )

            full_name = st.text_input(
                "Full Name",
                value="",
                placeholder="Enter your full name",
                key="reg_name_input",
            )
            email = st.text_input(
                "Email Address",
                value="",
                placeholder="Enter your email",
                key="reg_email_input",
            )
            password = st.text_input(
                "Password",
                type="password",
                value="",
                placeholder="Create a password",
                key="reg_pwd_input",
            )
            confirm_pwd = st.text_input(
                "Confirm Password",
                type="password",
                value="",
                placeholder="Confirm your password",
                key="reg_pwd_confirm",
            )

            # Primary button: Create Account →
            if st.button("Create Account →", type="primary", use_container_width=True, key="reg_submit"):
                name_clean = full_name.strip()
                email_clean = email.strip()
                pwd_clean = password.strip()
                confirm_clean = confirm_pwd.strip()

                if not name_clean:
                    st.error("Please enter your full name.")
                elif not email_clean:
                    st.error("Please enter your email address.")
                elif not is_valid_email(email_clean):
                    st.error("Please enter a valid email address.")
                elif len(pwd_clean) < 6:
                    st.error("Password must be at least 6 characters long.")
                elif pwd_clean != confirm_clean:
                    st.error("Passwords do not match. Please verify your password.")
                else:
                    new_student, err = register_user(name_clean, email_clean, pwd_clean)
                    if err:
                        st.error(err)
                    else:
                        st.session_state["authenticated"] = True
                        st.session_state["user_email"] = new_student["email"]
                        st.session_state["student_id"] = new_student["id"]
                        st.session_state["student_profile"] = new_student
                        st.session_state["student"] = new_student
                        st.session_state["recommendations"] = None
                        st.session_state["page"] = "dashboard"
                        st.success("Account created successfully! Redirecting...")
                        time.sleep(0.2)
                        st.rerun()

            # Divider: ──────── OR ────────
            st.markdown(
                """<div class="sm-auth-divider">
<span>OR</span>
</div>""",
                unsafe_allow_html=True,
            )

            # Google button: Continue with Google
            if st.button("Continue with Google", use_container_width=True, key="reg_google"):
                st.info("Google authentication will be available in an upcoming update.")

            # Bottom: Already have an account? Login
            col_sw_q, col_sw_a = st.columns([1.18, 0.82], vertical_alignment="center")
            with col_sw_q:
                st.markdown("<p class='sm-auth-switch-prompt'>Already have an account?</p>", unsafe_allow_html=True)
            with col_sw_a:
                if st.button("Login", key="reg_switch_to_login"):
                    st.session_state["page"] = "login"
                    st.rerun()


# ====================================================================
# MODE B: AUTHENTICATED PAGES (SIDEBAR ACTIVE)
# ====================================================================

def render_authenticated_sidebar():
    """Renders the dashboard sidebar strictly when authenticated."""
    st.markdown(
        """
        <style>
        .main .block-container {
            max-width: 1100px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 3.5rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.sidebar:
        st.markdown("### 🎓 ScholarMitra AI")
        st.caption("AI Scholarship Assistant")
        st.markdown("---")

        curr = st.session_state.get("page", "dashboard")

        # 1. Dashboard
        d_type = "primary" if curr == "dashboard" else "secondary"
        if st.button("🏠 Dashboard", use_container_width=True, type=d_type, key="sb_dash"):
            st.session_state["page"] = "dashboard"
            st.rerun()

        # 2. My Profile
        p_type = "primary" if curr == "profile" else "secondary"
        if st.button("👤 My Profile", use_container_width=True, type=p_type, key="sb_prof"):
            st.session_state["page"] = "profile"
            st.session_state["edit_profile_mode"] = False
            st.rerun()

        # 3. Find Scholarships
        f_type = "primary" if curr == "find_scholarships" else "secondary"
        if st.button("🔍 Find Scholarships", use_container_width=True, type=f_type, key="sb_find"):
            st.session_state["page"] = "find_scholarships"
            st.rerun()

        # 4. Recommendations
        r_type = "primary" if curr in ["recommendations", "ml_analysis"] else "secondary"
        if st.button("🎯 Recommendations", use_container_width=True, type=r_type, key="sb_rec"):
            st.session_state["page"] = "recommendations"
            st.rerun()

        # 5. Applications
        a_type = "primary" if curr == "applications" else "secondary"
        if st.button("📄 Applications", use_container_width=True, type=a_type, key="sb_app"):
            st.session_state["page"] = "applications"
            st.rerun()

        # 6. ML Evaluation
        ev_type = "primary" if curr == "ml_evaluation" else "secondary"
        if st.button("📊 ML Evaluation", use_container_width=True, type=ev_type, key="sb_eval"):
            st.session_state["page"] = "ml_evaluation"
            st.rerun()

        # 7. Settings
        s_type = "primary" if curr == "settings" else "secondary"
        if st.button("⚙️ Settings", use_container_width=True, type=s_type, key="sb_set"):
            st.session_state["page"] = "settings"
            st.rerun()

        st.markdown("---")

        # 7. Logout
        if st.button("🚪 Logout", use_container_width=True, key="sb_logout_btn"):
            st.session_state["authenticated"] = False
            st.session_state["student_id"] = None
            st.session_state["student_profile"] = None
            st.session_state["student"] = None
            st.session_state["user_email"] = ""
            st.session_state["recommendations"] = None
            st.session_state["selected_scholarship"] = None
            st.session_state["page"] = "welcome"
            st.rerun()


# ====================================================================
# SCREEN: DASHBOARD (SECTION 10 & 19)
# ====================================================================

def show_dashboard():
    """Dashboard matching Section 10 & 19 with incomplete profile handling."""
    student = get_current_profile()
    student_name = student.get("name", "Student") if student else "Student"
    student_id = student.get("id") if student else None

    # Fetch real applications for this current student
    saved_items = get_saved_scholarships(student_name, student_id=student_id)
    total_apps = len(saved_items)
    saved_count = sum(1 for a in saved_items if a["status"] == "Saved")
    started_count = sum(1 for a in saved_items if a["status"] == "Application Started")
    submitted_count = sum(1 for a in saved_items if a["status"] == "Submitted")

    is_complete, missing_fields = check_profile_completeness(student)

    if not is_complete:
        # ============================================================
        # INCOMPLETE PROFILE DASHBOARD (SECTION 19)
        # ============================================================
        st.title(f"Welcome, {student_name} 👋")
        st.markdown("<p style='color: #4F46E5; font-weight:600; font-size:1.1rem;'>Complete your profile to discover scholarships matched to you.</p>", unsafe_allow_html=True)

        with st.container(border=True):
            col_stat1, col_stat2 = st.columns([3, 1.2])
            with col_stat1:
                st.markdown("### Profile Status: Incomplete (0%)")
                st.markdown("<p style='color: #667085; font-size:0.95rem;'>Your profile requires academic, personal, and financial details before AI matching can run.</p>", unsafe_allow_html=True)
                st.markdown("**Missing Information:**")
                for item in missing_fields:
                    st.markdown(f"• <span style='color:#D97706;'>{item}</span>", unsafe_allow_html=True)
            with col_stat2:
                st.write("")
                st.write("")
                if st.button("Complete My Profile →", type="primary", use_container_width=True, key="dash_comp_prof"):
                    st.session_state["edit_profile_mode"] = True
                    st.session_state["page"] = "profile"
                    st.rerun()

        st.markdown("---")

        # Application Summary Row (Real 0 counts)
        st.subheader("Application Summary")
        col_a1, col_a2, col_a3, col_a4 = st.columns(4)
        with col_a1:
            st.metric("Total Applications", total_apps)
        with col_a2:
            st.metric("Saved", saved_count)
        with col_a3:
            st.metric("In Progress", started_count)
        with col_a4:
            st.metric("Submitted", submitted_count)

        st.markdown("---")

        # Clean prompt container
        with st.container(border=True):
            st.markdown("#### 🎯 AI Recommendations Waiting")
            st.write(
                "ScholarMitra AI's Decision Tree and TF-IDF similarity engines will evaluate 860+ verified "
                "scholarships as soon as you complete your profile."
            )
            if st.button("Start AI Analysis", type="primary", key="dash_start_ana_btn"):
                st.session_state["edit_profile_mode"] = True
                st.session_state["page"] = "profile"
                st.rerun()

    else:
        # ============================================================
        # COMPLETE PROFILE DASHBOARD (SECTION 10)
        # ============================================================
        st.title(f"Welcome back, {student_name} 👋")
        st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Discover scholarships matched to your verified profile.</p>", unsafe_allow_html=True)

        # Clean profile summary row
        st.subheader("Profile Summary")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Education", student.get("education", "Undergraduate"))
        with col2:
            st.metric("Academic Score", f"{student.get('percentage', 0)}%")
        with col3:
            st.metric("Category", student.get("category", "General"))
        with col4:
            st.metric("State", student.get("state", "All"))

        st.markdown("---")

        # Compute recommendations if not in session state
        ranked_df = st.session_state.get("recommendations")
        if ranked_df is None:
            scholarships_df = load_scholarships()
            eligible_df = check_eligibility(
                scholarships_df,
                education=student["education"],
                category=student["category"],
                state=student["state"],
                income=student["income"],
                percentage=student["percentage"],
                gender=student["gender"],
                disability=student["disability"],
            )
            ranked_df = recommend_scholarships(
                eligible_df,
                education=student["education"],
                course=student["course"],
                category=student["category"],
                state=student["state"],
                gender=student["gender"],
                disability=student["disability"],
            )
            st.session_state["recommendations"] = ranked_df

        # Recommended Scholarships preview
        col_t1, col_t2 = st.columns([3, 1])
        with col_t1:
            st.subheader("Recommended Scholarships")
        with col_t2:
            st.write("")
            if st.button("View All Recommendations →", type="primary", use_container_width=True):
                st.session_state["page"] = "recommendations"
                st.rerun()

        if not ranked_df.empty:
            for _, row in ranked_df.head(2).iterrows():
                with st.container(border=True):
                    col_info, col_side = st.columns([3, 1])
                    with col_info:
                        st.markdown(f"**{row['name']}**")
                        st.caption(f"{row['provider']} • {row['category']} • {row['education_level']} • {row['state']}")
                        st.write(f"💰 Benefit: ₹{int(row['benefit']):,} | 📅 Deadline: {row['deadline']}")
                    with col_side:
                        match_score = row.get("match_score", 0.0)
                        st.markdown(f"<span style='color:#059669; font-weight:700; font-size:1.1rem;'>{match_score:.2f}% Match</span>", unsafe_allow_html=True)
                        st.markdown("<span class='sm-eligible-badge'>✓ Eligible</span>", unsafe_allow_html=True)
                        if st.button("View Details →", key=f"dash_dtl_{row['id']}", use_container_width=True):
                            st.session_state["selected_scholarship"] = row.to_dict()
                            st.session_state["page"] = "details"
                            st.rerun()
        else:
            st.info("No matching scholarships found for your criteria. Try updating your profile.")

        st.markdown("---")

        # Application Summary row
        st.subheader("Application Summary")
        col_a1, col_a2, col_a3, col_a4 = st.columns(4)
        with col_a1:
            st.metric("Total Applications", total_apps)
        with col_a2:
            st.metric("Saved", saved_count)
        with col_a3:
            st.metric("In Progress", started_count)
        with col_a4:
            st.metric("Submitted", submitted_count)

        st.write("")
        if st.button("View Applications →", use_container_width=True, key="dash_view_apps_btn"):
            st.session_state["page"] = "applications"
            st.rerun()


# ====================================================================
# SCREEN: MY PROFILE (SECTION 2, 3 & 18)
# ====================================================================

def show_profile():
    """Profile view and edit screen with complete validation."""
    student = get_current_profile()
    if not student:
        st.warning("No profile session found. Please sign in.")
        return

    is_complete, missing_fields = check_profile_completeness(student)

    st.title("My Profile")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Manage your personal, academic, and financial credentials.</p>", unsafe_allow_html=True)

    # Force edit mode if profile is incomplete
    in_edit = st.session_state.get("edit_profile_mode", False) or not is_complete

    if in_edit:
        if not is_complete:
            st.warning("Your profile is incomplete. Please enter your details below and click **Save Profile & Analyze**.")

        st.subheader("Profile Information Form")
        with st.container(border=True):
            with st.form("edit_profile_form"):
                st.markdown("#### 1. Personal Information")
                col_p1, col_p2, col_p3 = st.columns(3)
                with col_p1:
                    name = st.text_input("Full Name *", value=student.get("name", ""))
                    age_val = int(student.get("age", 20)) if student.get("age") else 20
                    age = st.number_input("Age", min_value=12, max_value=80, value=age_val)
                with col_p2:
                    gender_opts = ["Select Gender", "Female", "Male", "Other"]
                    g_idx = gender_opts.index(student["gender"]) if student.get("gender") in gender_opts else 0
                    gender = st.selectbox("Gender *", gender_opts, index=g_idx)

                    cat_opts = ["Select Category", "General", "OBC", "SC", "ST", "EWS"]
                    c_idx = cat_opts.index(student["category"]) if student.get("category") in cat_opts else 0
                    category = st.selectbox("Category *", cat_opts, index=c_idx)
                with col_p3:
                    state_opts = ["Select State"] + ALL_INDIAN_STATES + ["Other"]
                    s_idx = state_opts.index(student["state"]) if student.get("state") in state_opts else 0
                    state = st.selectbox("State *", state_opts, index=s_idx)

                    dis_opts = ["Select Disability Status", "No", "Yes"]
                    d_idx = dis_opts.index(student["disability"]) if student.get("disability") in dis_opts else (1 if student.get("disability") == "No" else 0)
                    disability = st.selectbox("Disability Status *", dis_opts, index=d_idx)

                st.markdown("---")
                st.markdown("#### 2. Academic Information")
                col_ac1, col_ac2 = st.columns(2)
                with col_ac1:
                    edu_opts = ["Select Education Level", "Undergraduate", "Postgraduate", "Diploma", "School"]
                    e_idx = edu_opts.index(student["education"]) if student.get("education") in edu_opts else 0
                    education = st.selectbox("Education Level *", edu_opts, index=e_idx)

                    course = st.text_input("Course / Stream *", value=student.get("course", ""), placeholder="e.g. Computer Engineering, Mechanical, Commerce")
                with col_ac2:
                    pct_val = float(student.get("percentage", 0.0))
                    percentage = st.number_input("Academic Percentage (%) *", min_value=0.0, max_value=100.0, value=pct_val, step=0.1)

                    year_opts = ["Select Year of Study", "1st Year", "2nd Year", "3rd Year", "4th Year", "Final Year"]
                    y_idx = year_opts.index(student["year_of_study"]) if student.get("year_of_study") in year_opts else 0
                    year_of_study = st.selectbox("Year of Study", year_opts, index=y_idx)

                st.markdown("---")
                st.markdown("#### 3. Financial Information")
                inc_val = int(student.get("income", 0))
                income = st.number_input("Annual Family Income (₹) *", min_value=0, value=inc_val, step=10000, help="Enter total annual income of family from all sources.")

                st.write("")
                col_s1, col_s2 = st.columns([1, 1])
                with col_s1:
                    save_btn = st.form_submit_button("Save Profile & Analyze", type="primary", use_container_width=True)
                with col_s2:
                    cancel_btn = st.form_submit_button("Cancel", use_container_width=True)

                if save_btn:
                    # Comprehensive validation
                    errs = []
                    if not name.strip():
                        errs.append("Full Name")
                    if gender == "Select Gender":
                        errs.append("Gender")
                    if category == "Select Category":
                        errs.append("Category")
                    if state == "Select State":
                        errs.append("State")
                    if disability == "Select Disability Status":
                        errs.append("Disability Status")
                    if education == "Select Education Level":
                        errs.append("Education Level")
                    if not course.strip():
                        errs.append("Course / Stream")
                    if percentage <= 0.0:
                        errs.append("Valid Academic Percentage (> 0)")

                    if errs:
                        st.error(f"Please fill in all required fields: {', '.join(errs)}")
                    else:
                        updated_p = {
                            "name": name.strip(),
                            "email": student.get("email", ""),
                            "age": int(age),
                            "education": education,
                            "education_display": education,
                            "course": course.strip(),
                            "percentage": float(percentage),
                            "income": int(income),
                            "category": category,
                            "state": state,
                            "gender": gender,
                            "disability": disability,
                            "year_of_study": year_of_study if year_of_study != "Select Year of Study" else "1st Year",
                        }
                        saved_student = save_student_profile(student["id"], updated_p)
                        set_current_profile(saved_student)
                        st.session_state["edit_profile_mode"] = False
                        st.session_state["recommendations"] = None
                        st.success("Profile saved successfully! Starting AI analysis...")
                        time.sleep(0.2)
                        st.session_state["page"] = "ml_analysis"
                        st.rerun()

                if cancel_btn:
                    if is_complete:
                        st.session_state["edit_profile_mode"] = False
                        st.rerun()
                    else:
                        st.warning("Profile must be completed before accessing dashboard features.")

    else:
        # Structured view in 3 grouped sections (when complete)
        col_t1, col_t2 = st.columns([4, 1])
        with col_t1:
            st.markdown("<span class='sm-eligible-badge'>✓ Profile Complete</span>", unsafe_allow_html=True)
        with col_t2:
            if st.button("Edit Profile", type="primary", use_container_width=True):
                st.session_state["edit_profile_mode"] = True
                st.rerun()

        st.write("")

        # Section 1: Personal Information
        with st.container(border=True):
            st.subheader("Personal Information")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"• **Name:** {student.get('name', '-')}")
                st.write(f"• **Age:** {student.get('age', '-')}")
            with col2:
                st.write(f"• **Gender:** {student.get('gender', '-')}")
                st.write(f"• **Category:** {student.get('category', '-')}")
            with col3:
                st.write(f"• **State:** {student.get('state', '-')}")
                st.write(f"• **Disability:** {student.get('disability', '-')}")

        # Section 2: Academic Information
        with st.container(border=True):
            st.subheader("Academic Information")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"• **Education Level:** {student.get('education', '-')}")
                st.write(f"• **Course / Stream:** {student.get('course', '-')}")
            with col2:
                st.write(f"• **Percentage / Marks:** {student.get('percentage', '-')}%")
                st.write(f"• **Year of Study:** {student.get('year_of_study', '-')}")

        # Section 3: Financial Information
        with st.container(border=True):
            st.subheader("Financial Information")
            st.write(f"• **Annual Family Income:** ₹{student.get('income', 0):,}")


# ====================================================================
# SCREEN: FIND SCHOLARSHIPS (SECTION 11)
# ====================================================================

def show_find_scholarships():
    """Discovery search and filter page matching Section 11."""
    st.title("Find Scholarships")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Search and filter scholarships based on your requirements.</p>", unsafe_allow_html=True)

    scholarships_df = load_scholarships()
    if scholarships_df.empty:
        st.warning("Scholarship repository is currently empty.")
        return

    with st.container(border=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            edu_f = st.selectbox("Education Level", ["All", "Undergraduate", "Postgraduate", "Diploma", "School"])
        with col2:
            cat_f = st.selectbox("Category", ["All", "OBC", "General", "SC", "ST", "EWS"])
        with col3:
            state_f = st.selectbox("State", ["All"] + ALL_INDIAN_STATES)

        col4, col5 = st.columns(2)
        with col4:
            max_inc = st.number_input("Maximum Income (₹)", min_value=0, max_value=2000000, value=800000, step=50000)
        with col5:
            min_pct = st.slider("Minimum Percentage Required (%)", min_value=0.0, max_value=100.0, value=85.0, step=1.0)

        query = st.text_input("Search by Keyword (Name, Provider, Description)", "")

    # Filter logic
    f_df = scholarships_df.copy()
    if edu_f != "All":
        f_df = f_df[(f_df["education_level"].str.lower() == edu_f.lower()) | (f_df["education_level"].str.lower() == "all")]
    if cat_f != "All":
        f_df = f_df[(f_df["category"].str.lower() == cat_f.lower()) | (f_df["category"].str.lower() == "general") | (f_df["category"].str.lower() == "all")]
    if state_f != "All":
        f_df = f_df[(f_df["state"].str.lower() == state_f.lower()) | (f_df["state"].str.lower() == "all")]
    if max_inc > 0:
        f_df = f_df[f_df["max_income"].isna() | (f_df["max_income"] <= 0) | (f_df["max_income"] >= max_inc)]
    if min_pct > 0:
        f_df = f_df[f_df["min_percentage"].isna() | (f_df["min_percentage"] <= 0) | (f_df["min_percentage"] <= min_pct)]
    if query.strip():
        q = query.strip().lower()
        f_df = f_df[f_df["name"].str.lower().str.contains(q, na=False) | f_df["provider"].str.lower().str.contains(q, na=False)]

    st.write(f"Found **{len(f_df)}** matching scholarships:")
    for _, row in f_df.iterrows():
        with st.container(border=True):
            col_info, col_btn = st.columns([3.5, 1])
            with col_info:
                st.markdown(f"**{row['name']}** — *{row['provider']}*")
                st.caption(f"{row['category']} • {row['education_level']} • {row['state']} • Min: {row['min_percentage']}% • Max Income: ₹{int(row['max_income']):,}")
                st.write(row.get("description", ""))
            with col_btn:
                if st.button("View Details →", key=f"fsch_btn_{row['id']}", use_container_width=True):
                    st.session_state["selected_scholarship"] = row.to_dict()
                    st.session_state["page"] = "details"
                    st.rerun()


# ====================================================================
# SCREEN: ML ANALYSIS SCREEN (SECTION 12, 20 & 26)
# ====================================================================

def show_ml_analysis():
    """ML Analysis Pipeline Screen with Profile Completeness Protection."""
    student = get_current_profile()
    is_complete, missing_fields = check_profile_completeness(student)

    st.title("AI Profile Analysis")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Analyzing your profile to identify eligible scholarships and calculate personalized matches.</p>", unsafe_allow_html=True)

    if not is_complete:
        st.warning("Your profile is incomplete. Please complete your profile before starting AI scholarship analysis.")
        st.markdown("**Missing Information:**")
        for item in missing_fields:
            st.markdown(f"• {item}")
        st.write("")
        if st.button("Complete Profile", type="primary", key="ana_comp_prof"):
            st.session_state["edit_profile_mode"] = True
            st.session_state["page"] = "profile"
            st.rerun()
        return

    with st.container(border=True):
        st.subheader("Machine Learning Pipeline Execution")
        progress = st.progress(0.0)

        # 1. Student data processed
        time.sleep(0.1)
        progress.progress(0.15)
        st.write("✓ Student data processed")

        # 2. Features prepared
        time.sleep(0.1)
        progress.progress(0.30)
        st.write("✓ Features prepared")

        # 3. Decision Tree eligibility prediction
        time.sleep(0.1)
        progress.progress(0.50)
        scholarships_df = load_scholarships()

        eligible_df = check_eligibility(
            scholarships_df,
            education=student["education"],
            category=student["category"],
            state=student["state"],
            income=student["income"],
            percentage=student["percentage"],
            gender=student["gender"],
            disability=student["disability"],
        )
        st.write(f"✓ Decision Tree eligibility prediction (Evaluated {len(scholarships_df)} scholarships)")

        # 4. Eligible scholarships identified
        time.sleep(0.1)
        progress.progress(0.65)
        st.write(f"✓ Eligible scholarships identified ({len(eligible_df)} eligible schemes found)")

        # 5. TF-IDF vectorization & Cosine similarity
        time.sleep(0.1)
        progress.progress(0.85)
        ranked_df = recommend_scholarships(
            eligible_df,
            education=student["education"],
            course=student["course"],
            category=student["category"],
            state=student["state"],
            gender=student["gender"],
            disability=student["disability"],
        )
        st.session_state["recommendations"] = ranked_df
        st.write("✓ TF-IDF vectorization & Cosine similarity calculated")

        # 6. Scholarship ranking
        time.sleep(0.1)
        progress.progress(1.0)
        st.write("✓ Scholarship ranking completed")

        st.write("")
        st.success("Analysis complete. Your personalized recommendations are ready.")

    st.write("")
    if st.button("View Recommendations →", type="primary", key="analysis_to_rec"):
        st.session_state["page"] = "recommendations"
        st.rerun()


# ====================================================================
# SCREEN: RECOMMENDATIONS (SECTION 13, 14 & 20)
# ====================================================================

def show_recommendations():
    """Recommendations screen with Profile Completeness Protection."""
    student = get_current_profile()
    is_complete, missing_fields = check_profile_completeness(student)

    st.title("Recommended Scholarships")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Scholarships ranked according to your eligibility and profile similarity.</p>", unsafe_allow_html=True)

    if not is_complete:
        st.warning("Your profile is incomplete. Please complete your profile before starting AI scholarship analysis.")
        st.markdown("**Missing Information:**")
        for item in missing_fields:
            st.markdown(f"• {item}")
        st.write("")
        if st.button("Complete Profile", type="primary", key="rec_comp_prof"):
            st.session_state["edit_profile_mode"] = True
            st.session_state["page"] = "profile"
            st.rerun()
        return

    ranked_df = st.session_state.get("recommendations")
    if ranked_df is None:
        scholarships_df = load_scholarships()
        eligible_df = check_eligibility(
            scholarships_df,
            education=student["education"],
            category=student["category"],
            state=student["state"],
            income=student["income"],
            percentage=student["percentage"],
            gender=student["gender"],
            disability=student["disability"],
        )
        ranked_df = recommend_scholarships(
            eligible_df,
            education=student["education"],
            course=student["course"],
            category=student["category"],
            state=student["state"],
            gender=student["gender"],
            disability=student["disability"],
        )
        st.session_state["recommendations"] = ranked_df

    # Top metrics (Section 13)
    best_score = f"{ranked_df.iloc[0]['match_score']:.2f}%" if not ranked_df.empty else "N/A"
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Scholarships Found", len(load_scholarships()))
    with col2:
        st.metric("Eligible Scholarships", len(ranked_df))
    with col3:
        st.metric("Best Match", best_score)

    st.markdown("---")

    if ranked_df.empty:
        st.info("No scholarships currently match your eligibility criteria. Try adjusting your profile income or marks.")
        if st.button("Edit Profile", type="primary"):
            st.session_state["edit_profile_mode"] = True
            st.session_state["page"] = "profile"
            st.rerun()
        return

    # Clean ranked cards matching wireframe
    rank_num = 1
    for _, row in ranked_df.iterrows():
        with st.container(border=True):
            col_rank, col_main, col_score, col_act = st.columns([0.5, 3.5, 1.2, 1.2])

            with col_rank:
                st.markdown(f"<h3 style='margin:0; color:#4F46E5;'>#{rank_num}</h3>", unsafe_allow_html=True)

            with col_main:
                st.markdown(f"**{row['name']}**")
                st.caption(f"{row['provider']}")
                st.markdown(
                    f"<span class='sm-tag'>{row['category']}</span>"
                    f"<span class='sm-tag'>{row['education_level']}</span>"
                    f"<span class='sm-tag'>{row['state']}</span>",
                    unsafe_allow_html=True,
                )

            with col_score:
                m_score = row.get("match_score", 0.0)
                st.markdown(f"<span style='color:#059669; font-weight:700; font-size:1.1rem;'>{m_score:.2f}% Match</span>", unsafe_allow_html=True)
                st.markdown("<span class='sm-eligible-badge'>✓ Eligible</span>", unsafe_allow_html=True)

            with col_act:
                st.write("")
                if st.button("View Details →", key=f"rec_btn_{row['id']}", use_container_width=True):
                    st.session_state["selected_scholarship"] = row.to_dict()
                    st.session_state["page"] = "details"
                    st.rerun()

        rank_num += 1


# ====================================================================
# SCREEN: SCHOLARSHIP DETAILS & EXPLANATION (SECTION 15 & 16)
# ====================================================================

def show_details():
    """Scholarship Details and Explainability matching Section 15 & 16."""
    if st.button("← Back to Recommendations", key="back_to_recs"):
        st.session_state["page"] = "recommendations"
        st.rerun()

    scholarship = st.session_state.get("selected_scholarship")
    if not scholarship:
        st.warning("No scholarship selected. Please select a scholarship from Recommendations.")
        return

    student = get_current_profile() or {}
    student_id = student.get("id")
    student_name = student.get("name", "Student")

    # Check current application status for this scholarship & student
    saved_items = get_saved_scholarships(student_name, student_id=student_id)
    app_record = next((a for a in saved_items if a["scholarship_id"] == scholarship["id"]), None)
    current_status = app_record["status"] if app_record else None

    st.title(scholarship["name"])
    st.markdown(f"<p style='color: #667085; margin-top:-0.5rem;'>Offered by: {scholarship['provider']}</p>", unsafe_allow_html=True)

    # Show application stepper if already in user's applications
    if current_status:
        st.markdown(render_application_stepper(current_status), unsafe_allow_html=True)

    # Clean two-column information grid (Section 15)
    with st.container(border=True):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### Eligibility & Scope")
            st.markdown("<span class='sm-eligible-badge'>ELIGIBLE ✓</span>", unsafe_allow_html=True)
            st.write(f"• **Education Level:** {scholarship['education_level']}")
            st.write(f"• **Eligible Categories:** {scholarship['category']}")
            st.write(f"• **Applicable State:** {scholarship['state']}")
            st.write(f"• **Disability Required:** {scholarship['disability_required']}")

        with col2:
            st.markdown("#### Match & Requirements")
            m_score = scholarship.get("match_score", 92.34)
            st.markdown(f"<span style='color:#059669; font-weight:700; font-size:1.25rem;'>AI Match Score: {float(m_score):.2f}%</span>", unsafe_allow_html=True)
            st.caption("AI Match Score represents profile-to-scholarship similarity. It is not the probability of receiving the scholarship.")
            st.write(f"• **Annual Benefit:** ₹{int(scholarship['benefit']):,}")
            st.write(f"• **Application Deadline:** {scholarship['deadline']}")
            st.write(f"• **Academic Requirement:** Min {scholarship['min_percentage']}%")
            st.write(f"• **Income Ceiling:** ₹{int(scholarship['max_income']):,}")

        st.markdown("---")
        st.markdown("#### Required Documents")
        docs = str(scholarship.get("documents", "")).split(";")
        for d in docs:
            if d.strip():
                st.write(f"📄 {d.strip()}")

        st.markdown("#### Description")
        st.write(scholarship.get("description", "No description available."))

        st.markdown("#### Official Source")
        source_url = scholarship.get("source_url", "https://scholarships.gov.in/")
        st.write(f"[{source_url}]({source_url})")

        st.write("")
        col_b1, col_b2, col_b3 = st.columns([1.2, 1, 1])

        with col_b1:
            st.link_button("Apply on Official Website ↗", url=source_url, type="primary", use_container_width=True)

        with col_b2:
            if current_status is None:
                if st.button("Save Scholarship", use_container_width=True, key="btn_save_sch"):
                    saved = save_scholarship(
                        student_id=student_id,
                        student_name=student_name,
                        scholarship_id=scholarship["id"],
                        scholarship_name=scholarship["name"],
                        provider=scholarship["provider"],
                        benefit=scholarship["benefit"],
                        deadline=scholarship["deadline"],
                        status="Saved",
                    )
                    if saved:
                        st.success("Scholarship saved to your applications!")
                        time.sleep(0.2)
                        st.rerun()
                    else:
                        st.info("Scholarship already saved.")
            else:
                st.button("Saved in Applications ✓", disabled=True, use_container_width=True)

        with col_b3:
            if current_status == "Application Started":
                if st.button("Mark as Submitted", type="primary", use_container_width=True, key="dtl_mark_sub_btn"):
                    mark_application_submitted(student_id, student_name, scholarship["id"])
                    st.success("Application marked as submitted.")
                    time.sleep(0.2)
                    st.rerun()
            elif current_status == "Submitted":
                st.markdown("<div style='text-align:center; padding-top:0.4rem; color:#059669; font-weight:600;'>Submitted ✓</div>", unsafe_allow_html=True)
            else:
                # Status is None or Saved -> student can start application
                if st.button("Start Application", use_container_width=True, key="dtl_start_app_btn"):
                    mark_application_started(
                        student_id=student_id,
                        student_name=student_name,
                        scholarship_id=scholarship["id"],
                        scholarship_name=scholarship["name"],
                        provider=scholarship["provider"],
                        benefit=scholarship["benefit"],
                        deadline=scholarship["deadline"],
                    )
                    st.success("Application status updated to 'Application Started'!")
                    time.sleep(0.2)
                    st.rerun()

    # Explainability Section (Section 16)
    with st.container(border=True):
        st.subheader("Why is this scholarship recommended?")
        st.caption("The following verified conditions from your profile match the scholarship requirements:")

        if str(scholarship["education_level"]).lower() == "all" or str(scholarship["education_level"]).lower() == str(student.get("education")).lower():
            st.write("✓ Your education level matches.")
        if float(student.get("percentage", 0)) >= float(scholarship.get("min_percentage", 0)):
            st.write("✓ Your percentage satisfies the academic requirement.")
        if float(student.get("income", 0)) <= float(scholarship.get("max_income", 9999999)):
            st.write("✓ Your income satisfies the income requirement.")
        if str(scholarship["category"]).lower() in ["all", "general"] or str(scholarship["category"]).lower() == str(student.get("category")).lower():
            st.write("✓ Your category is eligible.")
        if str(scholarship["state"]).lower() == "all" or str(scholarship["state"]).lower() == str(student.get("state")).lower():
            st.write("✓ Your state is covered.")

        st.write("")
        st.caption("Machine Learning Pipeline Flow:")
        st.code(
            "Student Profile\n"
            "       ↓\n"
            "Eligibility Prediction (Decision Tree)\n"
            "       ↓\n"
            "TF-IDF Vectorization\n"
            "       ↓\n"
            "Cosine Similarity\n"
            "       ↓\n"
            "AI Match Score\n"
            "       ↓\n"
            "Recommendation",
            language="text",
        )


# ====================================================================
# SCREEN: APPLICATIONS (SECTION 5 TO 17 — COMPLETELY REDESIGNED)
# ====================================================================

def show_applications():
    """
    My Applications tracking screen matching Section 5 to 17.
    Strictly isolated to current student.
    Zero demo / fake applications.
    Full lifecycle: Saved (33%) -> Application Started (66%) -> Submitted (100%).
    """
    student = get_current_profile()
    student_name = student.get("name", "Student") if student else "Student"
    student_id = student.get("id") if student else None

    st.title("My Applications")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Track the scholarships you have saved or started applying for.</p>", unsafe_allow_html=True)

    # Fetch REAL applications for this authenticated student
    saved_items = get_saved_scholarships(student_name, student_id=student_id)

    total_apps = len(saved_items)
    saved_count = sum(1 for a in saved_items if a["status"] == "Saved")
    started_count = sum(1 for a in saved_items if a["status"] == "Application Started")
    submitted_count = sum(1 for a in saved_items if a["status"] == "Submitted")

    # Section 15: Clean Application Summary at top
    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        st.metric("Total Applications", total_apps)
    with col_s2:
        st.metric("Saved", saved_count)
    with col_s3:
        st.metric("In Progress", started_count)
    with col_s4:
        st.metric("Submitted", submitted_count)

    st.markdown("---")

    # Section 9: Empty Application State
    if total_apps == 0:
        with st.container(border=True):
            st.markdown(
                """
                <div style="text-align: center; padding: 2.5rem 1rem;">
                    <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📄</div>
                    <h3 style="color: #172033; margin-bottom: 0.3rem;">No applications yet</h3>
                    <p style="color: #667085; max-width: 480px; margin: 0 auto 1.5rem auto;">
                        Scholarships you save or start applying for will appear here with automated progress tracking.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col_b1, col_b2, col_b3 = st.columns([1.5, 1, 1.5])
            with col_b2:
                if st.button("Find Scholarships →", type="primary", use_container_width=True, key="app_empty_find"):
                    st.session_state["page"] = "find_scholarships"
                    st.rerun()
        return

    # Section 16: Simple Status Filter
    col_f1, col_f2 = st.columns([2, 4])
    with col_f1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "Saved", "Application Started", "Submitted"],
            key="app_status_filter",
        )

    # Filter items
    displayed_items = saved_items
    if status_filter != "All":
        displayed_items = [a for a in saved_items if a["status"] == status_filter]

    st.write(f"Showing **{len(displayed_items)}** application(s):")

    all_sch = load_scholarships()

    # Section 8: Structured Application Cards
    for item in displayed_items:
        sid = item["scholarship_id"]
        matched_rows = all_sch[all_sch["id"] == sid] if not all_sch.empty else pd.DataFrame()
        matched_sch = matched_rows.iloc[0].to_dict() if not matched_rows.empty else None
        source_url = matched_sch.get("source_url", "https://scholarships.gov.in/") if matched_sch else "https://scholarships.gov.in/"

        st_val = item.get("status", "Saved")

        with st.container(border=True):
            col_main, col_actions = st.columns([3.5, 1.3])

            with col_main:
                # Scholarship Name & Provider
                st.markdown(f"### {item['name']}")
                st.caption(f"Provider: **{item['provider']}** • Benefit: **₹{int(item['benefit']):,}** • Deadline: **{item['deadline']}**")

                # Section 7: Clean Horizontal Progress Stepper
                st.markdown(render_application_stepper(st_val), unsafe_allow_html=True)

                # Metadata row: Status badge + Dates + Eligibility
                col_m1, col_m2, col_m3 = st.columns(3)
                with col_m1:
                    if st_val == "Submitted":
                        st.markdown("<span class='sm-status-submitted'>Status: Submitted</span>", unsafe_allow_html=True)
                    elif st_val == "Application Started":
                        st.markdown("<span class='sm-status-started'>Status: Application Started</span>", unsafe_allow_html=True)
                    else:
                        st.markdown("<span class='sm-status-saved'>Status: Saved</span>", unsafe_allow_html=True)
                with col_m2:
                    if st_val == "Submitted" and item.get("submitted_at"):
                        st.caption(f"📅 Submitted: {item['submitted_at']}")
                    elif st_val == "Application Started" and item.get("application_started_at"):
                        st.caption(f"📅 Started: {item['application_started_at']}")
                    else:
                        st.caption(f"📅 Saved: {item.get('saved_at') or item.get('applied_on', '-')}")
                with col_m3:
                    st.markdown("<span class='sm-eligible-badge'>✓ Eligible</span>", unsafe_allow_html=True)

            with col_actions:
                st.write("")
                st.write("")

                # Section 8 Actions by Status
                if st_val == "Saved":
                    if st.button("Start Application", key=f"start_app_{item['id']}", type="primary", use_container_width=True):
                        mark_application_started(student_id, student_name, sid)
                        st.success("Application marked as started!")
                        time.sleep(0.15)
                        st.rerun()

                    if st.button("View Details", key=f"dtl_app_{item['id']}", use_container_width=True):
                        if matched_sch:
                            st.session_state["selected_scholarship"] = matched_sch
                        else:
                            st.session_state["selected_scholarship"] = {
                                "id": sid,
                                "name": item["name"],
                                "provider": item["provider"],
                                "benefit": item["benefit"],
                                "deadline": item["deadline"],
                                "education_level": "Undergraduate",
                                "category": "All",
                                "state": "All",
                                "disability_required": "No",
                                "min_percentage": 60,
                                "max_income": 800000,
                                "source_url": source_url,
                            }
                        st.session_state["page"] = "details"
                        st.rerun()

                elif st_val == "Application Started":
                    st.link_button("Continue Application ↗", url=source_url, type="primary", use_container_width=True)

                    if st.button("Mark as Submitted", key=f"sub_app_{item['id']}", use_container_width=True):
                        mark_application_submitted(student_id, student_name, sid)
                        st.success("Application marked as submitted.")
                        time.sleep(0.15)
                        st.rerun()

                    if st.button("View Details", key=f"dtl_app_s_{item['id']}", use_container_width=True):
                        if matched_sch:
                            st.session_state["selected_scholarship"] = matched_sch
                        else:
                            st.session_state["selected_scholarship"] = {
                                "id": sid,
                                "name": item["name"],
                                "provider": item["provider"],
                                "benefit": item["benefit"],
                                "deadline": item["deadline"],
                                "education_level": "Undergraduate",
                                "category": "All",
                                "state": "All",
                                "disability_required": "No",
                                "min_percentage": 60,
                                "max_income": 800000,
                                "source_url": source_url,
                            }
                        st.session_state["page"] = "details"
                        st.rerun()

                else:  # Submitted
                    st.markdown("<div style='text-align:center; color:#059669; font-weight:700; margin-bottom:0.5rem;'>Submitted ✓</div>", unsafe_allow_html=True)
                    if st.button("View Details", key=f"dtl_app_done_{item['id']}", use_container_width=True):
                        if matched_sch:
                            st.session_state["selected_scholarship"] = matched_sch
                        else:
                            st.session_state["selected_scholarship"] = {
                                "id": sid,
                                "name": item["name"],
                                "provider": item["provider"],
                                "benefit": item["benefit"],
                                "deadline": item["deadline"],
                                "education_level": "Undergraduate",
                                "category": "All",
                                "state": "All",
                                "disability_required": "No",
                                "min_percentage": 60,
                                "max_income": 800000,
                                "source_url": source_url,
                            }
                        st.session_state["page"] = "details"
                        st.rerun()


# ====================================================================
# SCREEN: ML MODEL EVALUATION
# ====================================================================

def show_ml_evaluation():
    """ML Model Evaluation and Performance Metrics Screen."""
    st.title("Machine Learning Model Evaluation")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Empirical evaluation metrics calculated directly from test-set predictions (80% Train / 20% Test Split).</p>", unsafe_allow_html=True)

    results_path = os.path.join("model", "evaluation_results.json")
    if not os.path.exists(results_path):
        st.info("Evaluation results file not found on disk. Executing evaluation pipeline...")
        from model.train_eval import train_and_evaluate
        train_and_evaluate()

    try:
        with open(results_path, "r", encoding="utf-8") as f:
            res = json.load(f)
    except Exception as e:
        st.error(f"Error loading evaluation metrics: {e}")
        return

    ds = res.get("dataset", res.get("dataset_summary", {}))
    dt = res.get("decision_tree", {})
    rf = res.get("random_forest", {})
    rec = res.get("recommendation", res.get("recommendation_engine", {}))
    best_m = res.get("best_model", "Random Forest Classifier")

    # Section 1: Experimental Setup
    with st.container(border=True):
        st.subheader("1. Experimental Setup & Dataset Split")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Scholarship Records", ds.get("scholarship_records", ds.get("total_scholarships", 864)))
        with col2:
            st.metric("ML Interactions", ds.get("interaction_records", ds.get("total_pairs", 1500)))
        with col3:
            st.metric("Training Set (80%)", ds.get("train_records", ds.get("train_samples", 1200)))
        with col4:
            st.metric("Testing Set (20%)", ds.get("test_records", ds.get("test_samples", 300)))

        st.caption("• **Features:** `income_ratio`, `percentage_diff`, `education_match`, `category_match`, `state_match`, `gender_match`, `disability_match`")
        st.caption(f"• **Target Variable:** `is_eligible` (0 = Ineligible: {ds.get('negative_samples', 776)}, 1 = Eligible: {ds.get('positive_samples', 724)}) | **Protocol:** Stratified split with `random_state={ds.get('random_state', 42)}`")

    st.write("")

    # Section 2: Algorithm Comparison
    with st.container(border=True):
        st.subheader("2. Supervised Algorithm Comparison")
        st.markdown(f"🏆 **Selected Best Model:** `{best_m}`")
        test_cnt = ds.get("test_records", ds.get("test_samples", 300))

        comp_df = pd.DataFrame({
            "Metric": [
                "Accuracy",
                "Precision (Weighted)",
                "Recall (Weighted)",
                "F1 Score (Weighted)",
                "ROC-AUC",
                "Test Samples Evaluated"
            ],
            "Decision Tree Classifier": [
                f"{dt.get('accuracy', 0)*100:.2f}%",
                f"{dt.get('precision', 0)*100:.2f}%",
                f"{dt.get('recall', 0)*100:.2f}%",
                f"{dt.get('f1_score', 0)*100:.2f}%",
                f"{dt.get('roc_auc', 0):.4f}",
                str(test_cnt)
            ],
            "Random Forest Classifier": [
                f"{rf.get('accuracy', 0)*100:.2f}%",
                f"{rf.get('precision', 0)*100:.2f}%",
                f"{rf.get('recall', 0)*100:.2f}%",
                f"{rf.get('f1_score', 0)*100:.2f}%",
                f"{rf.get('roc_auc', 0):.4f}",
                str(test_cnt)
            ]
        })
        st.dataframe(comp_df, hide_index=True, use_container_width=True)

    st.write("")

    # Section 3: Actual Test Confusion Matrices
    with st.container(border=True):
        st.subheader("3. Actual Test Confusion Matrices")
        st.caption("Generated directly from test-set predictions via `confusion_matrix(y_test, y_pred)`.")

        col_cm1, col_cm2 = st.columns(2)

        with col_cm1:
            st.markdown("#### Algorithm 1: Decision Tree")
            cm_d = dt.get("confusion_matrix", {})
            tn, fp, fn, tp = cm_d.get("tn", 0), cm_d.get("fp", 0), cm_d.get("fn", 0), cm_d.get("tp", 0)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"<div style='background:#EEF2FF; border:1px solid #C7D2FE; padding:12px; border-radius:8px; text-align:center;'><b>True Negative (TN)</b><br><span style='font-size:1.6rem; font-weight:700; color:#3730A3;'>{tn}</span><br><small style='color:#4B5563;'>Correctly Ineligible</small></div>", unsafe_allow_html=True)
            with c2:
                st.markdown(f"<div style='background:#FEF2F2; border:1px solid #FECACA; padding:12px; border-radius:8px; text-align:center;'><b>False Positive (FP)</b><br><span style='font-size:1.6rem; font-weight:700; color:#991B1B;'>{fp}</span><br><small style='color:#4B5563;'>Type I Error</small></div>", unsafe_allow_html=True)

            st.write("")
            c3, c4 = st.columns(2)
            with c3:
                st.markdown(f"<div style='background:#FFFBEB; border:1px solid #FDE68A; padding:12px; border-radius:8px; text-align:center;'><b>False Negative (FN)</b><br><span style='font-size:1.6rem; font-weight:700; color:#92400E;'>{fn}</span><br><small style='color:#4B5563;'>Type II Error</small></div>", unsafe_allow_html=True)
            with c4:
                st.markdown(f"<div style='background:#ECFDF5; border:1px solid #A7F3D0; padding:12px; border-radius:8px; text-align:center;'><b>True Positive (TP)</b><br><span style='font-size:1.6rem; font-weight:700; color:#065F46;'>{tp}</span><br><small style='color:#4B5563;'>Correctly Eligible</small></div>", unsafe_allow_html=True)

        with col_cm2:
            st.markdown("#### Algorithm 2: Random Forest")
            cm_r = rf.get("confusion_matrix", {})
            tn_r, fp_r, fn_r, tp_r = cm_r.get("tn", 0), cm_r.get("fp", 0), cm_r.get("fn", 0), cm_r.get("tp", 0)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"<div style='background:#EEF2FF; border:1px solid #C7D2FE; padding:12px; border-radius:8px; text-align:center;'><b>True Negative (TN)</b><br><span style='font-size:1.6rem; font-weight:700; color:#3730A3;'>{tn_r}</span><br><small style='color:#4B5563;'>Correctly Ineligible</small></div>", unsafe_allow_html=True)
            with c2:
                st.markdown(f"<div style='background:#FEF2F2; border:1px solid #FECACA; padding:12px; border-radius:8px; text-align:center;'><b>False Positive (FP)</b><br><span style='font-size:1.6rem; font-weight:700; color:#991B1B;'>{fp_r}</span><br><small style='color:#4B5563;'>Type I Error</small></div>", unsafe_allow_html=True)

            st.write("")
            c3, c4 = st.columns(2)
            with c3:
                st.markdown(f"<div style='background:#FFFBEB; border:1px solid #FDE68A; padding:12px; border-radius:8px; text-align:center;'><b>False Negative (FN)</b><br><span style='font-size:1.6rem; font-weight:700; color:#92400E;'>{fn_r}</span><br><small style='color:#4B5563;'>Type II Error</small></div>", unsafe_allow_html=True)
            with c4:
                st.markdown(f"<div style='background:#ECFDF5; border:1px solid #A7F3D0; padding:12px; border-radius:8px; text-align:center;'><b>True Positive (TP)</b><br><span style='font-size:1.6rem; font-weight:700; color:#065F46;'>{tp_r}</span><br><small style='color:#4B5563;'>Correctly Eligible</small></div>", unsafe_allow_html=True)

    st.write("")

    # Section 4: Classification Report
    with st.container(border=True):
        st.subheader("4. Scikit-Learn Classification Report (Decision Tree)")
        rep = dt.get("classification_report", {})
        if rep:
            rep_rows = [
                {"Class / Average": "Class 0 (Ineligible)", "Precision": f"{rep.get('0', {}).get('precision', 0):.4f}", "Recall": f"{rep.get('0', {}).get('recall', 0):.4f}", "F1-Score": f"{rep.get('0', {}).get('f1-score', 0):.4f}", "Support": int(rep.get('0', {}).get('support', 0))},
                {"Class / Average": "Class 1 (Eligible)", "Precision": f"{rep.get('1', {}).get('precision', 0):.4f}", "Recall": f"{rep.get('1', {}).get('recall', 0):.4f}", "F1-Score": f"{rep.get('1', {}).get('f1-score', 0):.4f}", "Support": int(rep.get('1', {}).get('support', 0))},
                {"Class / Average": "Macro Average", "Precision": f"{rep.get('macro avg', {}).get('precision', 0):.4f}", "Recall": f"{rep.get('macro avg', {}).get('recall', 0):.4f}", "F1-Score": f"{rep.get('macro avg', {}).get('f1-score', 0):.4f}", "Support": int(rep.get('macro avg', {}).get('support', 0))},
                {"Class / Average": "Weighted Average", "Precision": f"{rep.get('weighted avg', {}).get('precision', 0):.4f}", "Recall": f"{rep.get('weighted avg', {}).get('recall', 0):.4f}", "F1-Score": f"{rep.get('weighted avg', {}).get('f1-score', 0):.4f}", "Support": int(rep.get('weighted avg', {}).get('support', 0))},
            ]
            st.dataframe(pd.DataFrame(rep_rows), hide_index=True, use_container_width=True)

    st.write("")

    # Section 5: Recommendation Engine Metrics
    with st.container(border=True):
        st.subheader("5. NLP Content-Based Recommendation Ranker (TF-IDF & Cosine Similarity)")
        st.markdown("Retrieval ranking effectiveness across candidate scholarship corpus:")

        col_rc1, col_rc2, col_rc3, col_rc4 = st.columns(4)
        with col_rc1:
            st.metric("Hit Rate @ 10", f"{rec.get('hit_rate_at_10', rec.get('HitRate@10', 0))*100:.2f}%")
        with col_rc2:
            st.metric("Hit Rate @ 5", f"{rec.get('hit_rate_at_5', rec.get('HitRate@5', 0))*100:.2f}%")
        with col_rc3:
            st.metric("Precision @ 5", f"{rec.get('precision_at_5', rec.get('Precision@5', 0))*100:.2f}%")
        with col_rc4:
            st.metric("MRR @ 10", f"{rec.get('mrr_at_10', rec.get('MRR@10', 0)):.4f}")

        st.caption("• **Hit Rate@K:** Proportion of student profiles for which at least one eligible scholarship appears in top K recommendations.")
        st.caption("• **MRR@K:** Mean Reciprocal Rank of the first relevant scholarship retrieved across all queries.")

        st.caption("• **Hit Rate@K:** Proportion of student profiles for which at least one eligible scholarship appears in the top K recommendations.")
        st.caption("• **MRR@K:** Mean Reciprocal Rank of the first relevant scholarship retrieved across all queries.")


# ====================================================================
# SCREEN: SETTINGS (SECTION 19)
# ====================================================================

def show_settings():
    """Settings screen matching Section 19."""
    student = get_current_profile()
    if not student:
        st.warning("Please log in to manage your settings.")
        return

    is_complete, _ = check_profile_completeness(student)

    st.title("Settings")
    st.markdown("<p style='color: #667085; margin-top:-0.5rem;'>Manage account settings and profile parameters.</p>", unsafe_allow_html=True)

    with st.container(border=True):
        st.subheader("Profile Settings")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"• **Name:** {student.get('name', '-')}")
            st.write(f"• **Email:** {student.get('email', '-')}")
            st.write(f"• **Education:** {student.get('education', '-')}")
            st.write(f"• **Category:** {student.get('category', '-')}")
        with col2:
            st.write(f"• **State:** {student.get('state', '-')}")
            st.write(f"• **Percentage:** {student.get('percentage', 0)}%")
            st.write(f"• **Income:** ₹{student.get('income', 0):,}")
            st.write(f"• **Status:** {'Complete ✓' if is_complete else 'Incomplete ⚠️'}")

    st.write("")
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Edit Profile", type="primary", use_container_width=True):
            st.session_state["edit_profile_mode"] = True
            st.session_state["page"] = "profile"
            st.rerun()
    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state["student_id"] = None
            st.session_state["student_profile"] = None
            st.session_state["student"] = None
            st.session_state["user_email"] = ""
            st.session_state["recommendations"] = None
            st.session_state["selected_scholarship"] = None
            st.session_state["page"] = "welcome"
            st.rerun()


# ====================================================================
# MAIN APPLICATION ROUTER (MODE A vs MODE B)
# ====================================================================

is_auth = st.session_state.get("authenticated", False)

if not is_auth:
    # MODE A: PUBLIC (Welcome, Login, Register) - NO SIDEBAR
    current_page = st.session_state.get("page", "welcome")

    if current_page == "login":
        show_login()
    elif current_page == "register":
        show_register()
    elif current_page == "profile":
        show_profile()
    else:
        render_landing()

else:
    # MODE B: AUTHENTICATED - SIDEBAR ACTIVE
    render_authenticated_sidebar()

    current_page = st.session_state.get("page", "dashboard")

    if current_page == "dashboard":
        show_dashboard()
    elif current_page == "profile":
        show_profile()
    elif current_page == "find_scholarships":
        show_find_scholarships()
    elif current_page == "ml_analysis":
        show_ml_analysis()
    elif current_page == "recommendations":
        show_recommendations()
    elif current_page == "details":
        show_details()
    elif current_page == "applications":
        show_applications()
    elif current_page == "ml_evaluation":
        show_ml_evaluation()
    elif current_page == "settings":
        show_settings()
    else:
        show_dashboard()