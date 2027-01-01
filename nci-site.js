/* ===== NCI site settings ============================================
   When the email-list and giving accounts are ready, paste their links
   below and upload this file. Nothing else needs to change.
   newsletterAction: the form "action" URL from your email service
     (Buttondown: https://buttondown.com/api/emails/embed-subscribe/YOURNAME)
   newsletterField: the email field name your service expects
     (Buttondown: email   Mailchimp: EMAIL)
   givingUrl: your online donation page (Zeffy, Givebutter, etc.)
   ==================================================================== */
window.NCI_LINKS = window.NCI_LINKS || {
  newsletterAction: 'https://buttondown.com/api/emails/embed-subscribe/nciresearch',
  newsletterField: 'email',
  givingUrl: ''
};

/* Northstar Civic Institute — mobile menu */
(function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (!toggle || !nav) return;
  var root = document.documentElement;
  function setOpen(open) {
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.querySelector('.nav-toggle__label').textContent = open ? 'Close' : 'Menu';
    root.classList.toggle('nav-open', open);
  }
  toggle.addEventListener('click', function () {
    setOpen(toggle.getAttribute('aria-expanded') !== 'true');
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && root.classList.contains('nav-open')) { setOpen(false); toggle.focus(); }
  });
  document.addEventListener('click', function (e) {
    if (root.classList.contains('nav-open') && !nav.contains(e.target) && !toggle.contains(e.target)) setOpen(false);
  });
  nav.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
  // Match the CSS query exactly, including fractional viewport widths.
  var narrow = window.matchMedia('(max-width: 760px)');
  // Hiding a focused control can reset activeElement to body before the
  // media-query callback. Remember only the last meaningful nav focus.
  var lastNavFocus = '';
  document.addEventListener('focusin', function (e) {
    if (nav.contains(e.target)) lastNavFocus = 'nav';
    else if (toggle.contains(e.target)) lastNavFocus = 'toggle';
    else if (e.target !== document.body && e.target !== root) lastNavFocus = '';
    if (root.classList.contains('nav-open') && !nav.contains(e.target) && !toggle.contains(e.target)) setOpen(false);
  });
  document.addEventListener('pointerdown', function (e) {
    if (!nav.contains(e.target) && !toggle.contains(e.target)) lastNavFocus = '';
  });
  var onNarrow = function (e) {
    var focused = document.activeElement;
    var lost = focused === document.body || focused === root;
    var wasToggle = focused === toggle || (lost && lastNavFocus === 'toggle');
    var wasNav = nav.contains(focused) || (lost && lastNavFocus === 'nav');
    setOpen(false);
    if (!document.hasFocus()) return;
    if (!e.matches && wasToggle) { var first = nav.querySelector('a'); if (first) first.focus(); }
    else if (e.matches && wasNav) toggle.focus();
  };
  if (narrow.addEventListener) narrow.addEventListener('change', onNarrow); else narrow.addListener(onNarrow);
})();

