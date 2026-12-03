from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    write_file(
        "frontend/src/styles/portal.css",
        """
:root {
  --bg-dark: #0f172a; --bg-panel: #162032; --bg-card: #1e293b; --bg-card-hover: #243249;
  --border-color: #334155; --text-main: #f1f5f9; --text-muted: #94a3b8;
  --accent-blue: #2563eb; --accent-blue-light: #60a5fa; --accent-green: #059669; --accent-indigo: #4338ca;
}
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
body { background: var(--bg-dark); color: var(--text-main); height: 100vh; overflow: hidden; }
#root { height: 100%; display: flex; flex-direction: column; }
.topbar { background: var(--bg-card); border-bottom: 1px solid var(--border-color); padding: 10px 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; }
.brand { display: flex; align-items: center; gap: 10px; }
.badge { background: var(--accent-blue); color: #fff; font-weight: 700; padding: 4px 10px; border-radius: 6px; font-size: 13px; }
.nav-links { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.btn { text-decoration: none; color: #e2e8f0; background: var(--border-color); padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 500; border: none; cursor: pointer; transition: 0.15s; display: inline-block; }
.btn:hover { background: var(--accent-blue); color: #fff; }
.btn-primary { background: var(--accent-blue); color: #fff; }
.btn-indigo { background: var(--accent-indigo); }
.btn-green { background: var(--accent-green); color: #fff; }
.btn-outline { background: transparent; border: 1px solid #475569; }
.workspace-grid { flex: 1; display: grid; grid-template-columns: 420px 1fr; overflow: hidden; }
@media (max-width: 900px) { .workspace-grid { grid-template-columns: 1fr; overflow-y: auto; } body { height: auto; overflow: auto; } }
.left-panel { border-right: 1px solid var(--border-color); display: flex; flex-direction: column; background: var(--bg-panel); overflow: hidden; }
.search-box { padding: 12px; border-bottom: 1px solid var(--border-color); display: flex; gap: 8px; background: var(--bg-card); }
.form-input { flex: 1; background: var(--bg-dark); border: 1px solid #475569; color: #f8fafc; padding: 8px 12px; border-radius: 6px; font-size: 13px; outline: none; }
.form-input:focus { border-color: #3b82f6; }
.docs-list { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
.doc-card { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; cursor: pointer; transition: 0.15s; }
.doc-card:hover, .doc-card.active { border-color: #3b82f6; background: var(--bg-card-hover); }
.doc-card-header { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.doc-card-title { color: #93c5fd; font-size: 14px; font-weight: 600; }
.code-tag { background: var(--border-color); color: #cbd5e1; font-size: 11px; padding: 2px 7px; border-radius: 4px; }
.doc-card-summary { color: var(--text-muted); font-size: 12px; line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.doc-card-footer { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
.tag { background: var(--bg-dark); color: var(--text-muted); font-size: 11px; padding: 2px 6px; border-radius: 4px; }
.scheme-count { margin-left: auto; background: #064e3b; color: #6ee7b7; font-size: 11px; padding: 2px 7px; border-radius: 4px; }
.chat-box { border-top: 1px solid var(--border-color); padding: 12px; background: var(--bg-card); }
.chat-meta { display: flex; justify-content: space-between; font-size: 11px; color: var(--text-muted); margin-bottom: 6px; }
.ai-answer { background: var(--bg-dark); border: 1px solid var(--border-color); border-radius: 6px; padding: 10px; font-size: 12px; line-height: 1.5; max-height: 150px; overflow-y: auto; margin-bottom: 8px; white-space: pre-wrap; }
.right-panel { display: flex; flex-direction: column; overflow: hidden; background: var(--bg-dark); }
.viewer-header { padding: 12px 18px; border-bottom: 1px solid var(--border-color); background: var(--bg-panel); display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.viewer-body { flex: 1; overflow-y: auto; padding: 18px; }
.summary-banner { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px; font-size: 13px; line-height: 1.5; margin-bottom: 18px; }
.schemes-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 16px; }
.scheme-card { background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; }
.scheme-card img { width: 100%; max-height: 440px; object-fit: contain; background: #fff; border-radius: 6px; margin: 8px 0; }
.scheme-desc { font-size: 12px; color: #cbd5e1; background: var(--bg-dark); padding: 8px; border-radius: 6px; line-height: 1.4; }
""",
    )
    write_file(
        "frontend/src/api/client.ts",
        """
export interface DocumentPage {
  id: number;
  page_number: number;
  has_scheme: boolean;
  scheme_image: string | null;
  vision_description: string;
}

export interface ApprovedDocument {
  id: number;
  title: string;
  inventory_code: string;
  security_level: string;
  summary: string;
  tags: string[];
  uploaded_file: string | null;
  ai_provider_used: string;
  pages: DocumentPage[];
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\\/$/, '');

function getCsrfToken(): string {
  const match = document.cookie.match('(^|;) ?csrftoken=([^;]*)(;|$)');
  return match ? match[2] : '';
}

export async function fetchApprovedDocuments(query = ''): Promise<ApprovedDocument[]> {
  const url = query
    ? `${API_BASE}/api/documents/approved/?q=${encodeURIComponent(query)}`
    : `${API_BASE}/api/documents/approved/`;
  const res = await fetch(url, { credentials: 'include' });
  if (!res.ok) throw new Error(`API ${res.status}`);
  const data = await res.json();
  return Array.isArray(data) ? data : (data.results || []);
}

export async function askAssistant(question: string, documentId: number | null): Promise<string> {
  const res = await fetch(`${API_BASE}/api/portal/ask/`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
    body: JSON.stringify({ question, document_id: documentId }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `API ${res.status}`);
  return data.answer || 'Відповідь відсутня.';
}
""",
    )
    print("11_2: CSS and API client created.")


if __name__ == "__main__":
    main()
