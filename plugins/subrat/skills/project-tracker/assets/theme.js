(function () {
  var KEY = 'project-tracker-theme';

  function systemPrefersLight() {
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches;
  }

  function applyRoot(theme) {
    document.documentElement.classList.remove('theme-light', 'theme-dark');
    if (theme === 'light') document.documentElement.classList.add('theme-light');
    if (theme === 'dark') document.documentElement.classList.add('theme-dark');
  }

  function effective(theme) {
    if (theme === 'light' || theme === 'dark') return theme;
    return systemPrefersLight() ? 'light' : 'dark';
  }

  var stored = localStorage.getItem(KEY); // 'light' | 'dark' | null (auto)
  applyRoot(stored);

  function renderSwitch(el, theme) {
    var eff = effective(theme);
    el.setAttribute('data-theme', eff);
    el.setAttribute('aria-checked', eff === 'dark' ? 'true' : 'false');
    var lightLabel = el.querySelector('.ts-light');
    var darkLabel = el.querySelector('.ts-dark');
    if (lightLabel) lightLabel.classList.toggle('active', eff === 'light');
    if (darkLabel) darkLabel.classList.toggle('active', eff === 'dark');
  }

  document.addEventListener('DOMContentLoaded', function () {
    var el = document.getElementById('theme-toggle');
    if (!el) return;
    renderSwitch(el, stored);

    function toggle() {
      stored = effective(stored) === 'light' ? 'dark' : 'light';
      localStorage.setItem(KEY, stored);
      applyRoot(stored);
      renderSwitch(el, stored);
    }

    el.addEventListener('click', toggle);
  });
})();
