const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.env.NCI_ANALYTICS_SOURCE || 'nci-tracking.js','utf8');
function setup({choice='',path='/archive-stadium-subsidies.html',research=true,ttl=180*86400000,storageFails=false,search=''}={}) {
  let now=0, wall=Date.now(), reloaded=0, focused=null;
  class ClockDate extends Date {
    constructor(...args){super(...(args.length?args:[wall]));}
    static now(){return wall;}
  }
  const listeners={}, winListeners={}, tags=[], buttons=[], intervals=[], stored=new Map();
  const setStored=(value,ms=ttl)=>{if(value)stored.set('nci.analytics.v2',JSON.stringify({choice:value,until:wall+ms}));else stored.delete('nci.analytics.v2');};
  if(choice) setStored(choice);
  function element(tag) {
    return {tag,children:[],hidden:false,isConnected:true,style:{},setAttribute(){},contains(x){return this.children.includes(x);},appendChild(x){this.children.push(x);if(tag==='head')tags.push(x);},addEventListener(n,f){this[n]=f;},focus(){focused=this;},scrollIntoView(){}};
  }
  const attrs=new Map();
  const main={parentNode:{insertBefore(){}},getBoundingClientRect(){return {height:2000,top:0};},hasAttribute:n=>attrs.has(n),setAttribute:(n,v)=>attrs.set(n,v),focus(){focused=this;}};
  const footer=element('footer');
  const document={head:element('head'),body:{hasAttribute:n=>research&&n==='data-nci-research',prepend(){}},visibilityState:'visible',referrer:'https://example.org/private?email=test@example.org',cookie:'',
    get activeElement(){return focused;},querySelector(s){return s==='main'?main:s==='.footer-bottom'?footer:s==='link[rel="canonical"]'?{href:'https://nciresearch.org'+path}:null;},
    querySelectorAll(){return [];},createTextNode:t=>t,createElement(tag){const e=element(tag);if(tag==='button')buttons.push(e);return e;},addEventListener(n,f){listeners[n]=f;}};
  const location={search,pathname:path,origin:'https://nciresearch.org',hostname:'nciresearch.org',href:'https://nciresearch.org'+path+'?email=test@example.org#secret',reload(){reloaded++;}};
  const window={innerHeight:800,addEventListener(n,f){winListeners[n]=f;},setInterval(f){intervals.push(f);}};
  vm.runInNewContext(source,{window,document,location,URL,URLSearchParams,Date:ClockDate,JSON,performance:{now:()=>now},localStorage:{getItem:k=>{if(storageFails)throw Error('blocked');return stored.get(k);},setItem:(k,v)=>{if(storageFails)throw Error('blocked');stored.set(k,v);}}});
  const events=()=>Array.from(window.dataLayer||[],x=>Array.from(x)).filter(x=>x[0]==='event');
  const click=(href,text,{inMain=true,excluded=false}={})=>listeners.click({target:{closest:()=>({getAttribute:()=>href,textContent:text,hasAttribute:()=>false,closest:s=>s==='main'?(inMain?main:null):(excluded?{}:null)})}});
  const advance=ms=>{now+=ms;wall+=ms;intervals.forEach(f=>f());};
  return {window,document,tags,buttons,events,click,advance,elapse:ms=>{wall+=ms;},setStored,listeners,winListeners,main,focused:()=>focused,reloads:()=>reloaded};
}
test('no third-party tag or event before affirmative consent',()=>{
  const a=setup();assert.equal(a.tags.length,0);a.click('mailto:donavan@nciresearch.org','Email');assert.equal(a.events().length,0);
  a.buttons.find(b=>b.textContent==='Decline analytics').click();assert.equal(a.tags.length,0);
});
test('opt-in loads one tag and one sanitized pageview, with ad measurement on and ad personalization off',()=>{
  const a=setup();a.buttons.find(b=>b.textContent==='Allow analytics').click();
  assert.equal(a.tags.length,1);assert.equal(a.events().length,1);assert.equal(a.events()[0][1],'page_view');
  assert.equal(a.events()[0][2].page_location,'https://nciresearch.org/archive-stadium-subsidies.html');
  assert.equal(a.events()[0][2].page_referrer,'https://example.org');
  const config=Array.from(a.window.dataLayer).find(x=>x[0]==='consent');
  assert.equal(config[2].ad_storage,'granted');assert.equal(config[2].ad_user_data,'granted');assert.equal(config[2].ad_personalization,'denied');
  a.buttons.find(b=>b.textContent==='Allow analytics').click();assert.equal(a.tags.length,1);
});
test('research engagement counts visible time once, excludes hidden time',()=>{
  const a=setup({choice:'allow'});a.advance(30000);a.document.visibilityState='hidden';a.listeners.visibilitychange();a.advance(90000);
  assert.equal(a.events().filter(x=>x[1]==='brief_engaged').length,0);
  a.document.visibilityState='visible';a.listeners.visibilitychange();a.advance(30000);a.advance(30000);
  assert.equal(a.events().filter(x=>x[1]==='brief_engaged').length,1);
});
test('scroll measures main content and never double counts engagement',()=>{
  const a=setup({choice:'allow'});a.main.getBoundingClientRect=()=>({height:2000,top:-800});
  a.winListeners.scroll();assert.equal(a.events().filter(x=>x[1]==='brief_engaged').length,1);
  a.advance(60000);a.advance(60000);assert.equal(a.events().filter(x=>x[1]==='brief_engaged').length,1);
});
test('non-research pages never emit research engagement',()=>{
  const a=setup({choice:'allow',research:false,path:'/contact.html'});a.advance(120000);
  assert.equal(a.events().filter(x=>x[1]==='brief_engaged').length,0);
});
test('intent is not a lead, LSG referrals and unrelated links are excluded',()=>{
  const a=setup({choice:'allow',path:'/contact.html'});
  a.click('/ledger-strategy-group.html','Contact LSG');a.click('/briefs.html','Browse research');a.click('https://example.org','Social');
  a.click('mailto:donavan@nciresearch.org?subject=briefing&body=private','Request an institutional briefing');
  a.click('mailto:donavan@nciresearch.org','Email NCI');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','briefing_request_click','email_click']);
  for (const role of ['info','research','partnerships','grants','media']) a.click('mailto:'+role+'@nciresearch.org','Email');
  a.click('mailto:other@nciresearch.org','Other');
  a.click('mailto:info@example.org','External');
  assert.equal(a.events().filter(x=>x[1]==='email_click').length,6);
  assert.ok(!JSON.stringify(a.events()).includes('private'));
});
test('phone taps count as contact intent only for the NCI number, after consent, without the number',()=>{
  const before=setup({path:'/contact.html'});before.click('tel:+19892723481','(989) 272-3481');
  assert.equal(before.events().length,0);
  const a=setup({choice:'allow',path:'/contact.html'});
  a.click('tel:+19892723481','(989) 272-3481');a.click('tel:+15555550100','Other');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','phone_click']);
  assert.ok(!JSON.stringify(a.events()).includes('9892723481'));
});
test('briefing links to the briefings and contact pages count, other contact links do not',()=>{
  const a=setup({choice:'allow',path:'/civic-governance-atlas.html'});
  a.click('/contact.html#public-leaders','Request a policy briefing');a.click('/briefings.html','Institutional briefings');
  a.click('/contact.html','Contact');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','briefing_info_click','briefing_info_click']);
});
test('withdrawal disables collection and requests reload',()=>{
  const a=setup({choice:'allow'});a.buttons.find(b=>b.textContent==='Decline analytics').click();a.click('mailto:donavan@nciresearch.org','Email');
  assert.equal(a.reloads(),1);assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.events().length,1);
});

