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
  newsletterAction: '',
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
   labeled "Closed" (or data-expired-label), or its text is swapped for data-expired-text. */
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
      label.textContent = el.getAttribute('data-expired-label') || 'Closed';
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
    if (opened) target.scrollIntoView();
  }
  window.addEventListener('hashchange', reveal);
  // A second click on the same link does not fire hashchange.
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (a && a.pathname === location.pathname && a.hash && a.hash === location.hash) reveal();
  });
  window.addEventListener('beforeprint', function () {
    document.querySelectorAll('details.evidence-log, .correction-list details').forEach(function (d) { d.open = true; });
  });
  reveal();
})();
