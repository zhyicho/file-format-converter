// 文件格式转换工具 —— 前端交互
// 所有文件名/后端返回文本一律通过 textContent 写入，避免文件名注入执行脚本。

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const fileListEl = document.getElementById('fileList');
const queueHead = document.getElementById('queueHead');
const queueSummary = document.getElementById('queueSummary');
const clearAllBtn = document.getElementById('clearAll');
const convertBtn = document.getElementById('convertBtn');
const statusText = document.getElementById('statusText');
const resultCard = document.getElementById('resultCard');
const resultListEl = document.getElementById('resultList');
const resultSummary = document.getElementById('resultSummary');
const batchDownloadBtn = document.getElementById('batchDownloadBtn');
const againBtn = document.getElementById('againBtn');

const FORMATS = {
  md:     { label: 'Markdown', ext: '.md' },
  docx:   { label: 'Word',     ext: '.docx' },
  xlsx:   { label: 'Excel',    ext: '.xlsx' },
  pptx:   { label: 'PPT',      ext: '.pptx' },
  pdf:    { label: 'PDF',      ext: '.pdf' },
};

const TARGET_BADGE = { md: 'MD', docx: 'W', xlsx: 'X', pptx: 'P', pdf: 'PDF' };

const SUPPORTED = {
  pdf: { label: 'PDF',   badge: 'PDF' },
  docx: { label: 'Word', badge: 'W' },
  xlsx: { label: 'Excel', badge: 'X' },
  pptx: { label: 'PPT',  badge: 'P' },
  md: { label: 'MD', badge: 'MD' },
  markdown: { label: 'MD', badge: 'MD' },
};

let entries = [];      // { file, ext, supported, reason }
let outFormat = 'md';
let converting = false;

// ---------- 小工具 ----------
function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

function extOf(name) {
  const m = String(name).toLowerCase().match(/\.([a-z0-9]+)$/);
  return m ? m[1] : '';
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

function validEntries() {
  return entries.filter((e) => e.supported);
}

// ---------- 选择文件 ----------
dropZone.addEventListener('click', () => {
  if (!converting) fileInput.click();
});
dropZone.addEventListener('keydown', (ev) => {
  if (ev.key === 'Enter' || ev.key === ' ' || ev.key === 'Spacebar') {
    ev.preventDefault();
    if (!converting) fileInput.click();
  }
});
fileInput.addEventListener('change', () => {
  addFiles(fileInput.files);
  fileInput.value = '';
});

['dragenter', 'dragover'].forEach((type) => {
  dropZone.addEventListener(type, (ev) => {
    ev.preventDefault();
    if (!converting) dropZone.classList.add('dragover');
  });
});
['dragleave', 'drop'].forEach((type) => {
  dropZone.addEventListener(type, (ev) => {
    ev.preventDefault();
    dropZone.classList.remove('dragover');
  });
});
dropZone.addEventListener('drop', (ev) => {
  if (converting) return;
  addFiles(ev.dataTransfer.files);
});

function addFiles(fileList) {
  if (converting) return;
  let added = 0;
  for (const file of fileList) {
    const ext = extOf(file.name);
    // 同名同大小视为重复，避免拖两次出现两条
    const dup = entries.some((e) => e.file.name === file.name && e.file.size === file.size);
    if (dup) continue;
    entries.push({
      file,
      ext,
      supported: !!SUPPORTED[ext],
      reason: SUPPORTED[ext] ? '' : `不支持 .${ext || '未知'} 格式`,
    });
    added++;
  }
  if (added === 0 && fileList.length) setStatus('文件已存在或不受支持', true);
  else setStatus('');
  renderQueue();
}

// ---------- 渲染队列 ----------
function renderQueue() {
  fileListEl.textContent = '';
  const total = entries.length;
  const usable = validEntries().length;
  const invalid = total - usable;

  entries.forEach((entry, index) => {
    const li = el('li', 'file-item' + (entry.supported ? '' : ' invalid'));

    const meta = SUPPORTED[entry.ext];
    const badge = el('span', 'type-badge ' + (entry.supported ? entry.ext : 'unsupported'),
      entry.supported ? meta.badge : '!');
    li.appendChild(badge);

    const body = el('div', 'file-meta');
    body.appendChild(el('span', 'file-name', entry.file.name));
    if (entry.supported) {
      body.appendChild(el('span', 'file-sub', fmtSize(entry.file.size)));
    } else {
      body.appendChild(el('span', 'file-sub err', entry.reason));
    }
    li.appendChild(body);

    const removeBtn = el('button', 'remove-btn', '×');
    removeBtn.type = 'button';
    removeBtn.title = '移除';
    removeBtn.setAttribute('aria-label', '移除 ' + entry.file.name);
    removeBtn.disabled = converting;
    removeBtn.addEventListener('click', () => {
      if (converting) return;
      entries.splice(index, 1);
      renderQueue();
    });
    li.appendChild(removeBtn);

    fileListEl.appendChild(li);
  });

  // 上传区压缩态
  dropZone.classList.toggle('compact', total > 0);
  dropZone.classList.toggle('locked', converting);
  dropZone.setAttribute('aria-disabled', converting ? 'true' : 'false');

  // 队列头
  queueHead.classList.toggle('hidden', total === 0);
  if (total > 0) {
    let text = `共 ${total} 个文件`;
    if (invalid > 0) text += ` · ${invalid} 个不支持`;
    queueSummary.textContent = text;
  }
  clearAllBtn.disabled = converting;

  updateConvertBtn();
}

// ---------- 转换按钮状态 ----------
function updateConvertBtn() {
  if (converting) return;
  const usable = validEntries().length;
  convertBtn.disabled = usable === 0;
  const target = FORMATS[outFormat];
  convertBtn.textContent = usable === 0
    ? '开始转换'
    : `转换 ${usable} 个文件为 ${target.label}`;
}

function setConverting(on) {
  converting = on;
  if (on) {
    convertBtn.disabled = true;
    convertBtn.textContent = '';
    convertBtn.appendChild(el('span', 'spinner'));
    convertBtn.appendChild(document.createTextNode(' 转换中…'));
  } else {
    updateConvertBtn();
  }
  renderQueue();   // 同步锁定上传区与删除按钮
}

// ---------- 目标格式 ----------
document.querySelectorAll('.fmt-card').forEach((card) => {
  card.addEventListener('click', () => {
    if (converting) return;
    document.querySelectorAll('.fmt-card').forEach((c) => {
      c.classList.remove('active');
      c.setAttribute('aria-checked', 'false');
    });
    card.classList.add('active');
    card.setAttribute('aria-checked', 'true');
    outFormat = card.dataset.fmt;
    updateConvertBtn();
  });
});

// ---------- 清空队列 ----------
clearAllBtn.addEventListener('click', () => {
  if (converting) return;
  entries = [];
  renderQueue();
  setStatus('');
});

// ---------- 执行转换 ----------
convertBtn.addEventListener('click', async () => {
  const usable = validEntries();
  if (!usable.length || converting) return;

  setConverting(true);
  resultCard.classList.add('hidden');
  setStatus('正在转换，请稍候…');

  const form = new FormData();
  usable.forEach((entry) => form.append('files', entry.file));
  form.append('out_format', outFormat);

  try {
    const resp = await fetch('/api/convert', { method: 'POST', body: form });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || '转换失败');
    renderResults(data);
    setStatus('');
  } catch (err) {
    setStatus('转换失败：' + err.message, true);
  } finally {
    setConverting(false);
  }
});

