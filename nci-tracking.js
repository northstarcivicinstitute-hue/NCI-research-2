/* Optional, first-party NCI analytics. Never send form values or full link URLs. */
(function () {
  'use strict';
  if (window.NCIAnalytics) return;
  var ID = 'G-TNP9QNW082', KEY = 'nci.analytics.v1', TTL = 180 * 86400000;
  var enabled = false, started = false, choice = '', engaged = false, visibleMs = 0, since = null;
  var page = location.pathname, canonical = document.querySelector('link[rel="canonical"]');
  var safePage = location.origin + page;
  if (canonical) {
    try { var url = new URL(canonical.href); if (url.origin === location.origin) safePage = url.origin + url.pathname; } catch (_) {}
  }
  var safeReferrer = '';
  try { if (document.referrer) safeReferrer = new URL(document.referrer).origin; } catch (_) {}
  function readChoice() {
    try {
      var item = JSON.parse(localStorage.getItem(KEY) || 'null');
      return item && item.until > Date.now() && /^(allow|decline)$/.test(item.choice) ? item.choice : '';
    } catch (_) { return ''; }
  }
  function save(value) {
    choice = value;
    try { localStorage.setItem(KEY, JSON.stringify({choice:value, until:Date.now()+TTL})); } catch (_) {}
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
    if (!enabled) return;
    window.gtag('event', name, Object.assign({page_location:safePage,page_referrer:safeReferrer,page_path:page}, extra || {}));
  }
  function start() {
    if (started || choice !== 'allow') return;
    started = enabled = true;
    window['ga-disable-'+ID] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    window.gtag('js',new Date());
    window.gtag('config',ID,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_expires:7776000,cookie_update:false,page_location:safePage,page_referrer:safeReferrer});
    fire('page_view');
    var tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id='+ID;
    tag.referrerPolicy = 'no-referrer';
    document.head.appendChild(tag);
    if (document.visibilityState === 'visible') since = performance.now();
  }
  function stop() {
    enabled = false;
    window['ga-disable-'+ID] = true;
    if (started) window.gtag('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    clearCookies();
    if (started) location.reload();
  }
  function researchEngaged() {
    if (!enabled || engaged || !document.body.hasAttribute('data-nci-research')) return;
    engaged = true; fire('brief_engaged');
  }
  function timeVisible() {
    if (since !== null) { visibleMs += performance.now()-since; since = null; }
    if (enabled && document.visibilityState === 'visible') since = performance.now();
    if (visibleMs >= 60000) researchEngaged();
  }
  document.addEventListener('visibilitychange',timeVisible);
  window.setInterval(timeVisible,1000);
  window.addEventListener('scroll',function () {
    if (!enabled || document.visibilityState !== 'visible') return;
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
    if (a.hasAttribute('data-give-link') && !a.hidden) { fire('donation_intent_click'); return; }
    if (dest.protocol === 'mailto:') {
      if (dest.pathname.toLowerCase() !== 'donavan@nciresearch.org') return;
      var subject = dest.searchParams.get('subject') || '';
      if (/subscribe/i.test(subject)) fire('newsletter_intent_click');
      else if (/gift|donat|support/i.test(text+' '+subject) && page === '/support.html') fire('donation_intent_click');
      else if (/briefing/i.test(text+' '+subject)) fire('briefing_request_click');
      else fire('email_click');
      return;
    }
    if (dest.origin === location.origin && dest.pathname === '/briefings.html' && /briefing/i.test(text) && !a.closest('header,footer,nav')) fire('briefing_info_click');
  },true);
  document.addEventListener('submit',function (e) {
    var form = e.target;
    if (enabled && form && form.matches('[data-subscribe]') && form.checkValidity()) fire('newsletter_intent_click');
  },true);

  function button(label, handler) {
    var b = document.createElement('button'); b.type='button';
    b.className='button button--secondary'; b.textContent=label; b.addEventListener('click',handler); return b;
  }
  var panel = document.createElement('section');
  panel.setAttribute('aria-label','Analytics preferences');
  panel.style.cssText='padding:1rem;border:1px solid #c5a55a;background:#fff;color:#1b2a4a;max-width:48rem;margin:1rem auto;';
  var message = document.createElement('p');
  message.textContent='Optional analytics helps NCI understand how its research is used. You can decline and still access everything.';
  panel.appendChild(message);
  function select(value) {
    save(value); panel.hidden=true;
    if (value==='allow') start(); else stop();
  }
  var allow=button('Allow analytics',function(){select('allow');});
  var decline=button('Decline analytics',function(){select('decline');});
  panel.appendChild(allow); panel.appendChild(document.createTextNode(' ')); panel.appendChild(decline);
  var link=document.createElement('a'); link.href='/privacy.html#privacy'; link.textContent='Privacy policy';
  panel.appendChild(document.createTextNode(' ')); panel.appendChild(link);
  var main=document.querySelector('main');
  if (main) main.parentNode.insertBefore(panel,main); else document.body.prepend(panel);
  function settings() { panel.hidden=false; allow.focus(); panel.scrollIntoView({block:'nearest'}); }
  document.querySelectorAll('[data-nci-analytics-settings]').forEach(function(b){b.hidden=false;b.addEventListener('click',settings);});
  var footer=document.querySelector('.footer-bottom') || document.querySelector('footer');
  if (footer) footer.appendChild(button('Analytics settings',settings));
  window.NCIAnalytics={settings:settings};
  choice=readChoice(); panel.hidden=!!choice;
  if (choice==='allow') start(); else {window['ga-disable-'+ID]=true;clearCookies();}
  window.addEventListener('storage',function(e){if(e.key===KEY || e.key===null){var next=readChoice();if(next!==choice)location.reload();}});
})();
