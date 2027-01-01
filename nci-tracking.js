/* Optional, first-party NCI analytics. Never send form values or full link URLs. */
(function () {
  'use strict';
  if (window.NCIAnalytics) return;
  var ID = 'G-TNP9QNW082', KEY = 'nci.analytics.v2', TTL = 180 * 86400000;
  var enabled = false, started = false, choice = '', engaged = false, visibleMs = 0, since = null;
  var consentUntil = 0, persisted = false, returnFocus = null;
  // Current public editions from the publication register; no historical or private links.
  // PDF and Word versions of the same study count once per page load.
  var keyDocuments = {
    '/buy-outcomes-not-technology-2026-12-27': '/buy-outcomes-not-technology.html',
    '/surveillance-pricing-michigan-2026-12-28': '/surveillance-pricing-michigan.html',
    '/federal-college-sports-michigan-s4668-2026-12-27-rev2': '/federal-college-sports-michigan-s4668.html',
    '/federal-college-sports-michigan-s4668-2026-12-22': '/federal-college-sports-michigan-s4668.html',
    '/federal-college-sports-michigan-s4668-2026-12-20': '/federal-college-sports-michigan-s4668.html',
    '/youth-sports-gambling-exposure-michigan-2026-12-27': '/youth-sports-gambling-exposure-michigan.html',
    '/beyond-the-alert-gunshot-detection-2026-12-27': '/beyond-the-alert-gunshot-detection.html',
    '/miui-transition-first-month-2026-12-27': '/miui-transition-first-month.html',
    '/brief-prediction-markets-risk-ownership-2027-01-01-corrected': '/brief-prediction-markets-risk-ownership.html'
  }, clickedDocuments = Object.create(null);
  var page = location.pathname, canonical = document.querySelector('link[rel="canonical"]');
  var safePage = location.origin + page;
  if (canonical) {
    try { var url = new URL(canonical.href); if (url.origin === location.origin) safePage = url.origin + url.pathname; } catch (_) {}
  }
  // After Allow only: keep Google's ad click ID on the landing page view, and drop every other part of the address.
  var adPage = safePage;
  try {
    var clickId = ['gclid','gbraid','wbraid'].map(function (name) {
      var value = new URLSearchParams(location.search).get(name);
      return value && /^[A-Za-z0-9_-]{10,250}$/.test(value) ? name+'='+value : '';
    }).filter(Boolean)[0];
    if (clickId) adPage = safePage+'?'+clickId;
  } catch (_) {}
  var safeReferrer = '';
  try { if (document.referrer) safeReferrer = new URL(document.referrer).origin; } catch (_) {}
  function readChoice() {
    try {
      var item = JSON.parse(localStorage.getItem(KEY) || 'null');
      return item && Number.isFinite(item.until) && item.until > Date.now() && /^(allow|decline)$/.test(item.choice) ? item : null;
    } catch (_) { return null; }
  }
  function save(value) {
    choice = value;
    consentUntil = Date.now()+TTL;
    persisted = false;
    try {
      localStorage.setItem(KEY, JSON.stringify({choice:value, until:consentUntil}));
      persisted = true;
    } catch (_) {} // Explicit consent remains valid on this page only.
  }
  function currentConsent() {
    if (!enabled) return false;
    if (persisted) {
      var item = readChoice();
      if (!item || item.choice !== 'allow') { stop(); return false; }
      consentUntil = item.until;
    }
    if (choice !== 'allow' || Date.now() >= consentUntil) { stop(); return false; }
    return true;
  }
  function clearCookies() {
    document.cookie.split(';').forEach(function (item) {
      var name = item.split('=')[0].trim();
      if (!/^_ga(?:_|$)|^_gid$|^_gat(?:_|$)|^_gac_|^_gcl_/.test(name)) return;
      ['', location.hostname, '.'+location.hostname, 'nciresearch.org', '.nciresearch.org'].forEach(function (domain) {
        document.cookie = name+'=; Max-Age=0; Path=/; SameSite=Lax'+(domain?'; Domain='+domain:'');
      });
    });
  }
  function fire(name, extra) {
    if (!currentConsent()) return;
    window.gtag('event', name, Object.assign({page_location:safePage,page_referrer:safeReferrer,page_path:page}, extra || {}));
  }
  // One opportunity and one activation per heading per consented home document.
  // Static labels only. Do not derive event names or parameters from page content.
  var focusLinks = [
    ['camera', '/civic-governance-atlas.html#surveillance', 'home_camera_shown', 'home_camera_click'],
    ['data_center', '/civic-governance-atlas.html#data-centers', 'home_data_center_shown', 'home_data_center_click'],
    ['youth_sports', '/youth-sports-gambling-exposure-michigan.html', 'home_youth_sports_shown', 'home_youth_sports_click'],
    ['next_play', '/next-play.html', null, 'home_next_play_click']
  ];
  var focusSent = Object.create(null), focusObserver;
  function focusRule(a) {
    if ((page !== '/' && page !== '/index.html') || !document.body.classList.contains('home-page') ||
        !a.hasAttribute('data-nci-focus') || a.closest('header,footer,nav,[hidden],[inert],[aria-hidden="true"]') ||
        !a.getClientRects().length || getComputedStyle(a).visibility !== 'visible') return;
    return focusLinks.find(function (r) {
      return a.getAttribute('data-nci-focus') === r[0] && a.getAttribute('href') === r[1] &&
        a.href === location.origin + r[1] &&
        a.matches(r[2] ? 'main #work .lane > h3 > a' : 'main #work .lane > .smalllinks > a');
    });
  }
  function focusOnce(name) {
    if (!name || focusSent[name] || document.visibilityState !== 'visible' || !currentConsent()) return;
    focusSent[name] = true;
    fire(name, {page_referrer:''});
  }
  function observeFocus() {
    if (focusObserver) focusObserver.disconnect();
    if (!enabled || (page !== '/' && page !== '/index.html') || !window.IntersectionObserver ||
        document.visibilityState !== 'visible' || !currentConsent()) return;
    focusObserver = new IntersectionObserver(function (entries, observer) {
      if (!enabled || observer !== focusObserver || document.visibilityState !== 'visible') return;
      entries.forEach(function (entry) {
        var rule = focusRule(entry.target);
        if (rule && rule[2] && entry.isIntersecting && entry.intersectionRatio >= 0.5) {
          focusOnce(rule[2]);
          observer.unobserve(entry.target);
        }
      });
    }, {threshold:0.5});
    document.querySelectorAll('main #work .lane > h3 > a[data-nci-focus]').forEach(function (a) {
      var rule = focusRule(a);
      if (rule && !focusSent[rule[2]]) focusObserver.observe(a);
    });
  }
  document.addEventListener('visibilitychange', observeFocus);
  function start() {
    if (started || choice !== 'allow' || Date.now() >= consentUntil) return;
    started = enabled = true;
    window['ga-disable-'+ID] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('consent','default',{analytics_storage:'granted',ad_storage:'granted',ad_user_data:'granted',ad_personalization:'denied'});
    window.gtag('js',new Date());
    window.gtag('config',ID,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_expires:7776000,cookie_update:false,page_location:adPage,page_referrer:safeReferrer});
    fire('page_view',{page_location:adPage});
    if (!enabled) return;
    var tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id='+ID;
    tag.referrerPolicy = 'no-referrer';
    document.head.appendChild(tag);
    observeFocus();
    if (document.visibilityState === 'visible') since = performance.now();
  }
  function stop() {
    var wasEnabled = enabled;
    if (focusObserver) focusObserver.disconnect();
    enabled = false;
    since = null;
    window['ga-disable-'+ID] = true;
    if (wasEnabled && started) window.gtag('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    clearCookies();
    if (wasEnabled && started) location.reload();
  }
  function researchEngaged() {
    if (!currentConsent() || engaged || !document.body.hasAttribute('data-nci-research')) return;
    engaged = true; fire('brief_engaged');
  }
  function timeVisible() {
    if (!currentConsent()) return;
    if (since !== null) { visibleMs += performance.now()-since; since = null; }
    if (enabled && document.visibilityState === 'visible') since = performance.now();
    if (visibleMs >= 60000) researchEngaged();
  }
  document.addEventListener('visibilitychange',timeVisible);
  window.addEventListener('pageshow',currentConsent);
  window.addEventListener('focus',currentConsent);
  window.setInterval(timeVisible,1000);
  window.addEventListener('scroll',function () {
    if (!currentConsent() || document.visibilityState !== 'visible') return;
    var main = document.querySelector('main');
    if (!main) return;
    var box = main.getBoundingClientRect();
    if (box.height > window.innerHeight && (window.innerHeight-box.top)/box.height >= .75) researchEngaged();
  },{passive:true});
  document.addEventListener('click',function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a') : null;
    if (!enabled || !a) return;
    var href = a.getAttribute('href') || '', text = (a.textContent || '').toLowerCase();
    var dest;
    try { dest = new URL(href,location.href); } catch (_) { return; }
    if (/ledger-strategy-group|contact lsg/i.test(dest.pathname+' '+text)) return;
    if (a.hasAttribute('data-nci-focus')) {
      var rule = focusRule(a);
      if (rule && e.isTrusted && e.button === 0 && (!rule[2] || window.IntersectionObserver)) {
        focusOnce(rule[2]); // Fast clicks and keyboard activations can precede the observer.
        focusOnce(rule[3]);
      }
      return;
    }
    if (dest.origin === location.origin && !dest.search && !dest.hash &&
        /\.(pdf|docx)$/.test(dest.pathname) && a.closest('main') &&
        !a.closest('header,footer,nav,[hidden],[aria-hidden="true"]')) {
      var study = dest.pathname.replace(/\.(pdf|docx)$/, '');
      var article = keyDocuments[study];
      if (article && (page === '/briefs.html' ||
          (page === article && document.body.hasAttribute('data-nci-research')))) {
        if (currentConsent() && !clickedDocuments[study]) {
          clickedDocuments[study] = true;
          fire('research_document_click'); // Access intent only; no filename, link URL or download-success claim.
        }
        return;
      }
    }
    if (a.hasAttribute('data-give-link') && !a.hidden) { fire('donation_intent_click'); return; }
    if (dest.protocol === 'mailto:') {
      if (['donavan','info','research','partnerships','grants','media'].map(function (name) { return name + '@nciresearch.org'; }).indexOf(dest.pathname.toLowerCase()) === -1) return;
      var subject = dest.searchParams.get('subject') || '';
      if (/unsubscribe/i.test(subject)) return;
      if (/subscribe/i.test(subject)) fire('newsletter_intent_click');
      else if (/gift|donat|support/i.test(text+' '+subject) && page === '/support.html') fire('donation_intent_click');
      else if (/briefing/i.test(text+' '+subject)) fire('briefing_request_click');
      else fire('email_click');
      return;
    }
    // Contact intent only. The number itself is never sent.
    if (dest.protocol === 'tel:') {
      if (dest.pathname === '+19892723481') fire('phone_click');
      return;
    }
    if (dest.origin === location.origin && ['/briefings.html','/contact.html'].indexOf(dest.pathname) !== -1 && /briefing/i.test(text) && !a.closest('header,footer,nav')) fire('briefing_info_click');
  },true);
  document.addEventListener('submit',function (e) {
    var form = e.target;
    if (enabled && form && form.matches('[data-subscribe]') && form.checkValidity()) fire('newsletter_intent_click');
    if (enabled && form && form.matches('[data-briefing]') && form.checkValidity()) fire('briefing_request_click');
  },true);

  function button(label, handler) {
    var b = document.createElement('button'); b.type='button';
    b.className='button button--secondary'; b.textContent=label; b.addEventListener('click',handler); return b;
  }
  var panel = document.createElement('section');
  panel.setAttribute('aria-label','Analytics preferences');
  panel.className='consent-panel';
  var message = document.createElement('p');
  message.textContent='Optional analytics shows NCI how its research is used and whether its search ads lead people to it. You can decline and still access everything.';
  panel.appendChild(message);
  function restoreFocus() {
    var target = returnFocus && returnFocus.isConnected ? returnFocus : main;
    returnFocus = null;
    if (!target || !target.focus) return;
    if (target === main && !target.hasAttribute('tabindex')) target.setAttribute('tabindex','-1');
    target.focus();
  }
  function select(value) {
    var willReload = enabled && value === 'decline';
    save(value); panel.hidden=true;
    if (value==='allow') start(); else stop();
    if (!willReload) restoreFocus();
  }
  var allow=button('Allow analytics',function(){select('allow');});
  var decline=button('Decline analytics',function(){select('decline');});
  panel.appendChild(allow); panel.appendChild(document.createTextNode(' ')); panel.appendChild(decline);
  var link=document.createElement('a'); link.href='/privacy.html#privacy'; link.textContent='Privacy policy';
  panel.appendChild(document.createTextNode(' ')); panel.appendChild(link);
  var main=document.querySelector('main');
  if (main) main.parentNode.insertBefore(panel,main); else document.body.prepend(panel);
  function settings(e) {
    var opener = e && e.currentTarget || document.activeElement;
    if (opener && !panel.contains(opener) && opener !== document.body) returnFocus = opener;
    panel.hidden=false; allow.focus(); panel.scrollIntoView({block:'nearest'});
  }
  document.querySelectorAll('[data-nci-analytics-settings]').forEach(function(b){b.hidden=false;b.addEventListener('click',settings);});
  var footer=document.querySelector('.footer-bottom') || document.querySelector('footer');
  if (footer) footer.appendChild(button('Analytics settings',settings));
  window.NCIAnalytics={settings:settings};
  var initial = readChoice();
  if (initial) { choice=initial.choice; consentUntil=initial.until; persisted=true; }
  panel.hidden=!!choice;
  if (choice==='allow') start(); else {window['ga-disable-'+ID]=true;clearCookies();}
  window.addEventListener('storage',function(e){
    if(e.key!==KEY && e.key!==null) return;
    var next=readChoice();
    if (enabled) {
      if (!next || next.choice!=='allow') stop();
      else { consentUntil=next.until; persisted=true; }
    } else if ((next ? next.choice : '')!==choice) location.reload();
  });
})();
