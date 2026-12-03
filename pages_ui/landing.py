"""
Landing / Welcome page for ScholarMitra.
Matches the official academic student portal design with Login and Register buttons.
"""

import os
import streamlit as st
from database.database import get_latest_student


def _load_landing_css():
    """Load and inject landing page specific CSS styling."""
    css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "landing.css")
    if not os.path.exists(css_path):
        css_path = os.path.join("assets", "landing.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def render_public_navbar(current_page="welcome"):
    """
    Render 56px white header with ScholarMitra logo on left
    and only Login and Register buttons on the right.
    """
    with st.container(key="sm_header_outer"):
        with st.container(key="sm_header_inner"):
            col_logo, col_space, col_btn1, col_btn2 = st.columns([6.8, 1.2, 1.0, 1.0], vertical_alignment="center")

            with col_logo:
                st.markdown(
                    """<a href="/?nav=welcome" target="_self" class="sm-header-logo-link" style="text-decoration:none;">
<div class="sm-header-logo">
<svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 3L1 9L12 15L21 10.09V17H23V9L12 3Z" fill="#1E1E4F"/>
<path d="M5 13.18V17.18C5 19.94 8.13 22.18 12 22.18C15.87 22.18 19 19.94 19 17.18V13.18L12 17L5 13.18Z" fill="#5B4EE8"/>
</svg>
<span class="sm-header-logo-text">ScholarMitra</span>
</div>
</a>""",
                    unsafe_allow_html=True,
                )

            # Top Nav Buttons: ONLY Login and Register
            if current_page == "welcome":
                with col_btn1:
                    if st.button("Login", key="landing_login", use_container_width=True):
                        st.session_state["page"] = "login"
                        st.rerun()
                with col_btn2:
                    if st.button("Register", key="landing_register", type="primary", use_container_width=True):
                        st.session_state["page"] = "register"
                        st.rerun()

            elif current_page == "login":
                with col_btn1:
                    # Active indicator or outlined button
                    st.button("Login", key="nav_login_active", use_container_width=True, disabled=True)
                with col_btn2:
                    if st.button("Register", key="nav_reg_from_login", type="primary", use_container_width=True):
                        st.session_state["page"] = "register"
                        st.rerun()

            elif current_page == "register":
                with col_btn1:
                    if st.button("Login", key="nav_login_from_reg", use_container_width=True):
                        st.session_state["page"] = "login"
                        st.rerun()
                with col_btn2:
                    st.button("Register", key="nav_reg_active", type="primary", use_container_width=True, disabled=True)


def _render_hero_illustration():
    """Return hero image illustration matching user reference."""
    img_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "hero_student.png")
    if os.path.exists(img_path):
        import base64
        with open(img_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f'<div class="sm-hero-right"><img src="data:image/png;base64,{b64}" class="sm-hero-img" alt="Scholarship Student Illustration" /></div>'
    return ""


def _render_hero():
    """Render two-column hero section with heading, description, CTA, and illustration."""
    with st.container(key="sm_hero_container"):
        col_hero_left, col_hero_right = st.columns([1.08, 0.92], gap="large", vertical_alignment="center")

        with col_hero_left:
            st.markdown(
                """<div class="sm-hero-left">
<h1 class="sm-hero-heading">Find Funding<br>That Believes in<br>Your Future</h1>
<p class="sm-hero-desc">Because every dream deserves a chance</p>
</div>""",
                unsafe_allow_html=True,
            )

            if st.button("Get Started →", key="get_started", type="primary"):
                if not st.session_state.get("authenticated") and not st.session_state.get("student_profile"):
                    latest = get_latest_student()
                    if latest:
                        st.session_state["student_profile"] = latest
                        st.session_state["student"] = latest
                        st.session_state["student_id"] = latest["id"]
                        st.session_state["user_email"] = latest.get("email", "")
                        st.session_state["authenticated"] = True
                        st.session_state["page"] = "profile"
                    else:
                        st.session_state["page"] = "register"
                else:
                    st.session_state["page"] = "profile"
                st.rerun()

        with col_hero_right:
            st.markdown(_render_hero_illustration(), unsafe_allow_html=True)


def _render_footer():
    """Render modern, clean, elegant footer with perfect padding and no clipping."""
    with st.container(key="sm_footer_container"):
        st.markdown(
            """<div class="sm-landing-footer">
<p class="sm-landing-footer-brand">
ScholarMitra — ML-Based Personalized Scholarship Recommendation System
</p>
<p class="sm-landing-footer-sub">
Empowering students across India with intelligent scholarship discovery • All rights reserved
</p>
</div>""",
            unsafe_allow_html=True,
        )


def render_landing():
    """Main function to render the complete ScholarMitra Home / Landing page."""
    _load_landing_css()
    st.markdown('<div class="sm-landing-root" style="display:none;"></div>', unsafe_allow_html=True)
    render_public_navbar(current_page="welcome")
    _render_hero()
    _render_footer()
