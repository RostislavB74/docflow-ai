export interface HyperionHardware {
  hardware_id: number;
  hardware: string;
  group_name: string;
  section_name: string;
  is_active: boolean;
  descr: string | null;
}

export interface HyperionDesign {
  design_ean: string;
  design_code: number | null;
  design_name: string;
  collection_name: string;
  tile_type_name: string;
  quality: string | null;
  tone: string | null;
  caliber: number | null;
  width: number | null;
  height: number | null;
  code_1c: number | null;
}

const HYPERION_API = (import.meta.env.VITE_HYPERION_API_URL || 'http://localhost:8002/api').replace(/\/$/, '');

export async function fetchHyperionHardware(): Promise<HyperionHardware[]> {
  const res = await fetch(`${HYPERION_API}/equipments/hardware/`);
  if (!res.ok) throw new Error(`Hyperion API ${res.status}`);
  const data = await res.json();
  return Array.isArray(data) ? data : (data.results || []);
}

export async function fetchHyperionDesigns(query = ''): Promise<HyperionDesign[]> {
  const url = query
    ? `${HYPERION_API}/products/designs/?active_only=1&q=${encodeURIComponent(query)}`
    : `${HYPERION_API}/products/designs/?active_only=1`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Hyperion API ${res.status}`);
  const data = await res.json();
  return Array.isArray(data) ? data : (data.results || []);
}
