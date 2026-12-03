// User acceptance test: realistic phone journeys against the site; screenshots + usability checks.
// Usage: URL=https://apurion.com node uat/uat.js   (OUT=dir for screenshots)
const {chromium}=require(process.env.PW||'playwright');
const fs=require('fs');const URL=process.env.URL||'https://apurion.com';const OUT=process.env.OUT||'uat-out';fs.mkdirSync(OUT,{recursive:true});
const REPORT=[];const log=(...a)=>{const s=a.join(' ');console.log(s);REPORT.push(s)};
const IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
async function audit(p,tag){
  const r=await p.evaluate(()=>{const out={overflow:[],small:[],tiny:[]};const W=innerWidth;
    if(document.documentElement.scrollWidth>W+1)out.overflow.push('page '+document.documentElement.scrollWidth);
    const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<W};
    const lab=e=>(e.innerText||e.value||e.getAttribute('aria-label')||e.id||e.className||e.tagName).toString().trim().slice(0,30);
    document.querySelectorAll('button,a,select,input:not([type=hidden]),[role=button]').forEach(e=>{if(!vis(e))return;const r=e.getBoundingClientRect();
      if(e.closest('.leaflet-control-attribution'))return;
      if(e.type==='range'){if(r.height<20)out.small.push(lab(e)+' '+Math.round(r.width)+'x'+Math.round(r.height));return}
      if(r.height<32||r.width<32)out.small.push(lab(e)+' '+Math.round(r.width)+'x'+Math.round(r.height));
      if(r.right>W+1)out.overflow.push(lab(e))});
    document.querySelectorAll('body *').forEach(e=>{if(!e.childNodes.length||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;if(!vis(e))return;
      if(e.closest('.leaflet-control-attribution'))return;
      const f=parseFloat(getComputedStyle(e).fontSize);if(f<11.5)out.tiny.push(e.textContent.trim().slice(0,30)+' '+f+'px')});
    out.small=[...new Set(out.small)].slice(0,12);out.tiny=[...new Set(out.tiny)].slice(0,10);return out});
  log(`  [${tag}] overflow:${JSON.stringify(r.overflow)} small-tap:${JSON.stringify(r.small)} tiny-text:${JSON.stringify(r.tiny)}`);
}
async function shot(p,name){await p.screenshot({path:`${OUT}/${name}.png`});
  if(process.env.PRINT){const j=await p.screenshot({type:'jpeg',quality:45,scale:'css'});console.log('IMG '+name+' '+j.toString('base64'))}
  await audit(p,name)}
async function newPhone(b,opts={}){const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,hasTouch:true,isMobile:true,userAgent:IPHONE,locale:'de-CH',
  geolocation:opts.geo,permissions:opts.geo?['geolocation']:[],colorScheme:opts.dark?'dark':'light'});
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,160))});
  if(process.env.STUB)await p.route('**/*',r=>{const u=r.request().url();
    if(u.includes('leaflet.js'))return r.fulfill({body:fs.readFileSync(process.env.STUB,'utf8'),contentType:'application/javascript'});
    if(u.startsWith('http://localhost'))return r.continue();return r.fulfill({body:''})});
  return {ctx,p,errs}}
const txt=(p,sel)=>p.evaluate(s=>{const e=document.querySelector(s);return e?e.innerText.replace(/\s+/g,' ').trim():null},sel);
const T=ms=>new Promise(r=>setTimeout(r,ms));
async function swipeAll(p,pattern){for(let i=0;i<12;i++){if(!await p.$('[data-act=like]'))break;await p.click(pattern(i)?'[data-act=like]':'[data-act=skip]');await T(350)}}

