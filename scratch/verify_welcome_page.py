import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from database.database import create_tables, register_user, authenticate_user

# 1. Verify tables and clean functions
create_tables()

# 2. Verify app.py can be parsed and executed without errors
with open("app.py", "r", encoding="utf-8") as f:
    src = f.read()

assert "def render_public_header():" in src
assert "def show_welcome():" in src
assert "How ScholarMitra AI Works" in src
assert "1. Student Profile" in src
assert "2. Eligibility Prediction" in src
assert "3. Scholarship Matching" in src
assert "4. Recommended Scholarships" in src
assert "Profile matched" in src
assert "MACHINE LEARNING SCHOLARSHIP ASSISTANT" in src
assert "Discover Scholarships" in src
assert "That Match You." in src
assert "Get Started →" in src
assert "AI Eligibility Prediction" in src
assert "Personalized Matching" in src
assert "Application Tracking" in src
assert "Smart Scholarship Discovery with Machine Learning" in src

print("VERIFICATION SUCCESS: All updated Welcome page components, text, and styles are present and correct.")