test('open tab expires on interval without sending another event',()=>{
  const a=setup({choice:'allow',ttl:1000});
  a.advance(1000);a.advance(1000);a.click('mailto:donavan@nciresearch.org','Email');
  assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);
  assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
  assert.equal(a.reloads(),1);
});
test('expired preference blocks a click before timer executes',()=>{
  const a=setup({choice:'allow',ttl:1000});
  a.elapse(1000);a.click('mailto:donavan@nciresearch.org','Email');
  assert.equal(a.events().length,1);assert.equal(a.reloads(),1);
});
test('restored suspended page checks expiry immediately',()=>{
  const a=setup({choice:'allow',ttl:1000});
  a.elapse(1000);a.winListeners.pageshow();
  assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.reloads(),1);
});
test('visibility return catches cleared preference without storage event',()=>{
  const a=setup({choice:'allow'});
  a.document.visibilityState='hidden';a.listeners.visibilitychange();a.setStored('');
  a.document.visibilityState='visible';a.listeners.visibilitychange();
  assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.reloads(),1);
});
test('cross-tab decline disables tracking before reload completes',()=>{
  const a=setup({choice:'allow'});a.setStored('decline');
  a.winListeners.storage({key:'nci.analytics.v2'});a.click('mailto:donavan@nciresearch.org','Email');
  assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.events().length,1);assert.equal(a.reloads(),1);
});
test('renewed same-choice preference is honored without duplicate page view',()=>{
  const a=setup({choice:'allow',ttl:1000});
  a.elapse(500);a.setStored('allow',2000);a.winListeners.storage({key:'nci.analytics.v2'});
  a.advance(600);a.click('mailto:donavan@nciresearch.org','Email');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','email_click']);
  assert.equal(a.reloads(),0);
});
test('blocked storage requires fresh explicit consent and bounds page-only consent',()=>{
  const a=setup({storageFails:true});
  assert.equal(a.tags.length,0);
  a.buttons.find(b=>b.textContent==='Allow analytics').click();
  assert.equal(a.tags.length,1);assert.equal(a.events().length,1);
  a.elapse(180*86400000);a.winListeners.focus();
  assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.reloads(),1);
});
test('initial preference selection moves focus to main',()=>{
  const a=setup();
  a.buttons.find(b=>b.textContent==='Decline analytics').click();
  assert.equal(a.focused(),a.main);assert.equal(a.main.hasAttribute('tabindex'),true);
});
test('settings choice returns focus to the opening button without reload',()=>{
  const a=setup({choice:'decline'});
  const opener=a.buttons.find(b=>b.textContent==='Analytics settings');
  opener.focus();opener.click({currentTarget:opener});
  assert.equal(a.focused().textContent,'Allow analytics');
  a.buttons.find(b=>b.textContent==='Decline analytics').click();
  assert.equal(a.focused(),opener);assert.equal(a.reloads(),0);
});

