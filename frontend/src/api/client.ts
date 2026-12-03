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

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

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
