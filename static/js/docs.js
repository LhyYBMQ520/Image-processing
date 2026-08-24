/* 文档页：每个工具的源码示例与参数解释 */
(async function () {
  const toc = document.getElementById('docs-toc');
  const content = document.getElementById('docs-content');
  try {
    const data = await API.getTools();
    const cats = data.categories;

    // 目录（按分类锚点）
    const tocChips = [];
    for (const cat of cats) {
      tocChips.push(h('a', { href: '#doc-' + cat.id, class: 'chip border border-slate-200 text-slate-600 hover:border-brand-400 dark:border-slate-700 dark:text-slate-300' },
        h('i', { class: cat.icon }), cat.name));
    }
    toc.append(...tocChips);

    for (const cat of cats) {
      const section = h('section', { id: 'doc-' + cat.id, class: 'scroll-mt-20' },
        h('div', { class: 'mb-5 flex items-center gap-3' },
          h('span', { class: 'flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white' }, h('i', { class: cat.icon })),
          h('h2', { class: 'text-xl font-bold text-slate-900 dark:text-white' }, cat.name),
        ),
      );
      for (const tool of cat.tools) {
        section.appendChild(renderToolDoc(tool));
      }
      content.appendChild(section);
    }
  } catch (e) {
    content.appendChild(h('p', { class: 'text-slate-500' }, '加载失败：' + e.message));
  }
})();

function renderToolDoc(tool) {
  const paramRows = tool.params.map((p) => {
    const typeLabel = { slider: '滑块', number: '数字', select: '下拉', color: '颜色', text: '文本', bool: '开关', position: '位置' }[p.type] || p.type;
    let range = '';
    if (p.type === 'slider') range = `${p.min} ~ ${p.max}`;
    if (p.type === 'number' && p.min != null) range = `min ${p.min}`;
    return h('tr', { class: 'border-b border-slate-100 last:border-0 dark:border-slate-800' },
      h('td', { class: 'px-3 py-2 font-mono text-sm text-brand-600' }, p.key),
      h('td', { class: 'px-3 py-2 text-sm text-slate-700 dark:text-slate-300' }, p.label),
      h('td', { class: 'px-3 py-2 text-xs text-slate-500 dark:text-slate-400' }, typeLabel),
      h('td', { class: 'px-3 py-2 text-sm text-slate-500 dark:text-slate-400' }, p.default != null && p.default !== '' ? String(p.default) : '—'),
      h('td', { class: 'px-3 py-2 text-sm text-slate-500 dark:text-slate-400' }, range),
    );
  });

  const paramTable = tool.params.length
    ? h('div', { class: 'overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800' },
        h('table', { class: 'w-full min-w-[480px] border-collapse text-left' },
          h('thead', {},
            h('tr', { class: 'bg-slate-50 dark:bg-slate-800' },
              h('th', { class: 'px-3 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, '参数'),
              h('th', { class: 'px-3 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, '名称'),
              h('th', { class: 'px-3 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, '类型'),
              h('th', { class: 'px-3 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, '默认值'),
              h('th', { class: 'px-3 py-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, '范围'),
            )),
          h('tbody', {}, ...paramRows),
        ))
    : h('p', { class: 'text-sm text-slate-500 dark:text-slate-400' }, '此工具无需参数。');

  return h('article', { class: 'card mb-6 overflow-hidden' },
    h('div', { class: 'flex items-center justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-800' },
      h('div', { class: 'flex items-center gap-3' },
        h('i', { class: tool.icon + ' text-brand-600' }),
        h('div', {},
          h('h3', { class: 'font-semibold text-slate-900 dark:text-white' }, tool.name),
          h('p', { class: 'text-xs text-slate-500 dark:text-slate-400' }, '/' + tool.id),
        )),
      h('a', { href: '/tool/' + tool.id, class: 'btn-ghost px-3 py-1.5 text-xs' }, h('i', { class: 'fa-solid fa-arrow-right' }), ' 使用'),
    ),
    h('div', { class: 'px-5 py-4' },
      h('p', { class: 'text-sm text-slate-600 dark:text-slate-300' }, tool.description),
      h('div', { class: 'mt-4' }, paramTable),
      h('div', { class: 'mt-4' },
        h('p', { class: 'mb-2 text-xs font-semibold text-slate-500 dark:text-slate-400' }, 'Pillow 源码示例'),
        h('pre', { class: 'overflow-x-auto rounded-xl bg-slate-900 p-4 text-sm leading-relaxed text-slate-100' },
          h('code', {}, tool.code || '# 无示例')),
      ),
    ),
  );
}