/* Brief tools: reading progress, share and cite (brief pages only) */
(function () {
  var body = document.querySelector('.brief-body');
  if (!body || !document.querySelector('meta[property="og:type"][content="article"]')) return;
  var bar = document.createElement('div');
  bar.className = 'read-progress'; bar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(bar);
  var ticking = false;
  function update() {
    var r = body.getBoundingClientRect(), total = r.height - window.innerHeight;
    var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 1;
    bar.style.transform = 'scaleX(' + p + ')'; ticking = false;
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  update();

  var hero = document.querySelector('.brief-hero .container');
  if (!hero) return;
  var link = document.querySelector('link[rel="canonical"]');
  var canonical = new URL(link ? link.href : location.origin + location.pathname);
  canonical.search = ''; canonical.hash = '';
  var url = canonical.href;
  var h1 = document.querySelector('h1');
  var title = h1 ? h1.textContent.trim() : document.title;
  var author = 'Northstar Civic Institute', published = '', updated = '';
  document.querySelectorAll('.meta-row > span').forEach(function (s) {
    var match = s.textContent.trim().match(/^(Author|Byline|Updated|Published)(?:\s*:\s*|\s+)(.+)$/i);
    if (!match) return;
    var label = match[1].toLowerCase(), value = match[2].trim();
    if (label === 'author' || label === 'byline') author = value.replace(/,\s*Executive Director$/i, '');
    if (label === 'published') published = value;
    if (label === 'updated') updated = value;
  });
  var date = updated ? ', updated ' + updated : published ? ', published ' + published : '';
  // Quotation marks inside the title become single marks inside the citation's double marks.
  var quotedTitle = title.replace(/"([^"]*)"/g, '‘$1’').replace(/“/g, '‘').replace(/”/g, '’');
  var citation = author + '. “' + quotedTitle + (/[.?!]$/.test(title) ? '' : '.') + '” Northstar Civic Institute' + date + '. ' + url;

  var toast = document.createElement('p');
  toast.className = 'copy-toast'; toast.setAttribute('role', 'status'); toast.setAttribute('aria-live', 'polite');
  document.body.appendChild(toast);
  var timer;
  function say(msg) {
    toast.textContent = msg; toast.classList.add('is-visible');
    clearTimeout(timer); timer = setTimeout(function () { toast.classList.remove('is-visible'); }, 2400);
  }
  var manual = document.createElement('div');
  manual.className = 'manual-copy'; manual.hidden = true;
  var manualLabel = document.createElement('label');
  manualLabel.htmlFor = 'nci-manual-copy'; manualLabel.textContent = 'Copy text manually';
  var manualText = document.createElement('textarea');
  manualText.id = 'nci-manual-copy'; manualText.readOnly = true; manualText.rows = 4;
  var manualClose = document.createElement('button');
  manualClose.type = 'button'; manualClose.className = 'button button--secondary button--small'; manualClose.textContent = 'Close manual copy';
  manual.append(manualLabel, manualText, manualClose);
  var copyTrigger;
  manualClose.addEventListener('click', function () {
    manual.hidden = true;
    if (copyTrigger && copyTrigger.isConnected) copyTrigger.focus();
  });
  function showManual(text) {
    manualText.value = text; manual.hidden = false;
    manualText.focus(); manualText.select();
    say('Automatic copy failed. Select and copy the text in the field.');
  }
  // Safari does not focus a tapped button, so remember the button itself.
  function copy(text, done, trigger) {
    copyTrigger = trigger;
    manual.hidden = true;
    if (navigator.clipboard && window.isSecureContext) {
      try { navigator.clipboard.writeText(text).then(function () { say(done); }, function () { fallback(text, done); }); }
      catch (e) { fallback(text, done); }
    } else { fallback(text, done); }
  }
  function fallback(text, done) {
    var ta = document.createElement('textarea');
    ta.value = text; ta.readOnly = true; ta.style.position = 'fixed'; ta.style.opacity = '0';
    var previousFocus = document.activeElement, copied = false;
    document.body.appendChild(ta);
    try { ta.focus(); ta.select(); ta.setSelectionRange(0, ta.value.length); copied = document.execCommand('copy'); }
    catch (e) { copied = false; }
    finally {
      ta.remove();
      if (copied && previousFocus && previousFocus.isConnected && previousFocus.focus) previousFocus.focus();
    }
    if (copied) say(done); else showManual(text);
  }
  var tools = document.createElement('div');
  tools.className = 'brief-tools';
  function tool(tag, label, attrs) {
    var el = document.createElement(tag);
    el.className = 'button button--secondary button--small';
    el.textContent = label;
    Object.keys(attrs).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    tools.appendChild(el);
  }
  // Without a share sheet (most desktops) the Share button only copies the link, so say so.
  tool('button', 'Cite this brief', { type: 'button', 'data-tool': 'cite' });
  tool('button', navigator.share ? 'Share' : 'Copy link', { type: 'button', 'data-tool': 'share' });
  tool('a', 'Share on X', { target: '_blank', rel: 'noopener noreferrer', 'aria-label': 'Share on X (opens in a new tab)',
    href: 'https://x.com/intent/post?text=' + encodeURIComponent(title) + '&url=' + encodeURIComponent(url) + '&via=CivicNorthstar' });
  tool('a', 'Share on LinkedIn', { target: '_blank', rel: 'noopener noreferrer', 'aria-label': 'Share on LinkedIn (opens in a new tab)',
    href: 'https://www.linkedin.com/sharing/share-offsite/?url=' + encodeURIComponent(url) });
  var actions = hero.querySelector('.brief-actions');
  var summary = hero.querySelector('.scholarly-summary');
  if (summary) summary.insertAdjacentElement('beforebegin', tools);
  else if (actions) actions.insertAdjacentElement('afterend', tools);
  else hero.appendChild(tools);
  tools.insertAdjacentElement('afterend', manual);
  tools.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.tool === 'share') {
      if (navigator.share) { navigator.share({ title: title, url: url }).catch(function () {}); }
      else { copy(url, 'Link copied', b); }
    } else { copy(citation, 'Citation copied', b); }
  });
})();


/* Subscribe forms and giving links */
(function () {
  var L = window.NCI_LINKS || {};
  document.querySelectorAll('[data-subscribe]').forEach(function (form) {
    var input = form.querySelector('input[type="email"]');
    if (!input) return;
    if (L.newsletterAction) {
      form.action = L.newsletterAction; form.method = 'post'; form.target = '_blank';
      input.name = L.newsletterField || 'email';
      return;
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!input.checkValidity()) { input.reportValidity(); return; }
      var body = 'Please add ' + input.value.trim() + ' to the NCI Policy Watch and research updates list.';
      window.location.href = 'mailto:info@nciresearch.org?subject=' + encodeURIComponent('Subscribe to NCI updates') + '&body=' + encodeURIComponent(body);
      var note = form.querySelector('.subscribe-form__note');
      if (note) {
        note.setAttribute('role', 'status');
        note.textContent = 'Your email app should open with the request ready. Tap send to finish subscribing. If nothing opened, email ';
        var mail = document.createElement('a');
        mail.href = 'mailto:info@nciresearch.org?subject=' + encodeURIComponent('Subscribe to NCI updates');
        mail.textContent = 'info@nciresearch.org';
        note.appendChild(mail);
        note.appendChild(document.createTextNode(' with the subject \u201CSubscribe to NCI updates.\u201D'));
      }
    });
  });
  if (L.givingUrl) {
    document.querySelectorAll('[data-give-link]').forEach(function (a) {
      a.href = L.givingUrl; a.hidden = false; a.target = '_blank'; a.rel = 'noopener';
    });
  }
})();

