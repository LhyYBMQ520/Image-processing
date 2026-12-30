/* 主题切换、导航高亮、Toast 提示等全局交互 */
(function () {
  const root = document.documentElement;

  function applyTheme(theme) {
    root.classList.toggle('dark', theme === 'dark');
  }

  const toggleBtn = document.getElementById('theme-toggle');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const isDark = root.classList.contains('dark');
      applyTheme(isDark ? 'light' : 'dark');
      try { localStorage.setItem('theme', isDark ? 'light' : 'dark'); } catch (e) {}
    });
  }

  // 导航高亮
  const path = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach((a) => {
    const target = a.getAttribute('data-nav');
    const isActive = target === '/'
      ? path === '/'
      : path === target || path.startsWith(target + '/');
    if (isActive) {
      a.classList.add('text-brand-600', 'dark:text-brand-400', 'bg-slate-100', 'dark:bg-slate-800');
    }
  });

  // 移动端菜单
  const menuToggle = document.getElementById('menu-toggle');
  const mobileMenu = document.getElementById('mobile-menu');
  if (menuToggle && mobileMenu) {
    menuToggle.addEventListener('click', () => mobileMenu.classList.toggle('hidden'));
  }
})();

/* 全局工具函数 */
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') el.className = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) el.setAttribute(k, v);
  }
  for (const c of children) {
    if (c == null) continue;
    el.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

function showToast(message, type = 'info') {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const colors = {
    info: 'bg-slate-800 text-white dark:bg-slate-100 dark:text-slate-900',
    success: 'bg-emerald-600 text-white',
    error: 'bg-rose-600 text-white',
  };
  const icons = { info: 'fa-circle-info', success: 'fa-circle-check', error: 'fa-circle-exclamation' };
  const toast = h('div', { class: 'flex items-center gap-3 rounded-xl px-4 py-3 shadow-lg animate-fade-in max-w-sm ' + (colors[type] || colors.info) },
    h('i', { class: 'fa-solid ' + (icons[type] || icons.info) }),
    h('span', { class: 'text-sm font-medium' }, message),
  );
  root.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity .3s';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function debounce(fn, ms = 300) {
  let t;
  return function (...args) {
    clearTimeout(t);
    t = setTimeout(() => fn.apply(this, args), ms);
  };
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(2) + ' MB';
}
