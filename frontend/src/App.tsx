import React, { useEffect, useState } from 'react';
import { ApprovedDocument, askAssistant, fetchApprovedDocuments } from './api/client';
import SparePartsWorkspace from './components/SparePartsWorkspace';
import HyperionWorkspace from './components/HyperionWorkspace';

const toRelativeMedia = (url: string | null): string => {
  if (!url) return '';
  try {
    return new URL(url).pathname;
  } catch {
    return url;
  }
};

export default function App() {
  const [activeTab, setActiveTab] = useState<'docs' | 'parts' | 'hyperion'>('docs');
  const [docs, setDocs] = useState<ApprovedDocument[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<ApprovedDocument | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [question, setQuestion] = useState('');
  const [aiAnswer, setAiAnswer] = useState('');
  const [asking, setAsking] = useState(false);

  const loadDocuments = async (q = '') => {
    setLoadingDocs(true);
    setErrorMsg('');
    try {
      const list = await fetchApprovedDocuments(q);
      setDocs(list);
      if (list.length > 0 && !selectedDoc) setSelectedDoc(list[0]);
    } catch (err: any) {
      setErrorMsg(`Помилка завантаження (${err.message}). Увійдіть через /admin/.`);
    } finally {
      setLoadingDocs(false);
    }
  };

  useEffect(() => { loadDocuments(); }, []);

  const handleAsk = async () => {
    if (!question.trim() || asking) return;
    setAsking(true);
    setAiAnswer('Аналізую технічну документацію...');
    try {
      const answer = await askAssistant(question.trim(), selectedDoc ? selectedDoc.id : null);
      setAiAnswer(answer);
    } catch (err: any) {
      setAiAnswer(`Помилка: ${err.message}`);
    } finally {
      setAsking(false);
    }
  };

  return (
    <>
      <header className="topbar">
        <div className="brand">
          <span className="badge">DocFlow AI</span>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              className={`btn ${activeTab === 'docs' ? 'btn-primary' : 'btn-outline'}`}
              onClick={() => setActiveTab('docs')}
            >
              Мануали та Схеми
            </button>
            <button
              className={`btn ${activeTab === 'parts' ? 'btn-primary' : 'btn-outline'}`}
              onClick={() => setActiveTab('parts')}
            >
              Каталог ЗІП та Замовлення
            </button>
            <button
              className={`btn ${activeTab === 'hyperion' ? 'btn-primary' : 'btn-outline'}`}
              onClick={() => setActiveTab('hyperion')}
            >
              Гіперіон 2.0 (Виробництво)
            </button>
          </div>
        </div>
        <nav className="nav-links">
          <a href="https://sacmi.space" target="_blank" rel="noreferrer" className="btn">SACMI SPACE ↗</a>
          <a href="https://systemceramics.com" target="_blank" rel="noreferrer" className="btn">System Ceramics ↗</a>
          <a href="http://localhost:8002" target="_blank" rel="noreferrer" className="btn btn-indigo">Гіперіон 2.0 ↗</a>
          <a href="/api/docs/" target="_blank" rel="noreferrer" className="btn btn-outline">Swagger API</a>
          <a href="/admin/" className="btn btn-green">Модерація (Admin)</a>
        </nav>
      </header>

      {activeTab === 'parts' ? (
        <SparePartsWorkspace />
      ) : activeTab === 'hyperion' ? (
        <HyperionWorkspace />
      ) : (
        <main className="workspace-grid">
          <section className="left-panel">
            <div className="search-box">
              <input
                type="text"
                className="form-input"
                placeholder="Пошук за назвою, кодом (MC000561), тегом..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && loadDocuments(searchQuery)}
              />
              <button className="btn btn-primary" onClick={() => loadDocuments(searchQuery)}>Знайти</button>
            </div>

            <div className="docs-list">
              {loadingDocs && <p style={{ color: '#94a3b8', fontSize: 13 }}>Завантаження...</p>}
              {errorMsg && (
                <p style={{ color: '#f87171', fontSize: 13 }}>
                  {errorMsg} <a href="/admin/login/?next=/" style={{ color: '#60a5fa' }}>Увійти</a>
                </p>
              )}
              {!loadingDocs && !errorMsg && docs.length === 0 && (
                <p style={{ color: '#94a3b8', fontSize: 13 }}>Затверджених документів не знайдено.</p>
              )}
              {docs.map((doc) => (
                <div
                  key={doc.id}
                  className={`doc-card ${selectedDoc?.id === doc.id ? 'active' : ''}`}
                  onClick={() => setSelectedDoc(doc)}
                >
                  <div className="doc-card-header">
                    <span className="doc-card-title">{doc.title}</span>
                    <span className="code-tag">{doc.inventory_code || 'Без коду'}</span>
                  </div>
                  <div className="doc-card-summary">{doc.summary || 'Анотація відсутня'}</div>
                  <div className="doc-card-footer">
                    {doc.tags.map((t) => <span key={t} className="tag">#{t}</span>)}
                    <span className="scheme-count">Схем: {doc.pages.length}</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="chat-box">
              <div className="chat-meta">
                <span>ШІ-асистент по документації</span>
                <span style={{ color: '#60a5fa' }}>{selectedDoc ? `Контекст: ${selectedDoc.title}` : 'По всій базі'}</span>
              </div>
              {aiAnswer && <div className="ai-answer">{aiAnswer}</div>}
              <div style={{ display: 'flex', gap: 8 }}>
                <input
                  type="text"
                  className="form-input"
                  placeholder="Запитайте про вузол або схему..."
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
                />
                <button className="btn btn-green" disabled={asking} onClick={handleAsk}>
                  {asking ? '...' : 'Запитати'}
                </button>
              </div>
            </div>
          </section>

          <section className="right-panel">
            {selectedDoc ? (
              <>
                <div className="viewer-header">
                  <div>
                    <h2 style={{ fontSize: 16 }}>{selectedDoc.title}</h2>
                    <p style={{ fontSize: 12, color: '#94a3b8', marginTop: 3 }}>
                      Код: {selectedDoc.inventory_code || '—'} | Оброблено: {selectedDoc.ai_provider_used || '—'}
                    </p>
                  </div>
                  {selectedDoc.uploaded_file && (
                    <a href={toRelativeMedia(selectedDoc.uploaded_file)} target="_blank" rel="noreferrer" className="btn btn-primary">
                      Відкрити PDF ↗
                    </a>
                  )}
                </div>
                <div className="viewer-body">
                  <div className="summary-banner">
                    <strong style={{ color: '#60a5fa', display: 'block', marginBottom: 4 }}>Анотація документа:</strong>
                    {selectedDoc.summary || '—'}
                  </div>
                  <h3 style={{ fontSize: 14, color: '#cbd5e1', marginBottom: 12 }}>
                    Витягнуті схеми та креслення ({selectedDoc.pages.length})
                  </h3>
                  <div className="schemes-grid">
                    {selectedDoc.pages.length === 0 && (
                      <p style={{ color: '#94a3b8', fontSize: 13 }}>Для цього документа не збережено графічних схем.</p>
                    )}
                    {selectedDoc.pages.map((p) => (
                      <div key={p.id} className="scheme-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                          <strong style={{ color: '#60a5fa' }}>Сторінка {p.page_number}</strong>
                          {p.scheme_image && (
                            <a href={toRelativeMedia(p.scheme_image)} target="_blank" rel="noreferrer" style={{ color: '#94a3b8', textDecoration: 'none' }}>
                              Оригінал ↗
                            </a>
                          )}
                        </div>
                        {p.scheme_image && <img src={toRelativeMedia(p.scheme_image)} alt={`Сторінка ${p.page_number}`} />}
                        {p.vision_description && <div className="scheme-desc">{p.vision_description}</div>}
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="viewer-body">
                <p style={{ color: '#64748b', textAlign: 'center', marginTop: 80, fontSize: 14 }}>
                  Оберіть затверджений документ ліворуч для перегляду схем та PDF.
                </p>
              </div>
            )}
          </section>
        </main>
      )}
    </>
  );
}
