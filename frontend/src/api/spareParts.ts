export interface SparePartItem {
  id: number;
  legacy_id: number | null;
  article: string;
  name: string;
  assembly_name: string;
  table_code: string;
  position_code: string;
  unit_qty: number;
  unit_measure: string;
  stock_qty: number;
  note: string;
  catalog_name: string;
  document_id: number | null;
}

export interface OrderLine {
  id: number;
  part: number;
  article: string;
  part_name: string;
  quantity: number;
  unit_measure: string;
  order_date: string | null;
}

export interface PurchaseOrderData {
  id: number;
  order_number: number;
  status: string;
  status_display: string;
  created_date: string | null;
  note: string;
  items: OrderLine[];
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

function getCsrfToken(): string {
  const match = document.cookie.match('(^|;) ?csrftoken=([^;]*)(;|$)');
  return match ? match[2] : '';
}

export async function searchSpareParts(query = ''): Promise<SparePartItem[]> {
  const url = query
    ? `${API_BASE}/api/spare-parts/parts/?q=${encodeURIComponent(query)}`
    : `${API_BASE}/api/spare-parts/parts/`;
  const res = await fetch(url, { credentials: 'include' });
  if (!res.ok) throw new Error(`API ${res.status}`);
  const data = await res.json();
  return Array.isArray(data) ? data : (data.results || []);
}

export async function fetchOrders(): Promise<PurchaseOrderData[]> {
  const res = await fetch(`${API_BASE}/api/spare-parts/orders/`, { credentials: 'include' });
  if (!res.ok) throw new Error(`API ${res.status}`);
  const data = await res.json();
  return Array.isArray(data) ? data : (data.results || []);
}

export async function addPartToCurrentOrder(partId: number, quantity = 1): Promise<PurchaseOrderData> {
  const res = await fetch(`${API_BASE}/api/spare-parts/orders/add-part/`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
    body: JSON.stringify({ part_id: partId, quantity }),
  });
  if (!res.ok) throw new Error(`API ${res.status}`);
  return await res.json();
}