/* Self-expiring dates. Mark a deadline with data-expires="YYYY-MM-DD"; after that day it is
   labeled "Past" (or data-expired-label), or its text is swapped for data-expired-text. */
(function () {
  var items = document.querySelectorAll('[data-expires]');
  if (!items.length) return;
  var now = new Date();
  Array.prototype.forEach.call(items, function (el) {
    var p = (el.getAttribute('data-expires') || '').split('-');
    if (p.length !== 3) return;
    var end = new Date(+p[0], +p[1] - 1, +p[2], 23, 59, 59);
    if (now <= end) return;
    var text = el.getAttribute('data-expired-text');
    if (text) { el.textContent = text; return; }
    el.classList.add('is-past');
    if (!el.querySelector('.past-label')) {
      var label = document.createElement('span');
      label.className = 'past-label';
      label.textContent = el.getAttribute('data-expired-label') || 'Past';
      el.insertBefore(label, el.firstChild);
    }
  });
})();

/* Links to content inside a collapsed section open that section first */
(function () {
  function reveal() {
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
    var target = id && document.getElementById(id);
    if (!target) return;
    var opened = false;
    for (var d = target.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) {
      if (!d.open) { d.open = true; opened = true; }
    }
    // A link to a topic or section opens its own fold too.
    if (target.matches('.watch-topic, .library-group')) {
      var own = target.querySelector('details.fold');
      if (own && !own.open) { own.open = true; opened = true; }
    }
    if (opened) target.scrollIntoView();
  }
  window.addEventListener('hashchange', reveal);
  // A second click on the same link does not fire hashchange.
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (a && a.pathname === location.pathname && a.hash && a.hash === location.hash) reveal();
  });
  window.addEventListener('beforeprint', function () {
    document.querySelectorAll('details.evidence-log:not([open]), details.fold:not([open]), .correction-list details:not([open])').forEach(function (d) { d.open = true; d.setAttribute('data-print-open', ''); });
  });
  window.addEventListener('afterprint', function () {
    document.querySelectorAll('details[data-print-open]').forEach(function (d) { d.open = false; d.removeAttribute('data-print-open'); });
  });
  reveal();
})();

/* Brief reading tools: source previews, current section, phone tables, table filter, score sheet.
   These only rearrange or preview text already in the brief; nothing is stored or sent. */
