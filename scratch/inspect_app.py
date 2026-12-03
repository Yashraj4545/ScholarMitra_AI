import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

with open('app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines in app.py: {len(lines)}")

print("\n--- Major Comments / Headers ---")
for i, line in enumerate(lines):
    if line.strip().startswith("# ====") or line.strip().startswith("# ----"):
        next_line = lines[i+1].strip() if i+1 < len(lines) else ""
        if next_line:
            print(f"L{i+1}: {next_line}")

print("\n--- Page routing / navigation matches ---")
for i, line in enumerate(lines):
    if re.search(r'session_state\[[\'"]page[\'"]\]', line):
        print(f"L{i+1}: {line.strip()[:100]}")