const policyPDF='/buy-outcomes-not-technology-2026-12-27.pdf';
const policyWord='/buy-outcomes-not-technology-2026-12-27.docx';
const otherPDF='/beyond-the-alert-gunshot-detection-2026-12-27.pdf';
test('research document access requires opt-in',()=>{
  const a=setup({path:'/briefs.html',research:false});
  a.click(policyPDF,'PDF');assert.equal(a.events().length,0);
  a.buttons.find(b=>b.textContent==='Allow analytics').click();
  a.click(policyPDF,'PDF');assert.deepEqual(a.events().map(x=>x[1]),['page_view','research_document_click']);
});
test('key documents count once per study and send no file details',()=>{
  const a=setup({path:'/briefs.html',choice:'allow',research:false});
  a.click(policyPDF,'PDF');a.click(policyWord,'Word');a.click(policyPDF,'PDF');a.click(otherPDF,'PDF');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','research_document_click','research_document_click']);
  assert.deepEqual(Object.keys(a.events()[1][2]).sort(),['page_location','page_path','page_referrer']);
  assert.ok(!JSON.stringify(a.events()).includes('buy-outcomes-not-technology-2026'));
});
test('current college sports PDF and Word count once per study, not per format',()=>{
  const a=setup({path:'/briefs.html',choice:'allow',research:false});
  a.click('/federal-college-sports-michigan-s4668-2026-12-27-rev2.pdf','PDF');a.click('/federal-college-sports-michigan-s4668-2026-12-27-rev2.docx','Word');
  a.click('/NCI_Federal_College_Sports_Framework_2026-09-30.pdf','Historical PDF');
  a.click('/NCI_Federal_College_Sports_Framework_2026-12-10_Rev2.pdf','Institutional PDF');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','research_document_click']);
  assert.deepEqual(Object.keys(a.events()[1][2]).sort(),['page_location','page_path','page_referrer']);
  assert.ok(!JSON.stringify(a.events()).includes('federal-college-sports-michigan-s4668-2026')||JSON.stringify(a.events()).includes('NCI_Federal_College_Sports'));
});
test('document access excludes external, non-curated, query and other page links',()=>{
  const a=setup({path:'/briefs.html',choice:'allow',research:false});
  a.click('https://example.org'+policyPDF,'PDF');a.click('/private.pdf','PDF');
  a.click(policyPDF+'?email=private@example.org','PDF');a.click(policyPDF+'#section','PDF');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
  const b=setup({path:'/contact.html',choice:'allow',research:false});
  b.click(policyPDF,'PDF');assert.deepEqual(b.events().map(x=>x[1]),['page_view']);
});
test('expired and withdrawn consent block research document access',()=>{
  const a=setup({path:'/briefs.html',choice:'allow',ttl:1000,research:false});
  a.elapse(1000);a.click(policyPDF,'PDF');assert.equal(a.reloads(),1);
  assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
  const b=setup({path:'/briefs.html',choice:'allow',research:false});
  b.buttons.find(x=>x.textContent==='Decline analytics').click();
  b.click(policyPDF,'PDF');assert.deepEqual(b.events().map(x=>x[1]),['page_view']);
});

