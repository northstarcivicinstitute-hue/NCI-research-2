/* Light/dark button. Loads right after the stylesheets so a saved choice applies before the page is drawn.
   With no saved choice the site follows the device. The choice stays in this browser. */
(function () {
  'use strict';
  var KEY = 'nci.theme', device = window.matchMedia('(prefers-color-scheme: dark)'), saved = null, rules = [], button;
  Array.prototype.forEach.call(document.styleSheets, function (sheet) {
    try {
      Array.prototype.forEach.call(sheet.cssRules, function (r) { if (r.media && /prefers-color-scheme: ?dark/.test(r.media.mediaText)) rules.push(r); });
    } catch (_) {}
  });
  if (!rules.length) return;
  var auto = rules[0].media.mediaText;
  function read() { try { saved = localStorage.getItem(KEY); } catch (_) {} if (saved !== 'dark' && saved !== 'light') saved = null; }
  function dark() { return saved ? saved === 'dark' : device.matches; }
  function apply() {
    var media = !saved ? auto : saved === 'dark' ? 'screen' : 'not all';
    rules.forEach(function (r) { r.media.mediaText = media; });
    if (!button) return;
    var next = 'Switch to ' + (dark() ? 'light' : 'dark') + ' mode';
    button.setAttribute('aria-label', next); button.title = next; button.classList.toggle('is-dark', dark());
  }
  read(); apply();
  // Older browsers lack addEventListener on media queries.
  if (device.addEventListener) device.addEventListener('change', apply);
  window.addEventListener('storage', function (e) { if (e.key === KEY || e.key === null) { saved = null; read(); apply(); } });
  document.addEventListener('DOMContentLoaded', function () {
    var menu = document.querySelector('.site-header .nav-toggle');
    if (!menu) return;
    button = document.createElement('button'); button.type = 'button'; button.className = 'theme-toggle';
    button.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20"><g class="theme-toggle__sun"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.2 2.2M16.9 16.9l2.2 2.2M4.9 19.1l2.2-2.2M16.9 7.1l2.2-2.2"/></g><path class="theme-toggle__moon" d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"/></svg>';
    button.addEventListener('click', function () {
      var next = dark() ? 'light' : 'dark';
      // Matching the device again clears the choice, so automatic switching resumes.
      saved = (next === 'dark') === device.matches ? null : next;
      try { if (saved) localStorage.setItem(KEY, saved); else localStorage.removeItem(KEY); } catch (_) {}
      apply();
    });
    menu.insertAdjacentElement('beforebegin', button); apply();
  });
})();
