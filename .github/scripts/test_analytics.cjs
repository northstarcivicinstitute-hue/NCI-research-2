const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.env.NCI_ANALYTICS_SOURCE || 'nci-tracking.js','utf8');
function setup({choice='',path='/archive-stadium-subsidies.html',research=true}={}) {
  let now=0, reloaded=0;
  const listeners={}, winListeners={}, tags=[], buttons=[], intervals=[], stored=new Map();
  if(choice) stored.set('nci.analytics.v1',JSON.stringify({choice,until:Date.now()+100000}));
  function element(tag) {
    return {tag,children:[],hidden:false,style:{},setAttribute(){},appendChild(x){this.children.push(x);if(tag==='head')tags.push(x);},addEventListener(n,f){this[n]=f;},focus(){},scrollIntoView(){}};
  }
  const main={parentNode:{insertBefore(){}},getBoundingClientRect(){return {height:2000,top:0};}};
  const document={head:element('head'),body:{hasAttribute:n=>research&&n==='data-nci-research',prepend(){}},visibilityState:'visible',referrer:'https://example.org/private?email=test@example.org',cookie:'',
    querySelector(s){return s==='main'?main:s==='link[rel="canonical"]'?{href:'https://nciresearch.org'+path}:null;},
    querySelectorAll(){return [];},createTextNode:t=>t,createElement(tag){const e=element(tag);if(tag==='button')buttons.push(e);return e;},addEventListener(n,f){listeners[n]=f;}};
  const location={pathname:path,origin:'https://nciresearch.org',hostname:'nciresearch.org',href:'https://nciresearch.org'+path+'?email=test@example.org#secret',reload(){reloaded++;}};
  const window={innerHeight:800,addEventListener(n,f){winListeners[n]=f;},setInterval(f){intervals.push(f);}};
  vm.runInNewContext(source,{window,document,location,URL,Date,JSON,performance:{now:()=>now},localStorage:{getItem:k=>stored.get(k),setItem:(k,v)=>stored.set(k,v)}});
  const events=()=>Array.from(window.dataLayer||[],x=>Array.from(x)).filter(x=>x[0]==='event');
  const click=(href,text)=>listeners.click({target:{closest:()=>({getAttribute:()=>href,textContent:text,hasAttribute:()=>false,closest:()=>null})}});
  const advance=ms=>{now+=ms;intervals.forEach(f=>f());};
  return {window,document,tags,buttons,events,click,advance,listeners,winListeners,main,reloads:()=>reloaded};
}
test('no third-party tag or event before affirmative consent',()=>{
  const a=setup();assert.equal(a.tags.length,0);a.click('mailto:donavan@nciresearch.org','Email');assert.equal(a.events().length,0);
  a.buttons.find(b=>b.textContent==='Decline analytics').click();assert.equal(a.tags.length,0);
});
test('opt-in loads one tag and one sanitized pageview with ad consent denied',()=>{
  const a=setup();a.buttons.find(b=>b.textContent==='Allow analytics').click();
  assert.equal(a.tags.length,1);assert.equal(a.events().length,1);assert.equal(a.events()[0][1],'page_view');
  assert.equal(a.events()[0][2].page_location,'https://nciresearch.org/archive-stadium-subsidies.html');
  assert.equal(a.events()[0][2].page_referrer,'https://example.org');
  const config=Array.from(a.window.dataLayer).find(x=>x[0]==='consent');
  assert.equal(config[2].ad_storage,'denied');assert.equal(config[2].ad_user_data,'denied');assert.equal(config[2].ad_personalization,'denied');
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
  assert.ok(!JSON.stringify(a.events()).includes('private'));
});
test('withdrawal disables collection and requests reload',()=>{
  const a=setup({choice:'allow'});a.buttons.find(b=>b.textContent==='Decline analytics').click();a.click('mailto:donavan@nciresearch.org','Email');
  assert.equal(a.reloads(),1);assert.equal(a.window['ga-disable-G-TNP9QNW082'],true);assert.equal(a.events().length,1);
});
