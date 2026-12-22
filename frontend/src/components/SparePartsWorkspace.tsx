import React, { useEffect, useState } from 'react';
import {
  addPartToCurrentOrder,
  fetchOrders,
  PurchaseOrderData,
  searchSpareParts,
  SparePartItem,
} from '../api/spareParts';

export default function SparePartsWorkspace() {
  const [query, setQuery] = useState('');
  const [parts, setParts] = useState<SparePartItem[]>([]);
  const [orders, setOrders] = useState<PurchaseOrderData[]>([]);
  const [selectedOrder, setSelectedOrder] = useState<PurchaseOrderData | null>(null);
  const [loading, setLoading] = useState(false);

  const loadParts = async (q = '') => {
    setLoading(true);
    try {
      const list = await searchSpareParts(q);
      setParts(list);
    } finally {
      setLoading(false);
    }
  };

  const loadOrders = async () => {
    const list = await fetchOrders();
    setOrders(list);
    if (list.length > 0) {
      const current = list.find((o) => o.status === 'current') || list[0];
      setSelectedOrder(current);
    }
  };

  useEffect(() => {
    loadParts();
    loadOrders();
  }, []);

  const handleAddPart = async (part: SparePartItem) => {
    const updatedOrder = await addPartToCurrentOrder(part.id, 1);
    setSelectedOrder(updatedOrder);
    await loadOrders();
  };

  return (
    <main className="workspace-grid">
      <section className="left-panel">
        <div className="search-box">
          <input
            type="text"
            className="form-input"
            placeholder="Артикул, назва, вузол або таблиця..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadParts(query)}
          />
          <button className="btn btn-primary" onClick={() => loadParts(query)}>Знайти</button>
        </div>

        <div className="docs-list">
          {loading && <p style={{ color: '#94a3b8', fontSize: 13 }}>Пошук у каталозі ЗІП...</p>}
          {!loading && parts.length === 0 && (
            <p style={{ color: '#94a3b8', fontSize: 13 }}>Запчастин за запитом не знайдено.</p>
          )}
          {parts.map((p) => (
            <div key={p.id} className="doc-card">
              <div className="doc-card-header">
                <span className="doc-card-title">{p.article}</span>
                <span className="code-tag">Склад: {p.stock_qty} {p.unit_measure}</span>
              </div>
              <div style={{ fontSize: 13, color: '#f1f5f9', marginBottom: 4 }}>{p.name}</div>
              <div className="doc-card-summary">
                Вузол: {p.assembly_name || '—'} | Табл/Поз: {p.table_code || '—'} / {p.position_code || '—'}
              </div>
              <div className="doc-card-footer">
                <span className="tag">{p.catalog_name || 'Без каталогу'}</span>
                <button
                  className="btn btn-green"
                  style={{ marginLeft: 'auto', padding: '4px 10px' }}
                  onClick={() => handleAddPart(p)}
                >
                  + В замовлення
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="right-panel">
        <div className="viewer-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <strong style={{ fontSize: 15 }}>Замовлення ЗІП:</strong>
            <select
              className="form-input"
              style={{ maxWidth: 280, padding: '5px 8px' }}
              value={selectedOrder?.id || ''}
              onChange={(e) => {
                const found = orders.find((o) => o.id === Number(e.target.value));
                if (found) setSelectedOrder(found);
              }}
            >
              {orders.map((o) => (
                <option key={o.id} value={o.id}>
                  №{o.order_number} — {o.status_display} ({o.items.length} поз.)
                </option>
              ))}
            </select>
          </div>

          {selectedOrder && (
            <div style={{ display: 'flex', gap: 8 }}>
              <a href={`/api/spare-parts/orders/${selectedOrder.id}/export-excel/`} className="btn btn-green">
                Excel (.xlsx) ↓
              </a>
              <a href={`/api/spare-parts/orders/${selectedOrder.id}/export-word/`} className="btn btn-primary">
                Word (.docx) ↓
              </a>
            </div>
          )}
        </div>

        <div className="viewer-body">
          {selectedOrder ? (
            <>
              <div className="summary-banner">
                <strong>Замовлення №{selectedOrder.order_number}</strong> ({selectedOrder.status_display})
                <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>
                  Дата: {selectedOrder.created_date || '—'} | Примітка: {selectedOrder.note || '—'}
                </div>
              </div>

              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                  <thead>
                    <tr style={{ background: '#1e293b', textAlign: 'left', borderBottom: '1px solid #334155' }}>
                      <th style={{ padding: 10 }}>№</th>
                      <th style={{ padding: 10 }}>Артикул</th>
                      <th style={{ padding: 10 }}>Найменування</th>
                      <th style={{ padding: 10 }}>К-сть</th>
                      <th style={{ padding: 10 }}>Од.</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedOrder.items.map((item, i) => (
                      <tr key={item.id} style={{ borderBottom: '1px solid #1e293b' }}>
                        <td style={{ padding: 10, color: '#94a3b8' }}>{i + 1}</td>
                        <td style={{ padding: 10, color: '#60a5fa', fontWeight: 600 }}>{item.article}</td>
                        <td style={{ padding: 10 }}>{item.part_name}</td>
                        <td style={{ padding: 10 }}>{item.quantity}</td>
                        <td style={{ padding: 10 }}>{item.unit_measure}</td>
                      </tr>
                    ))}
                    {selectedOrder.items.length === 0 && (
                      <tr>
                        <td colSpan={5} style={{ padding: 16, color: '#94a3b8', textAlign: 'center' }}>
                          У цьому замовленні поки немає позицій. Натисніть «+ В замовлення» ліворуч.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <p style={{ color: '#64748b', textAlign: 'center', marginTop: 80 }}>
              Оберіть замовлення зі списку або додайте деталь із каталогу ліворуч.
            </p>
          )}
        </div>
      </section>
    </main>
  );
}