const currentEditions = [
  [
    "/buy-outcomes-not-technology-2026-12-27",
    "/buy-outcomes-not-technology.html"
  ],
  [
    "/surveillance-pricing-michigan-2026-12-28",
    "/surveillance-pricing-michigan.html"
  ],
  [
    "/federal-college-sports-michigan-s4668-2026-12-27-rev2",
    "/federal-college-sports-michigan-s4668.html"
  ],
  [
    "/youth-sports-gambling-exposure-michigan-2026-12-27",
    "/youth-sports-gambling-exposure-michigan.html"
  ],
  [
    "/beyond-the-alert-gunshot-detection-2026-12-27",
    "/beyond-the-alert-gunshot-detection.html"
  ],
  [
    "/miui-transition-first-month-2026-12-27",
    "/miui-transition-first-month.html"
  ],
  [
    "/brief-prediction-markets-risk-ownership-2027-01-01-corrected",
    "/brief-prediction-markets-risk-ownership.html"
  ]
];

for (const [stem,path] of currentEditions) {
  test('current edition on library and matching article: '+path,()=>{
    for (const sourcePath of ['/briefs.html',path]) {
      const a=setup({choice:'allow',path:sourcePath,research:sourcePath!=='/briefs.html'});
      a.click(stem+'.docx','Word');a.click(stem+'.pdf','PDF');
      const docs=a.events().filter(x=>x[1]==='research_document_click');
      assert.equal(docs.length,1);
      assert.deepEqual(Object.keys(docs[0][2]).sort(),['page_location','page_path','page_referrer']);
      assert.equal(docs[0][2].page_path,sourcePath);
      assert.ok(!JSON.stringify(docs).includes(stem));
    }
  });
  test('wrong article and missing research marker exclude '+path,()=>{
    const a=setup({choice:'allow',path:'/other.html'});
    a.click(stem+'.pdf','PDF');assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
    const b=setup({choice:'allow',path,research:false});
    b.click(stem+'.pdf','PDF');assert.deepEqual(b.events().map(x=>x[1]),['page_view']);
  });
}
test('library records distinct current works without file identifiers',()=>{
  const a=setup({choice:'allow',path:'/briefs.html',research:false});
  for(const [stem] of currentEditions){a.click(stem+'.pdf','PDF');a.click(stem+'.docx','Word');}
  assert.equal(a.events().filter(x=>x[1]==='research_document_click').length,7);
});
test('direct article document access excludes historical and hidden links and checks consent',()=>{
  const [stem,path]=currentEditions[0];
  const a=setup({choice:'allow',path});
  a.click(stem+'.pdf','PDF',{inMain:false});
  a.click(stem+'.pdf','PDF',{excluded:true});
  a.click(stem+'.pdf','Contact LSG');
  a.click(stem+'.pdf?secret=synthetic','PDF');
  a.click(stem+'.pdf#section','PDF');
  a.click('https://example.org'+stem+'.pdf','PDF');
  a.click('/buy-outcomes-not-technology-2026-11-17.pdf','Historical PDF');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
  const b=setup({path});b.click(stem+'.pdf','PDF');assert.equal(b.events().length,0);
  const c=setup({choice:'allow',path,ttl:1000});
  c.elapse(1000);c.click(stem+'.pdf','PDF');assert.deepEqual(c.events().map(x=>x[1]),['page_view']);
  const d=setup({choice:'allow',path});d.buttons.find(x=>x.textContent==='Decline analytics').click();
  d.click(stem+'.pdf','PDF');assert.deepEqual(d.events().map(x=>x[1]),['page_view']);
});
test('retired December and November pairs stay excluded on each article and in the library',()=>{
  for(const [oldStem,article] of [
    ['/federal-college-sports-michigan-s4668-2026-12-10','/federal-college-sports-michigan-s4668.html'],
    ['/youth-sports-gambling-exposure-michigan-2026-11-17','/youth-sports-gambling-exposure-michigan.html'],
    ['/surveillance-pricing-michigan-2026-11-18','/surveillance-pricing-michigan.html'],
    ['/surveillance-pricing-michigan-2026-12-27','/surveillance-pricing-michigan.html'],
    ['/buy-outcomes-not-technology-2026-12-13','/buy-outcomes-not-technology.html'],
    ['/buy-outcomes-not-technology-2026-12-20','/buy-outcomes-not-technology.html'],
  ]){
    for(const path of ['/briefs.html',article]){
      const a=setup({choice:'allow',path,research:path===article});
      a.click(oldStem+'.pdf','Historical PDF');
      a.click(oldStem+'.docx','Historical Word');
      assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
    }
  }
});

