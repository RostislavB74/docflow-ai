from pathlib import Path
from unicodedata import name

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("Generating templates/portal/workspace.html...")
    write_file(
        "templates/portal/workspace.html",
        """
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DocFlow AI — Робоче місце інженера</title>
    <script src="https://tailwindcss.com"></script>
</head>
<body class="bg-slate-900 text-slate-100 h-screen flex flex-col overflow-hidden">
    <!-- Top Header & External Portals -->
    <header class="bg-slate-800 border-b border-slate-700 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-3">
            <span class="bg-blue-600 text-white font-bold px-2.5 py-1 rounded text-sm">DocFlow AI</span>
            <h1 class="font-semibold text-base text-slate-200">Робоче місце інженера</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2 text-xs">
            <a href="{{ external_links.sacmi }}" target="_blank" class="px-3 py-1.5 rounded bg-slate-700 hover:bg-blue-600 transition font-medium">SACMI SPACE ↗</a>
            <a href="{{ external_links.system_ceramics }}" target="_blank" class="px-3 py-1.5 rounded bg-slate-700 hover:bg-blue-600 transition font-medium">System Ceramics ↗</a>
            <a href="{{ external_links.hyperion }}" target="_blank" class="px-3 py-1.5 rounded bg-indigo-700 hover:bg-indigo-600 transition font-medium">Гіперіон 2.0 ↗</a>
            <span class="text-slate-600">|</span>
            <a href="/api/docs/" target="_blank" class="px-2.5 py-1.5 rounded border border-slate-600 hover:bg-slate-700">Swagger API</a>
            {% if user.is_staff %}
            <a href="/admin/" class="px-3 py-1.5 rounded bg-emerald-700 hover:bg-emerald-600 font-medium">Модерація (Admin)</a>
            {% endif %}
        </div>
    </header>

    <!-- Main Split-Screen Workspace -->
    <main class="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
        <!-- Left Panel: Search, Docs List & AI Assistant -->
        <section class="lg:col-span-5 border-r border-slate-700 flex flex-col h-full overflow-hidden bg-slate-850">
            <div class="p-3 border-b border-slate-700 bg-slate-800/60">
                <div class="flex gap-2">
                    <input id="searchInput" type="text" placeholder="Пошук за назвою, кодом (MC000561), тегом..."
                        class="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500">
                    <button onclick="loadDocs()" class="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-sm font-medium">Знайти</button>
                </div>
            </div>

            <!-- Documents List -->
            <div id="docsList" class="flex-1 overflow-y-auto p-3 space-y-2">
                <p class="text-slate-400 text-sm">Завантаження затверджених документів...</p>
            </div>

            <!-- AI Chat Box -->
            <div class="border-t border-slate-700 p-3 bg-slate-800/80">
                <div class="text-xs text-slate-400 mb-1.5 flex justify-between">
                    <span>ШІ-асистент по технічній документації</span>
                    <span id="aiScopeLabel" class="text-blue-400">По всій базі</span>
                </div>
                <div id="aiResponse" class="hidden mb-2 p-2.5 rounded bg-slate-900 border border-slate-700 text-xs text-slate-200 max-h-36 overflow-y-auto whitespace-pre-wrap"></div>
                <div class="flex gap-2">
                    <input id="aiQuestion" type="text" placeholder="Запитайте про налаштування вузла або схему..."
                        class="w-full bg-slate-900 border border-slate-600 rounded px-3 py-1.5 text-sm focus:outline-none focus:border-blue-500">
                    <button onclick="askAI()" id="askBtn" class="bg-emerald-600 hover:bg-emerald-500 px-3.5 py-1.5 rounded text-sm font-medium">Запитати</button>
                </div>
            </div>
        </section>

        <!-- Right Panel: Visual Viewer (Schemes & PDF) -->
        <section class="lg:col-span-7 flex flex-col h-full overflow-hidden bg-slate-900">
            <div id="viewerHeader" class="p-3 border-b border-slate-700 bg-slate-800/40 flex items-center justify-between">
                <div>
                    <h2 id="docTitle" class="font-semibold text-base text-slate-200">Оберіть документ зі списку ліворуч</h2>
                    <p id="docMeta" class="text-xs text-slate-400 mt-0.5">Тут відображатимуться анотація, оригінальний PDF та креслення вузлів</p>
                </div>
                <a id="pdfLink" href="#" target="_blank" class="hidden px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-xs font-medium">Відкрити PDF ↗</a>
            </div>

            <div id="viewerContent" class="flex-1 overflow-y-auto p-4 space-y-4">
                <div class="text-center text-slate-500 mt-20">
                    <p class="text-sm">Натисніть на будь-який мануал ліворуч, щоб переглянути його схеми та опис.</p>
                </div>
            </div>
        </section>
    </main>

    <script>
        let selectedDocId = null;

        function getCookie(name) {
            const v = document.cookie.match('(^|;) ?' + name + '=([^;]*)(;|$)');
            return v ? v[2] : null;
        }

        async function loadDocs() {
            const q = document.getElementById('searchInput').value.trim();
            const url = q ? `/api/documents/approved/?q=${encodeURIComponent(q)}` : '/api/documents/approved/';
            const res = await fetch(url);
            const data = await res.json();
            const items = Array.isArray(data) ? data : (data.results || []);
            const container = document.getElementById('docsList');

            if (!items.length) {
                container.innerHTML = '<p class="text-slate-400 text-sm">Затверджених документів не знайдено. Перевірте статус модерації в Admin.</p>';
                return;
            }

            container.innerHTML = items.map(doc => `
                <div onclick='selectDoc(${JSON.stringify(doc).replace(/'/g, "&#39;")})'
                     class="p-3 rounded border border-slate-700 bg-slate-800/50 hover:border-blue-500 cursor-pointer transition">
                    <div class="flex justify-between items-start gap-2">
                        <h3 class="font-medium text-sm text-blue-300">${doc.title}</h3>
                        <span class="text-[11px] px-2 py-0.5 rounded bg-slate-700 text-slate-300">${doc.inventory_code || 'Без коду'}</span>
                    </div>
                    <p class="text-xs text-slate-400 mt-1 line-clamp-2">${doc.summary || 'Анотація відсутня'}</p>
                    <div class="mt-2 flex flex-wrap gap-1">
                        ${(doc.tags || []).map(t => `<span class="text-[10px] px-1.5 py-0.5 rounded bg-slate-700/80 text-slate-300">#${t}</span>`).join('')}
                        <span class="text-[10px] px-1.5 py-0.5 rounded bg-emerald-900/50 text-emerald-300 ml-auto">Схем: ${(doc.pages || []).length}</span>
                    </div>
                </div>
            `).join('');
        }

        function selectDoc(doc) {
            selectedDocId = doc.id;
            document.getElementById('aiScopeLabel').innerText = `Контекст: ${doc.title}`;
            document.getElementById('docTitle').innerText = doc.title;
            document.getElementById('docMeta').innerText = `Код: ${doc.inventory_code || '—'} | Оброблено: ${doc.ai_provider_used || '—'}`;

            const pdfBtn = document.getElementById('pdfLink');
            if (doc.uploaded_file) {
                pdfBtn.href = doc.uploaded_file;
                pdfBtn.classList.remove('hidden');
            } else {
                pdfBtn.classList.add('hidden');
            }

            const pagesHtml = (doc.pages || []).map(p => `
                <div class="border border-slate-700 rounded-lg bg-slate-800/40 p-3">
                    <div class="flex justify-between items-center mb-2">
                        <span class="text-xs font-semibold text-blue-400">Сторінка ${p.page_number}</span>
                        ${p.scheme_image ? `<a href="${p.scheme_image}" target="_blank" class="text-xs text-slate-400 hover:text-white">Відкрити оригінал ↗</a>` : ''}
                    </div>
                    ${p.scheme_image ? `<img src="${p.scheme_image}" class="w-full max-h-[480px] object-contain bg-white rounded p-1 mb-2">` : ''}
                    ${p.vision_description ? `<p class="text-xs text-slate-300 bg-slate-900/80 p-2 rounded">${p.vision_description}</p>` : ''}
                </div>
            `).join('');

            document.getElementById('viewerContent').innerHTML = `
                <div class="p-3 rounded bg-slate-800/70 border border-slate-700 text-xs text-slate-200">
                    <strong class="text-blue-400 block mb-1">Анотація документа:</strong>
                    ${doc.summary || '—'}
                </div>
                <h3 class="text-sm font-semibold text-slate-300">Витягнуті схеми та креслення (${(doc.pages || []).length})</h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                    ${pagesHtml || '<p class="text-xs text-slate-400">Для цього документа не збережено графічних схем.</p>'}
                </div>
            `;
        }

        async function askAI() {
            const input = document.getElementById('aiQuestion');
            const question = input.value.trim();
            if (!question) return;

            const btn = document.getElementById('askBtn');
            const box = document.getElementById('aiResponse');
            btn.disabled = true;
            btn.innerText = '...';
            box.classList.remove('hidden');
            box.innerText = 'Аналізую документацію...';
            try {
            const res = await fetch('/api/portal/ask/', {
            method: 'POST',
            headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ question, document_id: selectedDocId })
            });
            const data = await res.json();
            box.innerText = data.answer || data.error || 'Помилка відповіді';
            } catch (e) {
            box.innerText = 'Помилка з’єднання з сервером.';
            } finally {
            btn.disabled = false;
            btn.innerText = 'Запитати';
            }
            }
            document.getElementById('searchInput').addEventListener('keydown', e => { if (e.key === 'Enter') loadDocs(); });
            document.getElementById('aiQuestion').addEventListener('keydown', e => { if (e.key === 'Enter') askAI(); });
            loadDocs();



            """,
                )
    print("Done! Portal template created successfully.")
    if __name__ == "__main__":
        main()
    