(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 // ---------- J1: young couple, first apartment, works in Zürich, train ----------
 {log('J1 couple, apartment, Zürich by train');const {ctx,p,errs}=await newPhone(b);const t0=Date.now();
  await p.goto(URL,{waitUntil:'networkidle'});log('  load ms',Date.now()-t0);await T(800);await shot(p,'j1_00_welcome');
  if(!await p.$('[data-h=start]'))log('  !! no welcome screen');await p.click('[data-h=start]');await T(400);await shot(p,'j1_01_start');
  await p.click('[data-act=next]');await T(300);await shot(p,'j1_02_money');
  log('  money card:',await txt(p,'#gCard'));
  await p.click('[data-act=next]');await T(300);await shot(p,'j1_03_where');
  await p.click('[data-act=next]');await T(1500);await shot(p,'j1_04_swipe');
  log('  first card:',(await txt(p,'#gCard')||'').slice(0,300));
  await swipeAll(p,i=>i%3!==1);await T(800);await shot(p,'j1_05_matches');
  log('  matches top:',(await txt(p,'#rankWhy')||'')+' | '+((await txt(p,'#rankUp'))||'').slice(0,300));
  const li=await p.$('#rankUp li[data-b]');if(li){await li.click();await T(800);await shot(p,'j1_06_detail');log('  detail:',(await txt(p,'#detail')||'').slice(0,400))}
  if(await p.$('#sheetX:visible'))await p.click('#sheetX');
  await p.click('#tabbar [data-tab=map]').catch(()=>log('  !! no map tab'));await T(1500);await shot(p,'j1_07_map');
  await p.click('#tabbar [data-tab=me]').catch(()=>{});await T(500);await shot(p,'j1_08_me');
  log('  errors',JSON.stringify(errs));await ctx.close()}
 // ---------- J2: family, house, works in Baden by car, parents in Langnau ----------
 {log('J2 family, house, Baden by car, parents nearby');const {ctx,p,errs}=await newPhone(b,{dark:true});
  await p.goto(URL,{waitUntil:'networkidle'});await T(800);await p.click('[data-h=start]');await T(300);
  await p.click("[data-act=addK]").catch(()=>log('  !! no add child'));await p.click("[data-act=type][data-v=efh]").catch(()=>log('  !! no house chip'));
  await shot(p,'j2_01_who');await p.click('[data-act=next]');await T(300);
  await p.fill('#gEq','400000').catch(()=>{});await p.evaluate(()=>{const e=document.getElementById('gEq');e.value=400000;e.dispatchEvent(new Event('input',{bubbles:true}))});
  await shot(p,'j2_02_money');log('  money:',await txt(p,'#gCard'));
  await p.click('[data-act=next]');await T(300);
  await p.click("[data-act=work][data-v=addr]").catch(()=>log('  !! no work addr chip'));await T(300);
  await p.fill('#gWq','Baden');await T(2500);await shot(p,'j2_03_search');
  const sug=await p.$('#gWs button, #gWs [data-i], #gWs div');if(sug){await sug.click();await T(400)}else log('  !! no address suggestion for Baden');
  await p.click("[data-act=wmode][data-v=car]").catch(()=>{});
  await p.fill('#gNq','Langnau am Albis');await T(2500);const s2=await p.$('#gNs button, #gNs [data-i], #gNs div');if(s2){await s2.click();await T(400)}else log('  !! no suggestion parents');
  await shot(p,'j2_04_where');log('  where:',await txt(p,'#gCard'));
  await p.click('[data-act=next]');const tw=Date.now();await p.waitForSelector('[data-act=like]',{timeout:45000}).catch(()=>log('  !! no cards after 45 s'));log('  car check took ms',Date.now()-tw);await T(500);await shot(p,'j2_05_swipe');log('  card:',(await txt(p,'#gCard')||'').slice(0,300));
  await swipeAll(p,i=>i%2===0);await T(800);await shot(p,'j2_06_matches');
  log('  matches:',((await txt(p,'#rankWhy'))||'')+' | '+((await txt(p,'#rankUp'))||'').slice(0,300));
  log('  errors',JSON.stringify(errs));await ctx.close()}
 // ---------- J3: Aargau visitor (located in Aarau) ----------
 {log('J3 Aargau visitor');const {ctx,p,errs}=await newPhone(b,{geo:{latitude:47.3925,longitude:8.0444}});
  await p.goto(URL,{waitUntil:'networkidle'});await T(800);await p.click('[data-h=start]');await T(300);
  for(const _ of [1,2,3])await p.click('[data-act=next]');await T(1500);await swipeAll(p,()=>true);await T(500);
  await p.click('#tabbar [data-tab=map]').catch(()=>{});await T(1200);
  await p.click('#locBtn').catch(()=>log('  !! no locate button'));await T(2000);await shot(p,'j3_01_located');
  log('  locate msg:',await txt(p,'#locMsg'));
  const pt=await p.evaluate(()=>{if(typeof agLayer==='undefined'||!agLayer||!map.latLngToContainerPoint)return null;map.setView([47.3925,8.0444],11);const c=map.latLngToContainerPoint([47.3925,8.0444]),r=document.getElementById('map').getBoundingClientRect();return[c.x+r.left,c.y+r.top]});
  await T(1200);if(pt){if(await p.$('.leaflet-popup-content'))log('  popup already open after locate');await p.mouse.click(pt[0],pt[1]);await T(800);await shot(p,'j3_02_popup');log('  popup:',await txt(p,'.leaflet-popup-content'))}else log('  !! Aargau layer missing');
  log('  errors',JSON.stringify(errs));await ctx.close()}
 // ---------- J4: returning user ----------
 {log('J4 returning user');const {ctx,p,errs}=await newPhone(b);
  await p.goto(URL,{waitUntil:'networkidle'});await T(600);await p.click('[data-h=start]');await T(300);for(const _ of [1,2,3])await p.click('[data-act=next]');await T(1500);await swipeAll(p,()=>true);await T(500);
  await p.reload({waitUntil:'networkidle'});await T(1200);await shot(p,'j4_01_return');log('  after reload:',(await txt(p,'#home')||'').slice(0,250));
  await p.click('[data-h=show]').catch(()=>log('  !! no best-match card'));await T(800);await shot(p,'j4_02_best');
  await p.click('#tabbar [data-tab=home]');await T(600);await p.click('[data-h=ag]').catch(()=>log('  !! no Aargau news'));await T(1200);await shot(p,'j4_03_ag');
  log('  errors',JSON.stringify(errs));await ctx.close()}
 // ---------- J5: desktop expert ----------
 {log('J5 desktop expert');const ctx=await b.newContext({viewport:{width:1366,height:900}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.goto(URL,{waitUntil:'networkidle'});await T(800);await p.screenshot({path:`${OUT}/j5_01_desktop.png`,fullPage:false});
  await p.click('[data-h=explore]').catch(()=>log('  !! no explore link'));await T(400);
  await p.click('[data-act=expert]').catch(()=>log('  !! no expert link on start'));await T(600);await p.screenshot({path:`${OUT}/j5_02_expert.png`});
  await p.selectOption('#layer','price').catch(()=>{});await p.selectOption('#metric','price').catch(()=>{});await T(800);await p.screenshot({path:`${OUT}/j5_03_price.png`});if(process.env.PRINT){const j=await p.screenshot({type:'jpeg',quality:45,scale:'css'});console.log('IMG j5_03_price '+j.toString('base64'))}
  log('  errors',JSON.stringify(errs));await ctx.close()}
 fs.writeFileSync(`${OUT}/report.txt`,REPORT.join('\n'));await b.close()})();