test('newsletter requests are intent only and opt-outs send no event',()=>{
  const a=setup({choice:'allow',path:'/briefs.html'});
  a.click('mailto:info@nciresearch.org?subject=Unsubscribe%20from%20NCI%20updates','Unsubscribe');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view']);
  a.click('mailto:info@nciresearch.org?subject=Subscribe%20to%20NCI%20updates&body=private','Request updates by email');
  assert.deepEqual(a.events().map(x=>x[1]),['page_view','newsletter_intent_click']);
  assert.ok(!JSON.stringify(a.events()).includes('private'));
});

test('ad click ID is sent only after Allow, only on the page view, and nothing else from the address',()=>{
  const search='?gclid=EAIaIQobChMI_test-123&email=test@example.org&utm_term=private';
  const a=setup({search});assert.equal(a.events().length,0);assert.equal(a.tags.length,0);
  a.buttons.find(b=>b.textContent==='Allow analytics').click();
  const page='https://nciresearch.org/archive-stadium-subsidies.html';
  assert.equal(a.events()[0][2].page_location,page+'?gclid=EAIaIQobChMI_test-123');
  a.click('mailto:info@nciresearch.org','Email');
  assert.equal(a.events()[1][1],'email_click');assert.equal(a.events()[1][2].page_location,page);
  assert.ok(!JSON.stringify(Array.from(a.window.dataLayer,x=>Array.from(x))).includes('example.org&'));
});
test('a malformed click ID is dropped',()=>{
  const a=setup({choice:'allow',search:'?gclid=test@example.org'});
  assert.equal(a.events()[0][2].page_location,'https://nciresearch.org/archive-stadium-subsidies.html');
});