(function () {
  var body = document.querySelector('.brief-body');
  if (!body) return;
  function make(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  }

  // Tuck long lists of earlier files under the current ones
  Array.prototype.forEach.call(document.querySelectorAll('main p.muted'), function (p) {
    if (!/^Current PDF and Word files/.test(p.textContent.trim()) || p.querySelectorAll('a').length < 6) return;
    var at = Array.prototype.filter.call(p.childNodes, function (n) { return n.nodeType === 3 && /Earlier (files|editions): /.test(n.data); })[0];
    if (!at) return;
    var cut = at.splitText(at.data.search(/Earlier (files|editions): /));
    cut.data = cut.data.replace(/^Earlier (files|editions): /, '');
    var fold = make('details', 'fold'), rest = make('p', 'muted fold__body');
    fold.appendChild(make('summary', '', 'Earlier files'));
    while (cut) { var next = cut.nextSibling; rest.appendChild(cut); cut = next; }
    fold.appendChild(rest);
    p.after(fold);
  });

  // Current section in the outline
  var toc = Array.prototype.slice.call(document.querySelectorAll('aside.brief-toc a[href^="#"], nav.brief-toc a[href^="#"]'));
  var spots = toc.map(function (a) { return document.getElementById(a.hash.slice(1)); });
  var busy = false;
  function mark() {
    busy = false;
    var now = -1;
    spots.forEach(function (el, i) { if (el && el.getBoundingClientRect().top < 160) now = i; });
    toc.forEach(function (a, i) { if (i === now) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); });
  }
  if (toc.length) {
    window.addEventListener('scroll', function () { if (!busy) { busy = true; requestAnimationFrame(mark); } }, { passive: true });
    mark();
  }

  // Source previews
  var pop = null, opener = null;
  function closePop(refocus) {
    if (!pop) return;
    pop.remove(); pop = null;
    if (refocus && opener && opener.isConnected) opener.focus({ preventScroll: true });
  }
  function numbers(text) {
    var out = [];
    text.replace(/[\[\]\s]/g, '').split(',').forEach(function (part) {
      var m = part.match(/^(\d+)(?:[-\u2013](\d+))?$/);
      if (!m) return;
      for (var n = +m[1]; n <= +(m[2] || m[1]) && out.length < 12; n++) out.push(n);
    });
    return out;
  }
  function openPop(link, items) {
    closePop(false); opener = link;
    pop = make('div', 'cite-pop'); pop.tabIndex = -1;
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-label', items.length > 1 ? 'Sources' : 'Source ' + items[0].n);
    var list = make('ul', 'cite-pop__list');
    items.forEach(function (item) {
      var li = make('li');
      li.appendChild(make('span', 'cite-pop__num', '[' + item.n + ']'));
      Array.prototype.forEach.call(item.el.childNodes, function (node) { li.appendChild(node.cloneNode(true)); });
      li.querySelectorAll('[id]').forEach(function (el) { el.removeAttribute('id'); });
      list.appendChild(li);
    });
    var bar = make('div', 'cite-pop__bar'), all = make('a', '', 'Go to references'), shut = make('button', '', 'Close');
    all.href = link.getAttribute('href'); shut.type = 'button';
    all.addEventListener('click', function () { closePop(false); });
    shut.addEventListener('click', function () { closePop(true); });
    bar.append(all, shut); pop.append(list, bar);
    document.body.appendChild(pop);
    var r = link.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
    pop.style.left = Math.max(16, Math.min(r.left, document.documentElement.clientWidth - w - 16)) + window.scrollX + 'px';
    pop.style.top = (r.bottom + h + 12 > window.innerHeight && r.top > h + 12 ? r.top - h - 8 : r.bottom + 8) + window.scrollY + 'px';
    pop.focus({ preventScroll: true });
  }
  body.addEventListener('click', function (e) {
    var link = e.target.closest('a[href^="#s"]');
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var items = numbers(link.textContent).map(function (n) { return { n: n, el: document.getElementById('s' + n) }; })
      .filter(function (x) { return x.el && x.el.tagName === 'LI'; });
    if (!items.length) return;
    e.preventDefault(); openPop(link, items);
  });
  document.addEventListener('pointerdown', function (e) { if (pop && !pop.contains(e.target)) closePop(false); });
  document.addEventListener('keydown', function (e) {
    if (!pop) return;
    if (e.key === 'Escape') { closePop(true); return; }
    if (e.key !== 'Tab' || !pop.contains(document.activeElement)) return;
    // Leaving the preview returns the reader to the citation instead of the end of the page.
    var stops = pop.querySelectorAll('a[href], button'), at = document.activeElement;
    if (e.shiftKey ? (at === pop || at === stops[0]) : at === stops[stops.length - 1]) { e.preventDefault(); closePop(true); }
  });
  document.addEventListener('focusin', function (e) { if (pop && !pop.contains(e.target)) closePop(false); });

  // Tables: stack on phones, filter when long
  var count = 0;
  body.querySelectorAll('.table-wrap > table').forEach(function (table) {
    if (table.classList.contains('nf-chart') || table.querySelector('[rowspan], [colspan]') || !table.tHead || !table.tBodies.length) return;
    var wrap = table.parentElement, heads = Array.prototype.map.call(table.tHead.rows[0].cells, function (c) { return c.textContent.trim(); });
    var rows = Array.prototype.slice.call(table.tBodies[0].rows);
    // Explicit roles keep table semantics when the phone layout changes display.
    table.setAttribute('role', 'table');
    table.tHead.setAttribute('role', 'rowgroup'); table.tBodies[0].setAttribute('role', 'rowgroup');
    Array.prototype.forEach.call(table.rows, function (row) { row.setAttribute('role', 'row'); });
    Array.prototype.forEach.call(table.tHead.rows[0].cells, function (c) { c.setAttribute('role', 'columnheader'); });
    rows.forEach(function (row) {
      Array.prototype.forEach.call(row.cells, function (c, i) {
        c.setAttribute('role', c.tagName === 'TH' ? 'rowheader' : 'cell');
        c.setAttribute('data-label', heads[i] || '');
      });
    });
    wrap.classList.add('table-stack');

    if (wrap.classList.contains('viz-score')) { scoreSheet(wrap, rows); return; }
    if (rows.length < 8) return;
    var id = 'table-filter-' + (++count), tools = make('div', 'table-tools'), label = make('label', '', 'Find in this table'), input = make('input'), status = make('span');
    label.htmlFor = id; input.id = id; input.type = 'search'; input.autocomplete = 'off';
    status.setAttribute('role', 'status');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase(), shown = 0;
      rows.forEach(function (row) {
        var hit = !q || row.textContent.toLowerCase().indexOf(q) > -1;
        row.classList.toggle('is-filtered', !hit); if (hit) shown++;
      });
      status.textContent = q ? shown + ' of ' + rows.length + ' rows' : '';
    });
    tools.append(label, input, status);
    wrap.insertAdjacentElement('beforebegin', tools);
  });

  // Working copy of the procurement scorecard
  function scoreSheet(wrap, rows) {
    var tools = make('div', 'table-tools'), start = make('button', 'button button--secondary button--small', 'Try the scorecard');
    start.type = 'button'; tools.appendChild(start);
    wrap.insertAdjacentElement('beforebegin', tools);
    start.addEventListener('click', function () {
      tools.remove();
      var inputs = [], max = 0, total = make('div', 'score-total'), out = make('strong'), rose = compass(rows);
      // No total appears until the reader confirms every pass/fail gate.
      var gates = make('fieldset', 'score-gates'), checks = ['Legal authority', 'Minimum data and security control', 'Evidence access', 'A credible exit'].map(function (name) {
        var l = make('label'), c = make('input'); c.type = 'checkbox'; c.addEventListener('change', add);
        l.append(c, document.createTextNode(' ' + name)); gates.appendChild(l); return c;
      });
      gates.insertBefore(make('legend', '', 'First: which gates does the purchase pass?'), gates.firstChild);
      function add() {
        var sum = 0, filled = 0;
        inputs.forEach(function (x) { if (x.value !== '' && x.validity.valid) { sum += +x.value; filled++; } });
        rose.draw(inputs.map(function (x) { return x.value !== '' && x.validity.valid ? +x.value : 0; }));
        if (!checks.every(function (c) { return c.checked; })) { out.textContent = 'No total yet: all four gates must pass first.'; return; }
        out.textContent = 'Total: ' + sum + ' of ' + max + ' (' + filled + ' of ' + inputs.length + ' categories scored)';
      }
      rows.forEach(function (row) {
        var top = parseInt(row.cells[1].textContent, 10), label = make('label', 'score-input', 'Your score'), x = make('input');
        max += top; x.type = 'number'; x.min = 0; x.max = top; x.step = 1; x.inputMode = 'numeric';
        x.setAttribute('aria-label', 'Your score for ' + row.cells[0].textContent.trim() + ', 0 to ' + top);
        x.addEventListener('input', add);
        // Out-of-range entries are flagged, not counted.
        x.addEventListener('change', function () { if (!x.validity.valid) x.reportValidity(); });
        label.appendChild(x); row.cells[1].appendChild(label); inputs.push(x);
      });
      out.setAttribute('role', 'status');
      total.append(out, make('div', '', 'The weights are NCI\u2019s judgment, not tested or validated. There is no passing score. Your scores stay on this page and clear when you leave.'));
      wrap.insertAdjacentElement('beforebegin', gates);
      wrap.insertAdjacentElement('afterend', total);
      total.insertAdjacentElement('afterend', rose.el);
      add(); checks[0].focus();
    });
  }

  // Compass chart: one needle per category, needle length in points
  function compass(rows) {
    var NS = 'http://www.w3.org/2000/svg', C = 220, R = 150, TOP = 15;
    var el = make('div', 'rose'), svg = document.createElementNS(NS, 'svg');
    var tops = rows.map(function (r) { return parseInt(r.cells[1].textContent, 10); });
    svg.setAttribute('viewBox', '0 0 440 440'); svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Compass chart of your scores by category. The scores are in the table above.');
    function at(i, v) {
      var a = 2 * Math.PI * i / rows.length - Math.PI / 2;
      return [C + Math.cos(a) * R * v / TOP, C + Math.sin(a) * R * v / TOP].map(function (n) { return n.toFixed(1); });
    }
    function draw(tag, cls, attrs) {
      var n = document.createElementNS(NS, tag); if (cls) n.setAttribute('class', cls);
      Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
      svg.appendChild(n); return n;
    }
    [5, 10, 15].forEach(function (v) { draw('circle', 'rose__ring', { cx: C, cy: C, r: R * v / TOP }); });
    tops.forEach(function (v, i) { var p = at(i, TOP); draw('line', 'rose__axis', { x1: C, y1: C, x2: p[0], y2: p[1] }); });
    function needle(i, v) {
      if (!v) return '';
      var w = Math.min(3, v / 2);
      function side(k) { var a = 2 * Math.PI * (i + k) / rows.length - Math.PI / 2; return (C + Math.cos(a) * R * w / TOP).toFixed(1) + ',' + (C + Math.sin(a) * R * w / TOP).toFixed(1); }
      return [C + ',' + C, side(-.42), at(i, v).join(','), side(.42)].join(' ');
    }
    tops.forEach(function (v, i) { draw('polygon', 'rose__max', { points: needle(i, v) }); });
    var scores = tops.map(function () { return draw('polygon', 'rose__score', { points: '' }); });
    tops.forEach(function (v, i) {
      var p = at(i, TOP + 2.2), t = draw('text', '', { x: p[0], y: p[1], 'dominant-baseline': 'middle', 'text-anchor': 'middle' });
      t.textContent = i + 1;
    });
    el.append(svg, make('p', '', 'Needles follow the table order, 1 to ' + rows.length + '. Dashed gold is the maximum; solid gold is your score.'));
    return { el: el, draw: function (vals) { vals.forEach(function (v, i) { scores[i].setAttribute('points', needle(i, v)); }); } };
  }

  // Pricing brief: the three practices side by side, with made-up prices
  var ads = document.getElementById('pricing-and-ads'), adsTable = ads && ads.querySelector('.table-wrap');
  if (adsTable) {
    var cases = [
      ['Dynamic pricing', '$5.00', '$5.00', '', '', 'Demand is up, so the price rises for everyone. When demand falls, it can drop for everyone.'],
      ['Personalized pricing', '$3.50', '$4.50', '', '', 'Same item, same moment. Data about each shopper changes the price: one pays less, one pays more.'],
      ['Personalized ads', '$4.00', '$4.00', 'Ad: running shoes', 'Ad: camping gear', 'The price is the same. Data about each shopper changes the ad.']
    ];
    var demo = make('fieldset', 'price-demo'), picks = make('div', 'price-demo__picks'), pair = make('div', 'price-demo__pair'), why = make('p', 'price-demo__why');
    demo.appendChild(make('legend', '', 'See the difference: two shoppers, one coffee'));
    var cards = ['Shopper A', 'Shopper B'].map(function (name) {
      var card = make('div', 'price-demo__card'), price = make('span', 'price-demo__price'), ad = make('span', 'price-demo__ad');
      card.append(make('strong', '', name), price, ad); pair.appendChild(card);
      return { price: price, ad: ad };
    });
    var show = function (k) {
      cards.forEach(function (card, i) {
        card.price.textContent = k[1 + i]; card.ad.textContent = k[3 + i]; card.ad.hidden = !k[3 + i];
      });
      why.textContent = k[5];
    };
    cases.forEach(function (k, i) {
      var label = make('label'), radio = make('input');
      radio.type = 'radio'; radio.name = 'price-demo'; radio.checked = i === 0;
      radio.addEventListener('change', function () { show(k); });
      if (i === 0) label.className = 'is-picked'; label.append(radio, document.createTextNode(k[0])); picks.appendChild(label);
    });
    why.setAttribute('role', 'status');
    show(cases[0]);
    demo.append(picks, pair, why, make('p', 'price-demo__note', 'Made-up prices to show the idea, not any company’s. The usual price here is $4.00.'));
    adsTable.insertAdjacentElement('beforebegin', demo);
  }

  // Risk brief: one audience, three ad tests. Figures match the sourced text in that section.
  var adBills = document.getElementById('ad-bills'), adBillsTable = adBills && adBills.querySelector('.table-wrap');
  if (adBillsTable) {
    var tests = [['Expired Michigan bills', 30, 'Up to 30% could be under 21'], ['American Gaming Association code', 26.4, 'Up to 26.4% can be under 21'], ['Responsible Online Gaming Association code', 25, 'Up to 25% can be below legal age, which is 21 in Michigan']];
    var tester = make('fieldset', 'price-demo ad-test'), reach = make('label', 'ad-test__label'), range = make('input'), now = make('strong'), trio = make('div', 'price-demo__pair ad-test__cards'), sum = make('p', 'price-demo__why');
    var typed = make('label', 'ad-test__exact', 'Or type an exact percent, 0 to 60'), exact = make('input'), wait;
    tester.appendChild(make('legend', '', 'Try it: would this audience pass?'));
    range.type = 'range'; range.min = 0; range.max = 60; range.step = 0.1; range.value = 28; range.id = 'ad-test-range'; reach.htmlFor = range.id;
    exact.type = 'number'; exact.min = 0; exact.max = 60; exact.step = 0.1; exact.inputMode = 'decimal'; exact.value = 28; typed.appendChild(exact);
    now.setAttribute('aria-hidden', 'true'); // the slider already announces its value
    reach.append(document.createTextNode('Share of the audience expected to be under 21: '), now);
    var results = tests.map(function (t) {
      var card = make('div', 'price-demo__card'), verdict = make('span', 'ad-test__verdict');
      card.append(make('strong', '', t[0]), verdict, make('span', '', t[2])); trio.appendChild(card);
      return verdict;
    });
    var judge = function (from) {
      var valid = from.value !== '' && from.validity.valid, v = +from.value, passed = 0;
      exact.setAttribute('aria-invalid', !valid);
      if (valid) { (from === range ? exact : range).value = v; now.textContent = v + '%'; range.setAttribute('aria-valuetext', v + ' percent'); }
      tests.forEach(function (t, i) {
        var ok = valid && v <= t[1]; if (ok) passed++;
        results[i].textContent = !valid ? 'No result' : ok ? 'Within the limit' : 'Over the limit'; results[i].classList.toggle('is-over', valid && !ok);
      });
      var say = function () { sum.textContent = valid ? 'At ' + v + '%, this audience would be within ' + passed + ' of 3 limits. NCI found no audience limit in Michigan\u2019s sportsbook rules today.' : 'Enter a percent from 0 to 60, with no more than one decimal place.'; };
      // Wait for a pause so screen readers hear one result, not one per tenth of a percent.
      clearTimeout(wait); if (sum.textContent) wait = setTimeout(say, 300); else say();
    };
    sum.setAttribute('role', 'status'); [range, exact].forEach(function (x) { x.addEventListener('input', function () { judge(x); }); }); judge(range);
    tester.append(reach, range, typed, trio, sum, make('p', 'price-demo__note', 'This compares audience limits only. The bills never became law. The two codes are industry rules for each group\u2019s members, not law.'));
    var adFinder = adBillsTable.previousElementSibling;
    (adFinder && adFinder.classList.contains('table-tools') ? adFinder : adBillsTable).insertAdjacentElement('beforebegin', tester);
  }

  // Timelines with topics: show one thread at a time
  body.querySelectorAll('.viz-timeline').forEach(function (wrap) {
    var rows = Array.prototype.slice.call(wrap.querySelectorAll('tr[data-topic]')); if (!rows.length) return;
    var set = make('fieldset', 'topic-filter'), count = make('span', 'topic-filter__count'), finder = wrap.previousElementSibling;
    if (finder && finder.classList.contains('table-tools')) finder.remove();
    set.appendChild(make('legend', '', 'Show events about'));
    var pick = function (key) {
      var shown = 0;
      rows.forEach(function (r) { var hit = !key || r.dataset.topic.split(' ').indexOf(key) > -1; r.classList.toggle('is-filtered', !hit); if (hit) shown++; });
      count.textContent = shown + ' of ' + rows.length + ' events';
    };
    [['', 'Everything'], ['mi', 'Michigan'], ['court', 'Federal courts'], ['cftc', 'CFTC']].forEach(function (c, i) {
      var l = make('label'), r = make('input'); r.type = 'radio'; r.name = 'timeline-topic'; r.checked = !i;
      r.addEventListener('change', function () { pick(c[0]); });
      l.append(r, make('span', '', c[1])); set.appendChild(l);
    });
    count.setAttribute('role', 'status'); set.appendChild(count); pick('');
    wrap.insertAdjacentElement('beforebegin', set);
  });

  // Compass explorer: a table or outline as a clickable star, with the original one click away
  var NS = 'http://www.w3.org/2000/svg', roses = 0;
  function explorer(title, items) {
    var id = 'compass-' + (++roses), box = make('fieldset', 'compass'), grid = make('div', 'compass__grid'), dial = make('div', 'compass__dial');
    var panel = make('div', 'compass__panel'), picks = make('div', 'compass__picks'), svg = document.createElementNS(NS, 'svg'), arms = [];
    function part(tag, cls, attrs) {
      var n = document.createElementNS(NS, tag); n.setAttribute('class', cls);
      Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
      return n;
    }
    // The dial mirrors the labelled choices below it, so assistive technology uses those instead.
    svg.setAttribute('viewBox', '0 0 300 300'); svg.setAttribute('aria-hidden', 'true');
    svg.append(part('circle', 'compass__ring', { cx: 150, cy: 150, r: 118 }), part('circle', 'compass__ring', { cx: 150, cy: 150, r: 60 }));
    items.forEach(function (item, i) {
      var turn = 360 * i / items.length, a = turn * Math.PI / 180, arm = part('g', 'compass__arm', {});
      arm.append(part('polygon', 'compass__needle', { points: '150,150 137,122 150,36 163,122', transform: 'rotate(' + turn + ' 150 150)' }));
      var x = 150 + Math.sin(a) * 133, y = 150 - Math.cos(a) * 133;
      arm.append(part('circle', 'compass__dot', { cx: x.toFixed(1), cy: y.toFixed(1), r: 15 }));
      var num = part('text', 'compass__num', { x: x.toFixed(1), y: (y + 5).toFixed(1), 'text-anchor': 'middle' }); num.textContent = i + 1; arm.append(num);
      arm.addEventListener('click', function () { radios[i].click(); });
      svg.append(arm); arms.push(arm);
    });
    var radios = items.map(function (item, i) {
      var label = make('label'), radio = make('input');
      radio.type = 'radio'; radio.name = id; radio.checked = i === 0; if (i === 0) label.className = 'is-picked';
      radio.addEventListener('change', function () { show(i); });
      label.append(radio, make('span', 'compass__key', String(i + 1)), document.createTextNode(' ' + item.name)); picks.appendChild(label);
      return radio;
    });
    function show(i) {
      arms.forEach(function (arm, k) { arm.classList.toggle('is-on', k === i); });
      panel.textContent = '';
      panel.append(make('p', 'compass__name', items[i].name));
      items[i].fill(panel);
      panel.querySelectorAll('[id]').forEach(function (el) { el.removeAttribute('id'); });
    }
    panel.setAttribute('aria-live', 'polite');
    box.append(make('legend', '', title), grid); dial.append(svg); grid.append(dial, panel); box.append(picks);
    show(0);
    return box;
  }
  function copyInto(target, source) {
    Array.prototype.forEach.call(source.childNodes, function (n) { target.appendChild(n.cloneNode(true)); });
  }
  // Browsers without :has() need a class to show the selected choice.
  body.addEventListener('change', function (e) {
    var set = e.target.type === 'radio' && e.target.closest('.compass__picks, .price-demo__picks');
    if (set) set.querySelectorAll('label').forEach(function (l) { l.classList.toggle('is-picked', l.contains(e.target)); });
  });
  body.querySelectorAll('.viz-compass, .nf-athletes').forEach(function (wrap) {
    var table = wrap.matches('table') ? wrap : wrap.querySelector('table'), heads = Array.prototype.map.call(table.tHead.rows[0].cells, function (c) { return c.textContent.trim(); });
    var rows = Array.prototype.slice.call(table.tBodies[0].rows), finder = wrap.previousElementSibling;
    if (!finder || !finder.classList.contains('table-tools')) finder = null;
    var box = explorer('Explore: ' + heads[0].toLowerCase().replace('\u2026', ''), rows.map(function (row) {
      return { name: row.cells[0].textContent.trim().replace(/^\d+\.\s*/, ''), fill: function (panel) {
        for (var i = 1; i < row.cells.length; i++) {
          var part = make('div', 'compass__part'), text = make('p');
          copyInto(text, row.cells[i]); part.append(make('strong', '', heads[i]), text); panel.appendChild(part);
        }
      } };
    }));
    var swap = make('button', 'button button--secondary button--small compass-swap', 'Show as a table'); swap.type = 'button';
    function view(asTable) {
      wrap.classList.toggle('is-swapped', !asTable); if (finder) finder.classList.toggle('is-swapped', !asTable);
      box.hidden = asTable; swap.textContent = asTable ? 'Show the compass' : 'Show as a table';
    }
    swap.addEventListener('click', function () { view(!box.hidden); });
    (finder || wrap).insertAdjacentElement('beforebegin', box); box.insertAdjacentElement('afterend', swap);
    view(false);
  });

  // Archived briefs: compass outline built from the page's own sections
  if (/\/archive-/.test(location.pathname)) {
    var parts = Array.prototype.slice.call(body.querySelectorAll('section[id] > h2')).map(function (h) {
      return { name: h.textContent.trim(), fill: function (panel) {
        var first = h.parentElement.querySelector('p'), go = make('a', 'compass__go', 'Read this section'), line = first && h.parentElement.id !== 'sources' ? first.textContent.trim() : '';
        var stop = line.search(/[a-z0-9)\u201d"]{2}\.\s+[A-Z]/); // two characters, so "NCAA v. Alston" stays whole
        if (line) panel.append(make('p', '', stop > 0 ? line.slice(0, stop + 3) : line));
        go.href = '#' + h.parentElement.id; panel.append(go);
      } };
    });
    var lead = body.querySelector('section[id] > h2');
    if (parts.length > 2) lead.parentElement.insertAdjacentElement('beforebegin', explorer('Find your way around this brief', parts));
  }

  // College sports brief: move the roster limit and recount the programs
  var chart = Array.prototype.filter.call(body.querySelectorAll('.nf-chart'), function (t) { return /\d+ of \d+/.test(t.textContent) && t.querySelector('.nf-line'); })[0];
  if (/federal-college-sports-michigan-s4668/.test(location.pathname) && chart) {
    var teams = Array.prototype.map.call(chart.tBodies[0].rows, function (row) {
      var m = Array.prototype.map.call(row.cells, function (c) { return c.textContent.trim().match(/^(\d+) of (\d+)$/); }).filter(Boolean)[0]; return m && { share: 100 * m[1] / m[2], line: row.querySelector('.nf-line') };
    }).filter(function (x) { return x && x.line; });
    var tool = make('div', 'limit-tool'), lab = make('label', '', 'Move the limit and recount'), range = make('input'), said = make('output');
    range.type = 'range'; range.min = 10; range.max = 80; range.step = 5; range.value = 20; range.id = 'roster-limit'; lab.htmlFor = range.id; said.htmlFor = range.id;
    var count2 = function () {
      var v = +range.value, over = teams.filter(function (x) { return x.share > v; }).length;
      teams.forEach(function (x) { x.line.style.left = v + '%'; });
      said.textContent = 'At ' + v + ' percent, ' + over + ' of ' + teams.length + ' programs list more non-U.S. hometowns than the limit would allow. Hometown is not legal status.' + (v === 20 ? ' This is the limit in the bill.' : ' The bill\u2019s limit is 20 percent, and the table\u2019s \u201cAllowed\u201d column uses 20 percent.');
      range.setAttribute('aria-valuetext', v + ' percent');
    };
    range.addEventListener('input', count2);
    tool.append(lab, range, said); chart.insertAdjacentElement('afterend', tool); count2();
  }

  // College sports brief: show the rules for one group of schools
  body.querySelectorAll('.nf-matrix').forEach(function (table) {
    var heads = Array.prototype.map.call(table.tHead.rows[0].cells, function (c) { return c.textContent.trim(); });
    var rows = Array.prototype.slice.call(table.tBodies[0].rows), set = make('fieldset', 'matrix-pick'), told = make('p');
    set.appendChild(make('legend', '', 'Show the rules for'));
    told.setAttribute('role', 'status');
    ['All schools'].concat(heads.slice(1)).forEach(function (name, col) {
      var label = make('label'), radio = make('input');
      radio.type = 'radio'; radio.name = 'matrix-pick'; radio.checked = col === 0;
      radio.addEventListener('change', function () { pick(col); });
      label.append(radio, document.createTextNode(' ' + name)); set.appendChild(label);
    });
    function pick(col) {
      var n = { yes: 0, part: 0, no: 0 };
      Array.prototype.forEach.call(table.rows, function (row) {
        Array.prototype.forEach.call(row.cells, function (c, i) { c.classList.toggle('is-off', col > 0 && i > 0 && i !== col); });
      });
      table.classList.toggle('is-one', col > 0);
      if (col) rows.forEach(function (row) { ['yes', 'part', 'no'].forEach(function (k) { if (row.cells[col].classList.contains('nf-' + k)) n[k]++; }); });
      told.textContent = col ? heads[col] + ': ' + (n.yes === rows.length ? 'all ' + rows.length + ' rules would apply.' : n.yes + ' of these ' + rows.length + ' rules would apply' + (n.part ? ', ' + n.part + ' in part' : '') + ' and ' + n.no + ' would not.') : 'Pick a group to see only its rules.';
    }
    set.appendChild(told); table.insertAdjacentElement('beforebegin', set); pick(0);
  });
})();

// Briefing request: builds an email in the visitor's own app. Nothing is sent or stored by this page.
(function () {
  var f = document.querySelector('form[data-briefing]');
  if (!f) return;
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var v = function (id) { return document.getElementById(id).value.trim(); };
    var body = 'Organization and role: ' + v('bf-org') + '\n\nTopic: ' + v('bf-topic') + '\n\nDecision: ' + v('bf-q') + '\n\nTiming: ' + (v('bf-when') || 'Not stated') + '\n';
    location.href = 'mailto:research@nciresearch.org?subject=' + encodeURIComponent('NCI institutional briefing') + '&body=' + encodeURIComponent(body);
    document.getElementById('bf-note').textContent = 'Your email app should now be open. If it is not, email research@nciresearch.org.';
  });
})();
