/* 工具详情页：上传 → 参数调节 → 实时预览 → 下载 / 批量处理 */
(function () {
  let TOOL = null;
  let uploads = [];            // 已上传文件对象 {id,name,url,width,height,format,size}
  let controls = [];           // 参数控件 {param, getValue}
  let revision = 0;
  let pendingUploads = 0;
  const slotVersions = [0, 0];
  let previewRunning = false;
  let previewQueued = false;
  let batchResultIds = [];     // 批量处理产生的结果文件 id

  const rootEl = document.querySelector('[data-tool-id]');
  const toolId = rootEl ? rootEl.dataset.toolId : '';

  // ---------- 初始化 ----------
  async function init() {
    let data;
    try { data = await API.getTools(); } catch (e) { showToast('加载失败：' + e.message, 'error'); return; }
    TOOL = data.tools.find((t) => t.id === toolId);
    if (!TOOL) { document.getElementById('tool-title').textContent = '工具不存在'; return; }

    document.title = TOOL.name + ' - Pillow 工具箱';
    renderHeader();
    renderUploadPanel();
    renderParamsPanel();
    renderPreviewPanel();
  }

  function renderHeader() {
    document.getElementById('tool-icon').innerHTML = '<i class="' + TOOL.icon + '"></i>';
    document.getElementById('tool-title').textContent = TOOL.name;
    document.getElementById('tool-desc').textContent = TOOL.description;
  }

  // ---------- 上传 ----------
  function renderUploadPanel() {
    const panel = document.getElementById('upload-panel');
    panel.innerHTML = '';
    const isMulti = !!TOOL.multi_input;

    const title = h('h2', { class: 'mb-3 flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white' },
      h('i', { class: 'fa-solid fa-cloud-arrow-up text-brand-600' }), isMulti ? '上传图片（两张）' : '上传图片');

    if (isMulti) {
      const z1 = createUploadZone('原图（主图）', false, (fs) => setUpload(0, fs[0]));
      const z2 = createUploadZone('素材图（第二张）', false, (fs) => setUpload(1, fs[0]));
      panel.append(title, z1, z2, createThumbList());
    } else {
      const z = createUploadZone('拖拽图片到这里，或点击选择（可多选批量）', true, async (fs) => {
        await addUploads(fs);
      });
      panel.append(title, z, createThumbList());
    }
  }

  async function setUpload(index, file) {
    if (!file) return;
    const token = ++slotVersions[index];
    showToast((index ? '素材图' : '主图') + '上传中…', 'info');
    uploads[index] = null;
    afterUploadChanged();
    try {
      const [obj] = await API.upload([file]);
      if (token !== slotVersions[index]) return;
      uploads[index] = obj;
      afterUploadChanged();
    } catch (e) {
      if (token === slotVersions[index]) showToast((index ? '素材图' : '主图') + '上传失败：' + e.message, 'error');
    }
  }

  async function addUploads(files) {
    if (!files.length) return;
    pendingUploads++;
    invalidate();
    try {
      showToast('上传中…', 'info');
      const objs = await API.upload(files);
      uploads = uploads.concat(objs);
    } catch (e) {
      showToast(e.message, 'error');
    } finally {
      pendingUploads--;
      afterUploadChanged();
    }
  }

  function invalidate() {
    revision++;
    previewQueued = false;
    batchResultIds = [];
    document.getElementById('download-actions').replaceChildren();
    const img = document.getElementById('img-result');
    if (img) {
      img.hidden = false;
      img.src = '/static/img/placeholder.svg';
      document.getElementById('result-meta').textContent = '';
    }
    const info = document.getElementById('info-result');
    if (info) info.textContent = '上传图片后查看结果。';
    setLoading(false);
    updateBatchPanel();
  }

  function afterUploadChanged() {
    invalidate();
    refreshThumbs();
    updateOriginalPreview();
    runProcess();
  }

  function updateOriginalPreview() {
    const img = document.getElementById('img-orig');
    const meta = document.getElementById('orig-meta');
    if (!img || !meta) return;
    const file = uploads[0];
    if (!file) {
      img.src = '/static/img/placeholder.svg';
      meta.textContent = '';
      return;
    }
    img.src = file.url;
    meta.textContent = file.width + '×' + file.height;
  }

  function refreshThumbs() {
    const listEl = document.getElementById('upload-thumbs');
    if (!listEl) return;
    listEl.innerHTML = '';
    for (let i = 0; i < uploads.length; i++) {
      const f = uploads[i];
      if (!f) continue;
      const isMulti = !!TOOL.multi_input;
      const label = isMulti ? (i === 0 ? '主图' : '素材') : ('#' + (i + 1));
      listEl.appendChild(h('div', { class: 'group relative overflow-hidden rounded-lg border border-slate-200 dark:border-slate-700' },
        h('img', { src: f.url, alt: f.name, class: 'h-16 w-16 object-cover' }),
        h('span', { class: 'absolute left-0 top-0 rounded-br bg-slate-900/70 px-1.5 py-0.5 text-[10px] text-white' }, label),
        h('button', {
          class: 'absolute right-0 top-0 flex h-5 w-5 items-center justify-center rounded-bl bg-rose-600 text-white transition',
          title: '移除' + label,
          onclick: () => {
            if (isMulti) {
              slotVersions[i]++;
              uploads[i] = null;
            } else uploads.splice(i, 1);
            afterUploadChanged();
          },
        }, h('i', { class: 'fa-solid fa-xmark text-xs' })),
      ));
    }
  }

  function createThumbList() {
    return h('div', { id: 'upload-thumbs', class: 'mt-3 flex flex-wrap gap-2' });
  }

  function createUploadZone(label, multiple, onFiles) {
    const input = h('input', { type: 'file', accept: 'image/*', class: 'hidden' });
    if (multiple) input.setAttribute('multiple', '');
    input.addEventListener('change', () => {
      const files = Array.from(input.files || []);
      input.value = '';
      onFiles(files);
    });

    const zone = h('div', {
      class: 'flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center transition hover:border-brand-400 hover:bg-brand-50/50 dark:border-slate-700 dark:bg-slate-800/50 dark:hover:border-brand-500',
    },
      h('i', { class: 'fa-solid fa-cloud-arrow-up text-2xl text-brand-500' }),
      h('p', { class: 'text-sm text-slate-500 dark:text-slate-400' }, label),
      h('p', { class: 'text-xs text-slate-400 dark:text-slate-500' }, '支持 JPG / PNG / GIF / WebP / AVIF 等'),
    );

    zone.addEventListener('click', () => input.click());
    zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.classList.add('border-brand-500', 'bg-brand-50'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('border-brand-500', 'bg-brand-50'));
    zone.addEventListener('drop', (e) => {
      e.preventDefault();
      zone.classList.remove('border-brand-500', 'bg-brand-50');
      onFiles(Array.from(e.dataTransfer.files || []).filter((f) => f.type.startsWith('image/')));
    });

    return h('div', { class: 'mb-3' }, zone, input);
  }

  // ---------- 参数 ----------
  function renderParamsPanel() {
    const panel = document.getElementById('params-panel');
    panel.innerHTML = '';
    panel.appendChild(h('h2', { class: 'mb-3 flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white' },
      h('i', { class: 'fa-solid fa-sliders text-brand-600' }), '参数调节'));

    if (!TOOL.params.length) {
      panel.appendChild(h('p', { class: 'text-sm text-slate-500 dark:text-slate-400' }, '此工具无需参数，上传图片后自动处理。'));
      return;
    }

    controls = [];
    const kernelKeys = TOOL.params.filter((p) => /^k\d$/.test(p.key));
    const isKernel = TOOL.id === 'kernel';

    const wrap = h('div', { class: 'space-y-4' });
    if (isKernel) {
      const grid = h('div', { class: 'grid grid-cols-3 gap-2' });
      for (const p of kernelKeys) {
        const c = createParamControl(p, onParamChange);
        controls.push(c);
        grid.appendChild(c.el);
      }
      wrap.appendChild(h('div', {},
        h('p', { class: 'label' }, '3×3 卷积核'),
        grid,
      ));
      for (const p of TOOL.params.filter((x) => !kernelKeys.includes(x))) {
        const c = createParamControl(p, onParamChange);
        controls.push(c);
        wrap.appendChild(c.el);
      }
    } else {
      for (const p of TOOL.params) {
        const c = createParamControl(p, onParamChange);
        controls.push(c);
        wrap.appendChild(c.el);
      }
    }
    panel.appendChild(wrap);
  }

  function onParamChange() {
    invalidate();
    runProcessDebounced(revision);
  }

  function collectParams() {
    const out = {};
    for (const c of controls) out[c.param.key] = c.getValue();
    return out;
  }

  // ---------- 参数控件 ----------
  function createParamControl(param, onChange) {
    const el = h('div', { class: 'space-y-1.5' });
    let value = param.default;

    const setLabel = (extra) => {
      const unit = extra != null ? param.unit || '' : '';
      return param.label + (extra != null ? '：' + extra + unit : '');
    };

    if (param.type === 'slider') {
      const valText = h('span', { class: 'text-sm font-medium text-brand-600' });
      const input = h('input', {
        type: 'range', min: param.min ?? 0, max: param.max ?? 100, step: param.step ?? 1, value: value,
        class: 'w-full accent-brand-600',
      });
      const update = () => { value = parseFloat(input.value); valText.textContent = value + (param.unit || ''); };
      input.addEventListener('input', () => { update(); onChange(); });
      update();
      el.append(h('label', { class: 'label flex items-center justify-between' }, h('span', {}, param.label), valText), input);
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'number') {
      const input = h('input', {
        type: 'number', value: value, min: param.min ?? 0, max: param.max, step: param.step ?? 1,
        class: 'input-base',
      });
      input.addEventListener('input', () => { value = parseFloat(input.value || 0); onChange(); });
      el.append(h('label', { class: 'label' }, setLabel()), input);
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'select') {
      const items = param.options.map((o) => typeof o === 'object' ? o : { value: o, label: o });
      const sel = h('select', { class: 'input-base' }, ...items.map((o) => h('option', { value: o.value }, o.label)));
      sel.value = String(param.default);
      sel.addEventListener('change', () => { value = sel.value; onChange(); });
      value = String(param.default);
      el.append(h('label', { class: 'label' }, param.label), sel);
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'color') {
      const input = h('input', { type: 'color', value: param.default || '#ffffff', class: 'h-9 w-full cursor-pointer rounded-lg border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800' });
      const hex = h('span', { class: 'text-xs font-mono text-slate-500' }, param.default);
      input.addEventListener('input', () => { value = input.value; hex.textContent = value; onChange(); });
      el.append(h('label', { class: 'label' }, param.label), h('div', { class: 'flex items-center gap-2' }, input, hex));
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'text') {
      const input = h('input', { type: 'text', value: param.default || '', class: 'input-base' });
      input.addEventListener('input', () => { value = input.value; onChange(); });
      el.append(h('label', { class: 'label' }, param.label), input);
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'bool') {
      const input = h('input', { type: 'checkbox', class: 'peer sr-only' });
      input.checked = !!param.default;
      const track = h('span', { class: 'relative inline-flex h-6 w-11 items-center rounded-full bg-slate-300 transition peer-checked:bg-brand-600 dark:bg-slate-600' },
        h('span', { class: 'inline-block h-4 w-4 rounded-full bg-white transition' }));
      const syncSwitch = () => {
        value = input.checked;
        track.firstElementChild.style.transform = value ? 'translateX(1.5rem)' : 'translateX(.25rem)';
      };
      input.addEventListener('change', () => { syncSwitch(); onChange(); });
      syncSwitch();
      el.append(h('label', { class: 'flex cursor-pointer items-center justify-between' },
        h('span', { class: 'text-sm font-medium text-slate-700 dark:text-slate-300' }, param.label),
        h('span', { class: 'relative inline-block' }, input, track)));
      if (param.help) el.append(h('p', { class: 'text-xs text-slate-400' }, param.help));
    } else if (param.type === 'position') {
      const keys = [['tl', 'tc', 'tr'], ['cl', 'cc', 'cr'], ['bl', 'bc', 'br']];
      const grid = h('div', { class: 'inline-grid grid-cols-3 gap-1' });
      const btns = [];
      value = param.default || 'cc';
      for (const row of keys) {
        for (const k of row) {
          const b = h('button', { type: 'button', class: 'flex h-8 w-8 items-center justify-center rounded-md border border-slate-200 text-slate-400 transition hover:border-brand-400 dark:border-slate-700' },
            h('i', { class: 'fa-solid fa-circle text-[6px]' }));
          b.addEventListener('click', () => { value = k; syncPos(btns, k); onChange(); });
          btns.push({ k, b });
          grid.appendChild(b);
        }
      }
      syncPos(btns, value);
      el.append(h('label', { class: 'label' }, param.label), grid);
    }

    return { el, param, getValue: () => value, setValue: (v) => { value = v; } };
  }

  function syncPos(btns, active) {
    for (const { k, b } of btns) {
      b.className = 'flex h-8 w-8 items-center justify-center rounded-md border transition ' +
        (k === active
          ? 'border-brand-600 bg-brand-600 text-white'
          : 'border-slate-200 text-slate-400 hover:border-brand-400 dark:border-slate-700');
    }
  }

  // ---------- 预览 ----------
  function renderPreviewPanel() {
    const panel = document.getElementById('preview-panel');
    panel.innerHTML = '';

    const header = h('div', { class: 'mb-4 flex items-center justify-between' },
      h('h2', { class: 'flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white' },
        h('i', { class: 'fa-solid fa-eye text-brand-600' }), '预览对比'),
      h('div', { id: 'download-actions', class: 'flex items-center gap-2' }),
    );

    if (TOOL.output_type === 'info') {
      panel.append(header, h('div', { id: 'info-result', class: 'text-sm text-slate-500 dark:text-slate-400' },
        h('p', {}, '上传图片后查看结果。')));
      return;
    }

    const grid = h('div', { class: 'grid grid-cols-1 gap-4 sm:grid-cols-2' },
      h('div', { class: 'overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800' },
        h('div', { class: 'flex items-center justify-between border-b border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-800' },
          h('span', { class: 'text-xs font-semibold text-slate-600 dark:text-slate-300' }, '原图'),
          h('span', { id: 'orig-meta', class: 'text-xs text-slate-400' }, '')),
        h('div', { class: 'flex min-h-[200px] items-center justify-center bg-slate-100/50 p-3 dark:bg-slate-900/50' },
          h('img', { id: 'img-orig', class: 'max-h-[420px] max-w-full object-contain', alt: '原图' }))),
      h('div', { class: 'overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800' },
        h('div', { class: 'flex items-center justify-between border-b border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-800' },
          h('span', { class: 'text-xs font-semibold text-brand-600' }, '处理后'),
          h('span', { id: 'result-meta', class: 'text-xs text-slate-400' }, '')),
        h('div', { class: 'relative flex min-h-[200px] items-center justify-center bg-slate-100/50 p-3 dark:bg-slate-900/50' },
          h('img', { id: 'img-result', class: 'max-h-[420px] max-w-full object-contain', alt: '处理后' }),
          h('div', { id: 'loading-mask', class: 'absolute inset-0 hidden items-center justify-center bg-white/60 dark:bg-slate-900/60' },
            h('i', { class: 'fa-solid fa-circle-notch fa-spin text-2xl text-brand-600' })))),
    );

    panel.append(header, grid);
    document.getElementById('img-orig').src = '/static/img/placeholder.svg';
    document.getElementById('img-result').src = '/static/img/placeholder.svg';
  }

  function setLoading(on) {
    const mask = document.getElementById('loading-mask');
    if (mask) mask.classList.toggle('hidden', !on);
    if (mask) mask.classList.toggle('flex', on);
  }

  function renderInfoResult(data, label = '') {
    const box = document.getElementById('info-result');
    if (!box) return;
    box.innerHTML = '';

    const content = renderInfoContent(data);
    if (label) content.prepend(h('h3', { class: 'mb-3 text-sm font-semibold text-slate-700 dark:text-slate-200' }, label));
    box.appendChild(content);
  }

  function renderInfoResults(results) {
    const box = document.getElementById('info-result');
    if (!box) return;
    box.innerHTML = '';
    results.forEach(({ file, data }) => {
      const content = renderInfoContent(data);
      content.prepend(h('h3', { class: 'mb-3 text-sm font-semibold text-slate-700 dark:text-slate-200' }, file.name));
      box.appendChild(h('div', { class: 'mb-4 last:mb-0' }, content));
    });
  }

  function renderInfoContent(data) {
    const content = h('div', { class: 'overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800' });

    if (data && data.直方图 && data.通道) {
      // 直方图条形图
      const colors = { R: '#ef4444', G: '#22c55e', B: '#3b82f6', A: '#94a3b8', L: '#64748b' };
      const max = Math.max(...data.直方图.flat());
      const wrap = h('div', { class: 'space-y-4' });
      data.通道.forEach((band, idx) => {
        const hist = data.直方图[idx] || [];
        const bars = h('div', { class: 'flex h-32 items-end gap-px' },
          ...hist.map((v) => h('div', {
            class: 'w-full rounded-t-sm', style: `height:${(v / max) * 100}%;background:${colors[band] || '#64748b'}`,
          })));
        wrap.appendChild(h('div', {},
          h('p', { class: 'mb-1 text-xs font-semibold text-slate-600 dark:text-slate-300' }, band + ' 通道直方图'),
          bars));
      });
      content.className = 'space-y-4';
      content.appendChild(wrap);
    } else if (data) {
      content.append(...Object.entries(data).map(([k, v]) => {
          let val = v;
          if (Array.isArray(v)) val = v.map((x) => Array.isArray(x) ? '[' + x.join(', ') + ']' : x).join(', ');
          else if (typeof v === 'object' && v !== null) val = Object.entries(v).map(([a, b]) => a + '=' + b).join('；');
          return h('div', { class: 'flex border-b border-slate-100 last:border-0 dark:border-slate-800' },
            h('div', { class: 'w-1/3 shrink-0 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300' }, k),
            h('div', { class: 'flex-1 px-3 py-2 text-sm text-slate-700 dark:text-slate-200' }, String(val)));
        }));
    }
    return content;
  }

  function renderImageResult(res) {
    const img = document.getElementById('img-result');
    if (img) {
      img.hidden = !res.preview_url;
      if (res.preview_url) img.src = res.preview_url;
      document.getElementById('result-meta').textContent = res.width + '×' + res.height +
        (res.preview_url ? '' : ' · PDF 请下载查看');
    }
    // 下载按钮
    const actions = document.getElementById('download-actions');
    if (actions) {
      actions.innerHTML = '';
      const ext = res.ext || 'png';
      const name = (uploads[0] ? uploads[0].name.replace(/\.[^.]+$/, '') : 'result') + '-' + TOOL.id + '.' + ext;
      actions.appendChild(h('a', { href: res.download_url + '&name=' + encodeURIComponent(name), class: 'btn-primary px-4 py-2 text-sm' },
        h('i', { class: 'fa-solid fa-download' }), '下载结果'));
    }
  }

  // ---------- 处理 ----------
  async function runProcess() {
    if (!TOOL || pendingUploads || !uploads[0] || (TOOL.multi_input && !uploads[1])) return;
    if (previewRunning) {
      previewQueued = true;
      return;
    }
    const version = revision;
    const files = uploads.slice();
    const params = collectParams();
    previewRunning = true;
    setLoading(true);
    try {
      if (TOOL.output_type === 'info') {
        const results = [];
        for (const file of files) {
          const res = await API.process(TOOL.id, [file.id], params);
          if (version !== revision) return;
          results.push({ file, data: res.data });
        }
        renderInfoResults(results);
      } else {
        const ids = files.slice(0, TOOL.multi_input ? 2 : 1).map(f => f.id);
        const res = await API.process(TOOL.id, ids, params);
        if (version === revision) renderImageResult(res);
      }
    } catch (e) {
      if (version === revision) showToast(e.message, 'error');
    } finally {
      previewRunning = false;
      setLoading(false);
      if (previewQueued) {
        previewQueued = false;
        runProcess();
      }
    }
  }
  const runProcessDebounced = debounce(version => {
    if (version === revision) runProcess();
  }, 350);

  // ---------- 批量处理 ----------
  function updateBatchPanel() {
    const panel = document.getElementById('batch-panel');
    if (!panel) return;
    const isMulti = !!TOOL.multi_input;
    if (pendingUploads || TOOL.output_type === 'info' || isMulti || uploads.length < 2) { panel.classList.add('hidden'); panel.innerHTML = ''; return; }
    panel.classList.remove('hidden');
    panel.innerHTML = '';
    panel.appendChild(h('h2', { class: 'mb-3 flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white' },
      h('i', { class: 'fa-solid fa-layer-group text-brand-600' }), '批量处理（' + uploads.length + ' 张）'));

    const btns = h('div', { class: 'mb-4 flex flex-wrap gap-2' },
      h('button', { class: 'btn-primary', onclick: runBatch }, h('i', { class: 'fa-solid fa-play' }), '批量处理当前参数'),
      h('button', { id: 'zip-button', class: 'btn-ghost disabled:opacity-50', disabled: '', onclick: downloadZip }, h('i', { class: 'fa-solid fa-file-zipper' }), '打包下载 ZIP'),
    );
    panel.append(btns, h('div', { id: 'batch-results', class: 'grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4' }));
  }

  async function runBatch(event) {
    if (!TOOL || pendingUploads || uploads.length < 2) return;
    const button = event.currentTarget;
    const zip = document.getElementById('zip-button');
    const version = revision;
    const files = uploads.slice();
    const params = collectParams();
    const grid = document.getElementById('batch-results');
    button.disabled = zip.disabled = true;
    batchResultIds = [];
    grid.replaceChildren(h('p', { class: 'col-span-full py-6 text-center text-sm text-slate-500' },
      h('i', { class: 'fa-solid fa-circle-notch fa-spin mr-2' }), '处理中…'));
    const results = [];
    try {
      for (const f of files) {
        const res = await API.process(TOOL.id, [f.id], params);
        if (version !== revision) return;
        if (!res.id) throw new Error('未生成有效的处理结果');
        results.push(res);
      }
    } catch (e) {
      if (version === revision) {
        grid.textContent = '批量处理失败：' + e.message;
        showToast(e.message, 'error');
      }
      return;
    } finally {
      button.disabled = false;
    }
    batchResultIds = results.map(r => r.id);
    zip.disabled = false;
    renderImageResult(results[0]);
    grid.replaceChildren();
    files.forEach((f, i) => {
      const res = results[i];
      if (!res || res.output_type !== 'image') return;
      const ext = res.ext || 'png';
      const name = f.name.replace(/\.[^.]+$/, '') + '-' + TOOL.id + '.' + ext;
      grid.appendChild(h('div', { class: 'overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800' },
        res.preview_url
          ? h('img', { src: res.preview_url, class: 'aspect-square w-full object-cover', alt: f.name })
          : h('p', { class: 'p-2 text-sm' }, name + ' · 请下载查看'),
        h('div', { class: 'flex items-center justify-between gap-2 p-2' },
          h('a', { href: res.download_url + '&name=' + encodeURIComponent(name), class: 'btn-ghost flex-1 px-2 py-1 text-xs' },
            h('i', { class: 'fa-solid fa-download' }), '下载'),
        )));
    });
    showToast('批量处理完成', 'success');
  }

  async function downloadZip() {
    if (!batchResultIds.length) { showToast('请先点击「批量处理当前参数」', 'info'); return; }
    const ids = batchResultIds;
    try {
      const res = await API.zip(ids);
      if (ids === batchResultIds) window.location.href = res.download_url;
    } catch (e) {
      if (ids === batchResultIds) showToast(e.message, 'error');
    }
  }

  init();
})();
