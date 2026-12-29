# inspect_df_user.py
from pathlib import Path

for p in Path("apps").rglob("*user*.py"):
    if "models" in str(p):
        print(f"=== {p} ===")
        print(p.read_text(encoding="utf-8"))
