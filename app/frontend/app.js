// -------- helpers --------
const api = (path, opts = {}) => fetch(`/v1${path}`, opts).then(r => r.json());
const $ = s => document.querySelector(s);
const on = (el, ev, fn) => el && el.addEventListener(ev, fn);

// Persist theme
(function initTheme(){
  const saved = localStorage.getItem("theme") || "dark";
  if (saved === "light") document.documentElement.classList.add("light");
})();

on($('#toggleTheme'), 'click', () => {
  document.documentElement.classList.toggle('light');
  const mode = document.documentElement.classList.contains('light') ? 'light' : 'dark';
  localStorage.setItem('theme', mode);
});

// -------- Upload: drag & drop + progress --------
let selectedFile = null;

function setUploadProgress(p){
  const wrap = $('#uploadProgress');
  const bar = $('#uploadProgress .bar');
  if (!wrap || !bar) return;
  wrap.classList.remove('hidden');
  bar.style.width = `${p}%`;
  if (p >= 100) setTimeout(() => wrap.classList.add('hidden'), 500);
}

function setUploadStatus(text, isError = false){
  const el = $('#uploadStatus');
  if (!el) return;
  el.textContent = text || '';
  el.style.color = isError ? '#e74c3c' : '';
}

function humanKB(n){ return `${Math.round(n/1024)} KB`; }

['dragenter','dragover'].forEach(ev => {
  on($('#dropZone'), ev, e => { e.preventDefault(); e.stopPropagation(); $('#dropZone').classList.add('dragover'); });
});
['dragleave','drop'].forEach(ev => {
  on($('#dropZone'), ev, e => { e.preventDefault(); e.stopPropagation(); $('#dropZone').classList.remove('dragover'); });
});
on($('#dropZone'), 'drop', e => {
  const file = e.dataTransfer?.files?.[0];
  if (file){ selectedFile = file; $('#filePreview').textContent = `Selected: ${file.name} (${humanKB(file.size)})`; }
});
on($('#fileInput'), 'change', e => {
  const file = e.target.files?.[0];
  if (file){ selectedFile = file; $('#filePreview').textContent = `Selected: ${file.name} (${humanKB(file.size)})`; }
});

on($('#uploadBtn'), 'click', async () => {
  if (!selectedFile){ setUploadStatus('Pick a file first.', true); return; }
  setUploadStatus('Uploading…'); setUploadProgress(0);

  // Use XHR to get upload progress
  const fd = new FormData(); fd.append('file', selectedFile);
  await new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/v1/documents/upload');
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) setUploadProgress(Math.round((e.loaded/e.total)*100)); };
    xhr.onreadystatechange = () => {
      if (xhr.readyState === 4) {
        try {
          const j = JSON.parse(xhr.responseText || "{}");
          if (xhr.status >= 200 && xhr.status < 300) {
            setUploadStatus(`Uploaded: ${j.id}`);
            setUploadProgress(100);
            $('#filePreview').textContent = '';
            $('#fileInput').value = '';
            selectedFile = null;
            refreshDocs();
          } else {
            setUploadStatus(j.detail || 'Upload failed', true);
          }
        } catch {
          setUploadStatus('Upload failed', true);
        }
        resolve();
      }
    };
    xhr.onerror = () => { setUploadStatus('Upload failed', true); resolve(); };
    xhr.send(fd);
  });
});

// -------- Documents list --------
async function refreshDocs(){
  $('#docsLoader')?.classList.remove('hidden');
  $('#docsList')?.classList.add('hidden');

  let items = [];
  try { items = await api('/documents'); } catch { /* ignore */ }

  $('#docsLoader')?.classList.add('hidden');

  const ul = $('#docsList'); if (!ul) return;
  ul.innerHTML = '';
  if (!items.length){
    $('#docsEmpty')?.classList.remove('hidden');
    ul.classList.add('hidden');
    return;
  }
  $('#docsEmpty')?.classList.add('hidden');
  ul.classList.remove('hidden');

  items.forEach(doc => {
    const li = document.createElement('li');
    li.onclick = () => openDoc(doc.id, doc.filename);

    const left = document.createElement('div');
    left.innerHTML = `<strong>${doc.filename || '(unnamed)'}</strong>
      <div class="meta">${new Date(doc.created_at || Date.now()).toLocaleString()}</div>`;

    const badges = document.createElement('div'); badges.className = 'badges';
    const type = document.createElement('span');
    type.className = `badge type-${(doc.doc_type || '—').toString().toLowerCase().replace(/\W+/g,'_')}`;
    type.textContent = doc.doc_type || '—';

    const status = document.createElement('span');
    status.className = `badge status-${(doc.status || '').toLowerCase()}`;
    status.textContent = doc.status || 'unknown';

    badges.append(type, status);
    li.append(left, badges);
    ul.appendChild(li);
  });
}
on($('#refreshDocs'), 'click', refreshDocs);

