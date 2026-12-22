import React, { useEffect, useState } from 'react';
import { fetchHyperionDesigns, fetchHyperionHardware, HyperionDesign, HyperionHardware } from '../api/hyperion';
import { addPartToCurrentOrder, searchSpareParts, SparePartItem } from '../api/spareParts';

export default function HyperionWorkspace() {
  const [subTab, setSubTab] = useState<'hardware' | 'designs'>('hardware');
  const [hardware, setHardware] = useState<HyperionHardware[]>([]);
  const [designs, setDesigns] = useState<HyperionDesign[]>([]);
  const [designQuery, setDesignQuery] = useState('');
  const [selectedHw, setSelectedHw] = useState<HyperionHardware | null>(null);
  const [matchedParts, setMatchedParts] = useState<SparePartItem[]>([]);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    fetchHyperionHardware().then(setHardware).catch((e) => setMsg(e.message));
    fetchHyperionDesigns().then(setDesigns).catch(() => {});
  }, []);

  const handleFindParts = async (hw: HyperionHardware) => {
    setSelectedHw(hw);
    setMsg('Шукаю запчастини в DocFlow AI...');
    const keyword = hw.hardware.split(' ')[0];
    const list = await searchSpareParts(keyword);
    setMatchedParts(list);
    setMsg('');
  };

  const handleOrderPart = async (part: SparePartItem) => {
    const order = await addPartToCurrentOrder(part.id, 1);
    setMsg(`Додано ${part.article} у замовлення №${order.order_number}`);
  };

  return (
    <main className="workspace-grid">
      <section className="left-panel">
        <div style={{ display: 'flex', gap: 6, marginBottom: 10 }}>
          <button className={`btn ${subTab === 'hardware' ? 'btn-primary' : 'btn-outline'}`} onClick={() => setSubTab('hardware')}>
            Обладнання цехів ({hardware.length})
          </button>
          <button className={`btn ${subTab === 'designs' ? 'btn-primary' : 'btn-outline'}`} onClick={() => setSubTab('designs')}>
            Каталог Дизайнів (→ 1С)
          </button>
        </div>

        {subTab === 'hardware' ? (
          <div className="docs-list">
            {hardware.map((hw) => (
              <div key={hw.hardware_id} className={`doc-card ${selectedHw?.hardware_id === hw.hardware_id ? 'active' : ''}`}>
                <div className="doc-card-header">
                  <span className="doc-card-title">{hw.hardware}</span>
                  <span className="code-tag">ID: {hw.hardware_id}</span>
                </div>
                <div className="doc-card-summary">Група: {hw.group_name || '—'} | Дільниця: {hw.section_name || '—'}</div>
                <div className="doc-card-footer">
                  <button className="btn btn-green" style={{ marginLeft: 'auto', padding: '4px 10px' }} onClick={() => handleFindParts(hw)}>
                    Запчастини ЗІП →
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <>
            <div className="search-box">
              <input
                type="text"
                className="form-input"
                placeholder="Назва дизайну або EAN..."
                value={designQuery}
                onChange={(e) => setDesignQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchHyperionDesigns(designQuery).then(setDesigns)}
              />
              <button className="btn btn-primary" onClick={() => fetchHyperionDesigns(designQuery).then(setDesigns)}>Знайти</button>
            </div>
            <div className="docs-list">
              {designs.map((d) => (
                <div key={d.design_ean} className="doc-card">
                  <div className="doc-card-header">
                    <span className="doc-card-title">{d.design_name}</span>
                    <span className="code-tag">1С: {d.code_1c || '—'}</span>
                  </div>
                  <div className="doc-card-summary">
                    EAN: {d.design_ean} | Колекція: {d.collection_name || '—'} | {d.width}x{d.height} мм | Сорт: {d.quality || '—'}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </section>

      <section className="right-panel">
        <div className="viewer-header">
          <strong style={{ fontSize: 15 }}>
            {selectedHw ? `Запчастини для: ${selectedHw.hardware}` : 'Зв’язок Гіперіон 2.0 ↔ Каталог ЗІП'}
          </strong>
          <a href="http://localhost:8002/admin/" target="_blank" rel="noreferrer" className="btn btn-indigo">
            Відкрити адмінку Гіперіона ↗
          </a>
        </div>
        <div className="viewer-body">
          {msg && <div className="summary-banner">{msg}</div>}
          {matchedParts.map((p) => (
            <div key={p.id} className="doc-card">
              <div className="doc-card-header">
                <span className="doc-card-title">{p.article} — {p.name}</span>
                <span className="code-tag">Склад: {p.stock_qty} {p.unit_measure}</span>
              </div>
              <div className="doc-card-footer">
                <span className="tag">{p.catalog_name || 'ЗІП'}</span>
                <button className="btn btn-green" style={{ marginLeft: 'auto', padding: '4px 10px' }} onClick={() => handleOrderPart(p)}>
                  + В замовлення
                </button>
              </div>
            </div>
          ))}
          {!selectedHw && (
            <p style={{ color: '#64748b', textAlign: 'center', marginTop: 80 }}>
              Оберіть верстат ліворуч і натисніть «Запчастини ЗІП →», щоб підібрати деталі та замовити їх у 1 клік.
            </p>
          )}
        </div>
      </section>
    </main>
  );
}