// ---------- 渲染结果 ----------
function renderResults(data) {
  const target = FORMATS[data.out_format] || { label: data.out_format, ext: '' };
  const results = data.results || [];
  const okCount = results.filter((r) => r.ok).length;
  const errCount = results.length - okCount;

  resultCard.classList.remove('hidden');
  resultListEl.textContent = '';

  // 汇总
  resultSummary.textContent = '';
  if (okCount) {
    resultSummary.appendChild(el('span', 'n-ok', `${okCount} 个成功`));
  }
  if (errCount) {
    if (okCount) resultSummary.appendChild(document.createTextNode(' · '));
    resultSummary.appendChild(el('span', 'n-err', `${errCount} 个失败`));
  }
  resultSummary.appendChild(document.createTextNode(` · 目标格式 ${target.label}`));

  results.forEach((r) => {
    const li = el('li', 'result-item ' + (r.ok ? 'ok' : 'err'));

    const badgeText = TARGET_BADGE[data.out_format] || '?';
    li.appendChild(el('span', 'type-badge ' + (r.ok ? data.out_format : 'unsupported'),
      r.ok ? badgeText : '!'));

    const main = el('div', 'result-main');
    if (r.ok) {
      main.appendChild(el('div', 'result-name', r.out_name || r.input_name));
      const sub = `来自 ${r.input_name}` + (r.has_assets ? ' · 含图片，将打包下载' : '');
      main.appendChild(el('div', 'result-sub', sub));
    } else {
      main.appendChild(el('div', 'result-name', r.input_name));
      main.appendChild(el('div', 'result-sub err', r.error || '转换失败'));
    }
    li.appendChild(main);

    if (r.ok && r.download_url) {
      const link = el('a', 'btn ghost small', '下载');
      link.href = r.download_url;
      link.setAttribute('download', '');
      li.appendChild(link);
    }

    resultListEl.appendChild(li);
  });

  // 打包下载
  if (okCount > 1 && data.batch_download_url) {
    batchDownloadBtn.classList.remove('hidden');
    batchDownloadBtn.href = data.batch_download_url;
    batchDownloadBtn.textContent = `打包下载（${okCount} 个文件）`;
  } else {
    batchDownloadBtn.classList.add('hidden');
  }

  resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ---------- 继续下一批 ----------
againBtn.addEventListener('click', () => {
  if (converting) return;
  entries = [];
  resultCard.classList.add('hidden');
  renderQueue();
  setStatus('');
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

// ---------- 初始化 ----------
updateConvertBtn();
