import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"


def move_item(name: str) -> None:
    src = PROJECT_ROOT / name
    dst = BACKEND_DIR / name
    if src.exists() and not dst.exists():
        shutil.move(str(src), str(dst))
        print(f"  Moved: {name} -> backend/{name}")


def main() -> None:
    print("[1/3] Moving Django project files into backend/...")
    BACKEND_DIR.mkdir(exist_ok=True)
    items = [
        "apps",
        "settings",
        "static",
        "templates",
        "media",
        "manage.py",
        "pyproject.toml",
        "poetry.lock",
        "Dockerfile",
        "entrypoint.sh",
    ]
    for item in items:
        move_item(item)

    print("[2/3] Adding django-cors-headers to backend/pyproject.toml...")
    pyproj = BACKEND_DIR / "pyproject.toml"
    txt = pyproj.read_text(encoding="utf-8")
    if "django-cors-headers" not in txt:
        txt = txt.replace(
            'drf-spectacular = ">=0.27.0"\n',
            'drf-spectacular = ">=0.27.0"\ndjango-cors-headers = ">=4.3.0"\n',
        )
        pyproj.write_text(txt, encoding="utf-8", newline="\n")

    print("[3/3] Configuring CORS in backend/settings/base.py...")
    base_py = BACKEND_DIR / "settings/base.py"
    btxt = base_py.read_text(encoding="utf-8")
    if '"corsheaders"' not in btxt:
        btxt = btxt.replace(
            '"drf_spectacular",\n',
            '"drf_spectacular",\n    "corsheaders",\n',
        )
    if "corsheaders.middleware.CorsMiddleware" not in btxt:
        btxt = btxt.replace(
            '"django.middleware.security.SecurityMiddleware",\n',
            '"django.middleware.security.SecurityMiddleware",\n    "corsheaders.middleware.CorsMiddleware",\n',
        )
    if "CORS_ALLOW_ALL_ORIGINS" not in btxt:
        btxt += (
            "\n# --- CORS for decoupled React Frontend ---\n"
            'CORS_ALLOW_ALL_ORIGINS = os.getenv("CORS_ALLOW_ALL_ORIGINS", "True").lower() in ("true", "1", "yes")\n'
            "CORS_ALLOW_CREDENTIALS = True\n"
        )
    base_py.write_text(btxt, encoding="utf-8", newline="\n")
    print("Done! Backend is cleanly isolated inside backend/ with CORS enabled.")


if __name__ == "__main__":
    main()
