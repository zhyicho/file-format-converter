// 文件格式转换工具 —— 前端交互
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const fileListEl = document.getElementById('fileList');
const convertBtn = document.getElementById('convertBtn');
const statusText = document.getElementById('statusText');
const resultCard = document.getElementById('resultCard');
const resultListEl = document.getElementById('resultList');
const batchDownloadBtn = document.getElementById('batchDownloadBtn');

const SUPPORTED = {
  pdf: 'PDF', docx: 'Word', xlsx: 'Excel', pptx: 'PPT', md: 'MD', markdown: 'MD',
};

let selectedFiles = [];     // File[]
let outFormat = 'md';       // 目标格式

// —— 选择文件 ——
dropZone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => {
  addFiles(fileInput.files);
  fileInput.value = '';
});
['dragenter', 'dragover'].forEach((e) =>
  dropZone.addEventListener(e, (ev) => { ev.preventDefault(); dropZone.classList.add('dragover'); })
);
['dragleave', 'drop'].forEach((e) =>
  dropZone.addEventListener(e, (ev) => { ev.preventDefault(); dropZone.classList.remove('dragover'); })
);
dropZone.addEventListener('drop', (ev) => addFiles(ev.dataTransfer.files));

function extOf(name) {
  const m = name.toLowerCase().match(/\.([a-z0-9]+)$/);
  return m ? m[1] : '';
}

function addFiles(fileList) {
  const skipped = [];
  for (const f of fileList) {
    if (SUPPORTED[extOf(f.name)]) {
      selectedFiles.push(f);
    } else {
      skipped.push(f.name);
    }
  }
  if (skipped.length) setStatus('已忽略不支持的文件：' + skipped.join('、'), true);
  else setStatus('');
  renderFiles();
}

function renderFiles() {
  fileListEl.innerHTML = '';
  selectedFiles.forEach((f, i) => {
    const li = document.createElement('li');
    li.className = 'file-item';
    const ext = extOf(f.name);
    li.innerHTML = `
      <span class="type-badge">${SUPPORTED[ext] || '?'}</span>
      <span class="file-name" title="${f.name}">${f.name}</span>
      <span class="file-size">${fmtSize(f.size)}</span>
      <button class="remove-btn" title="移除" data-i="${i}">×</button>`;
    fileListEl.appendChild(li);
  });
  fileListEl.querySelectorAll('.remove-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      selectedFiles.splice(Number(btn.dataset.i), 1);
      renderFiles();
    });
  });
  convertBtn.disabled = selectedFiles.length === 0;
}

function fmtSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

function setStatus(text, isError) {
  statusText.textContent = text || '';
  statusText.classList.toggle('error', !!isError);
}

// —— 目标格式选择 ——
document.querySelectorAll('.fmt-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.fmt-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    outFormat = btn.dataset.fmt;
  });
});

// —— 转换 ——
convertBtn.addEventListener('click', async () => {
  if (!selectedFiles.length) return;
  convertBtn.disabled = true;
  resultCard.classList.add('hidden');
  setStatus('正在转换，请稍候…');

  const form = new FormData();
  selectedFiles.forEach((f) => form.append('files', f));
  form.append('out_format', outFormat);

  try {
    const resp = await fetch('/api/convert', { method: 'POST', body: form });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || '转换失败');
    renderResults(data);
    setStatus('');
  } catch (err) {
    setStatus('❌ ' + err.message, true);
  } finally {
    convertBtn.disabled = selectedFiles.length === 0;
  }
});

const FMT_LABEL = { md: 'Markdown', docx: 'Word', xlsx: 'Excel', pptx: 'PPT', pdf: 'PDF' };

function renderResults(data) {
  resultCard.classList.remove('hidden');
  resultListEl.innerHTML = '';
  let okCount = 0;

  data.results.forEach((r) => {
    const li = document.createElement('li');
    li.className = 'result-item';
    const inType = SUPPORTED[(r.input_ext || '').replace('.', '')] || '?';
    if (r.ok) {
      okCount++;
      li.innerHTML = `
        <div class="result-main">
          <div class="result-name" title="${r.input_name}">${inType} · ${r.input_name}</div>
          <div class="result-sub ok">✓ 已转换为 ${FMT_LABEL[data.out_format]}：${r.out_name}${r.has_assets ? '（含图片，将打包下载）' : ''}</div>
        </div>
        <a class="download-link" href="${r.download_url}" download>下载</a>`;
    } else {
      li.innerHTML = `
        <div class="result-main">
          <div class="result-name" title="${r.input_name}">${inType} · ${r.input_name}</div>
          <div class="result-sub err">✗ ${r.error || '转换失败'}</div>
        </div>`;
    }
    resultListEl.appendChild(li);
  });

  if (okCount > 1) {
    batchDownloadBtn.classList.remove('hidden');
    batchDownloadBtn.href = data.batch_download_url;
  } else {
    batchDownloadBtn.classList.add('hidden');
  }
  resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
