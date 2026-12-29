# check_docflow_local.py
from pathlib import Path

for p in Path(".").rglob("*.py"):
    if "venv" in str(p) or "migrations" in str(p):
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    if "DATABASES" in txt or "AUTH_USER_MODEL" in txt or "POSTGRES" in txt.upper():
        print(f"=== {p} ===")
        for i, l in enumerate(txt.splitlines(), 1):
            if any(
                k in l
                for k in (
                    "DATABASES",
                    "ENGINE",
                    "NAME",
                    "USER",
                    "HOST",
                    "PORT",
                    "AUTH_USER_MODEL",
                    "POSTGRES",
                )
            ):
                print(f"  {i}: {l}")