// -------- Document drawer --------
async function openDoc(id, filename){
  const data = await api(`/documents/${id}`);
  $('#docTitle').textContent = filename || data.document?.filename || 'Document';
  $('#docMeta').textContent = `${data.document?.doc_type || '—'} · ${data.document?.status || ''}`;
  $('#docExtraction').textContent = JSON.stringify(data.extraction || {}, null, 2);
  $('#docChunks').textContent = (data.sample_chunks || []).join('\n\n---\n\n');
  $('#docDrawer').classList.remove('hidden');
}
on($('#closeDrawer'), 'click', () => $('#docDrawer').classList.add('hidden'));
on($('#drawerBackdrop'), 'click', () => $('#docDrawer').classList.add('hidden'));

// Tabs
document.querySelectorAll('.tab').forEach(tab => {
  on(tab, 'click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    document.querySelectorAll('.tabpane').forEach(p => p.classList.remove('active'));
    $(`#tab-${tab.dataset.tab}`)?.classList.add('active');
  });
});

// Copy buttons
document.querySelectorAll('[data-copy]').forEach(btn => {
  on(btn, 'click', async () => {
    const target = document.querySelector(btn.getAttribute('data-copy'));
    try {
      await navigator.clipboard.writeText(target?.textContent || '');
      const original = btn.textContent;
      btn.textContent = 'Copied ✓';
      setTimeout(()=> btn.textContent = original, 1200);
    } catch {}
  });
});

// -------- Search --------
function esc(s){ return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
function highlight(text, q){
  if (!q) return text;
  try {
    const rx = new RegExp(`(${esc(q)})`, 'ig');
    return text.replace(rx, '<mark>$1</mark>');
  } catch { return text; }
}

on($('#searchForm'), 'submit', async (e) => {
  e.preventDefault();
  const q = $('#searchQuery').value.trim();
  if (!q) return;
  $('#searchLoader')?.classList.remove('hidden');
  $('#searchResults').innerHTML = '';
  $('#searchEmpty')?.classList.add('hidden');

  let hits = [];
  try { hits = await api(`/search?q=${encodeURIComponent(q)}`); } catch { /* ignore */ }

  $('#searchLoader')?.classList.add('hidden');
  if (!hits.length){ $('#searchEmpty')?.classList.remove('hidden'); return; }

  const ul = $('#searchResults');
  hits.forEach(h => {
    const li = document.createElement('li');
    const snip = (h.snippet || '').slice(0, 180);
    li.innerHTML = `<div>
      <div class="meta">${h.document_id}</div>
      <div>${highlight(snip, q)}</div>
    </div>`;
    ul.appendChild(li);
  });
});

// -------- Ask --------
on($('#askForm'), 'submit', async (e) => {
  e.preventDefault();
  const q = $('#askQuery').value.trim();
  if (!q) return;
  $('#askLoader')?.classList.remove('hidden');
  $('#askAnswer').textContent = '';

  try {
    const res = await fetch('/v1/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ query: q })
    });
    const j = await res.json();
    const src = (j.sources || []).map(s => `[doc:${s.document_id} chunk:${s.chunk_index}]`).join(' ');
    $('#askAnswer').textContent = (j.answer || '') + (src ? `\n\nSources: ${src}` : '');
  } catch {
    $('#askAnswer').textContent = 'Something went wrong.';
  } finally {
    $('#askLoader')?.classList.add('hidden');
  }
});

// -------- init --------
refreshDocs();
