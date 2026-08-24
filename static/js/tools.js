/* 首页 + 工具箱页渲染 */
const ToolsPage = {
  async _load() {
    return (await API.getTools()).categories;
  },

  _toolCard(tool) {
    return h('a', { href: '/tool/' + tool.id, class: 'card group flex items-start gap-4 p-5 transition hover:border-brand-300 hover:shadow-md' },
      h('span', { class: 'flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-lg text-brand-600 dark:bg-brand-950 dark:text-brand-400' },
        h('i', { class: tool.icon })),
      h('div', { class: 'min-w-0' },
        h('p', { class: 'font-semibold text-slate-900 group-hover:text-brand-600 dark:text-white' }, tool.name),
        h('p', { class: 'mt-1 text-sm leading-snug text-slate-500 line-clamp-2 dark:text-slate-400' }, tool.description),
      ),
    );
  },

  _categoryCard(cat) {
    return h('a', { href: '/tools#' + cat.id, class: 'card group flex flex-col items-center gap-3 p-6 text-center transition hover:border-brand-300 hover:shadow-md' },
      h('span', { class: 'flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-600 text-2xl text-white' }, h('i', { class: cat.icon })),
      h('div', {},
        h('p', { class: 'font-semibold text-slate-900 dark:text-white' }, cat.name),
        h('p', { class: 'mt-0.5 text-xs text-slate-500 dark:text-slate-400' }, cat.tools.length + ' 个工具'),
      ),
    );
  },

  async renderHome() {
    try {
      const cats = await this._load();
      const cEl = document.getElementById('home-categories');
      if (cEl) cEl.append(...cats.map((c) => this._categoryCard(c)));

      const featuredIds = ['convert', 'resize', 'filter_basic', 'enhance', 'text_watermark', 'blend'];
      const all = cats.flatMap((c) => c.tools);
      const featured = featuredIds.map((id) => all.find((t) => t.id === id)).filter(Boolean);
      const fEl = document.getElementById('home-featured');
      if (fEl) fEl.append(...featured.map((t) => this._toolCard(t)));
    } catch (e) {
      showToast('加载工具列表失败：' + e.message, 'error');
    }
  },

  async renderAll() {
    try {
      const cats = await this._load();
      const list = document.getElementById('tools-list');
      for (const cat of cats) {
        const section = h('section', { id: cat.id, class: 'mb-10 scroll-mt-20' },
          h('div', { class: 'mb-4 flex items-center gap-3' },
            h('span', { class: 'flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white' }, h('i', { class: cat.icon })),
            h('h2', { class: 'text-xl font-bold text-slate-900 dark:text-white' }, cat.name),
            h('span', { class: 'text-sm text-slate-400' }, cat.tools.length + ' 个工具'),
          ),
          h('div', { class: 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3' }, ...cat.tools.map((t) => this._toolCard(t))),
        );
        list.appendChild(section);
      }
    } catch (e) {
      showToast('加载工具列表失败：' + e.message, 'error');
    }
  },
};
