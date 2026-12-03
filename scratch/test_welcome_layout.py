import sys
import os
import urllib.request

# 1. Test compilation of app.py
try:
    with open("app.py", "r", encoding="utf-8") as f:
        code = f.read()
    compile(code, "app.py", "exec")
    print("SUCCESS: app.py compiled with zero syntax errors.")
except Exception as e:
    print(f"ERROR compiling app.py: {e}")
    sys.exit(1)

# 2. Test Streamlit server endpoint
try:
    req = urllib.request.Request("http://localhost:8501")
    with urllib.request.urlopen(req, timeout=5) as response:
        status = response.status
        content = response.read().decode("utf-8", errors="ignore")
        print(f"SUCCESS: Streamlit server responded with status {status}")
        print(f"Content length: {len(content)} bytes")
except Exception as e:
    print(f"ERROR connecting to Streamlit server: {e}")
    sys.exit(1)

print("All tests passed cleanly!")
