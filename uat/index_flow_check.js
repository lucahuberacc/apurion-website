// Beide Wege vom Einstieg bis zum Ergebnis, Handy und Desktop, mit Rückweg und fünf Sprachen (Luca 27.12.2026).
// URL=http://localhost:8765/ node uat/index_flow_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
const res=[];const ok=(c,m)=>res.push((c?'OK   ':'FAIL ')+m);
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const open=async(w,h,lang='de')=>{const c=await b.newContext({viewport:{width:w,height:h},locale:'de-CH',reducedMotion:'reduce'});
  await c.addInitScript(l=>{try{localStorage.setItem('apurion.lang',l)}catch(e){}},lang);
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  const p=await c.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));await p.goto(URL);await p.waitForSelector('#intro [data-ip]');await p.waitForTimeout(500);return p};
const hash=p=>p.evaluate(()=>location.hash),T=(p,ms=350)=>p.waitForTimeout(ms),count=p=>p.$$eval('#lres .list .row',r=>r.length);
const wide=p=>p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
const inView=(p,s)=>p.$eval(s,(e,h)=>{const r=e.getBoundingClientRect(),t=document.getElementById('tabbar').getBoundingClientRect().top;return r.top>=0&&r.bottom<=t});
for(const [name,w,h] of [['Handy',390,844],['Desktop',1280,860]]){
  for(const [path,goal] of [['rent','rent'],['inv','ret'],['inv','growth'],['inv','ryield']]){const one=path==='rent';/* Eigenheim: kaufen_flow_check.js */const n=`${name} ${path}/${goal}: `,p=await open(w,h);
    ok(await inView(p,`#intro [data-ip=${path}]`),n+'Einstieg ohne Scrollen sichtbar');
    await p.click(`#intro [data-ip=${path}]`);await T(p);if(one)ok(await hash(p)==='#suche/2'&&await p.$('.st.on#st1')&&(await p.$$('.st')).length===2,n+'eine Seite mit allen Angaben');else{ok(await hash(p)==='#suche/1'&&await p.$('.st.on#st1'),n+'Schritt 1 aktiv');
    await p.click(`#fopt [data-f=${goal}]`);await T(p);ok(await hash(p)==='#suche/2'&&await p.$('.st.on#st2'),n+'Schritt 2 aktiv');
    await p.click('#next');await T(p);ok(await hash(p)==='#suche/3'&&await p.$('.st.on#st3'),n+'Schritt 3 aktiv')}
    const id=goal==='rent'?'#rmx':'#eq',v=goal==='rent'?'2600':'310000';ok(!!(await p.$(`.ksl[data-g=${id.slice(1)}] input[type=range]`)),n+'Betrag mit Regler');await p.fill(id,v);await T(p);
    const shown=parseInt(await p.textContent('#show'));
    /* zurück bis Schritt 1 und wieder vor: Eingaben bleiben */
    if(one){await p.click('#prev');await T(p);await p.click('#intro [data-ip=rent]')}else{await p.click('#st1');await T(p);await p.click('#st3')}await T(p);ok((await p.inputValue(id)).replace(/\D/g,'')===v,n+'Eingabe bleibt nach Zurück');
    await p.click('#show');await T(p,700);const c=await count(p);ok(await hash(p)==='#liste'&&c>0&&c===shown,n+`Liste zeigt ${c} wie angekündigt ${shown}`);
    ok(await p.$eval('#lres .row .rn',(e)=>e.getBoundingClientRect().bottom<document.getElementById('tabbar').getBoundingClientRect().top),n+'erste Gemeinde ohne Scrollen sichtbar');
    ok(await p.$$eval('#lres .list .why',a=>a.length&&a.every(e=>e.textContent.includes('✓'))),n+'jede Gemeinde mit Grund');
    if(path==='inv')ok(await p.$$eval('#lres .list .row',a=>a.every(r=>{const d=[...r.querySelectorAll('.ifx>div')],v=d.map(x=>+x.querySelector('b').textContent.replace(/[^\d.−-]/g,'').replace('−','-'));return d.length<3||new Set(d.map(x=>Math.round(x.offsetWidth))).size===1&&Math.abs(v[0]+v[1]-v[2])<.11/* gerundete Werte */&&d.every(x=>x.scrollWidth<=x.clientWidth+1)})&&a.some(r=>r.querySelectorAll('.ifx>div').length===3)),n+'Wachstum + Mietrendite = Bruttorendite, gleich gross');ok(!/bestes Drittel|mittleres|schwächstes/.test(await p.innerText('#lres')),n+'keine unklare Einordnung in Worten');
    const map=()=>p.$eval('#lmapd',e=>e.offsetParent!==null);
    if(w<900){ok(!(await map()),n+'zuerst die Liste');await p.click('#lvt [data-v=map]');ok(await map(),n+'Karte umschaltbar');await p.click('#lvt [data-v=list]')}else ok(await map(),n+'Karte neben der Liste');
    if(c>1){const hs=await p.$$('#lres .heart');await hs[0].click();await hs[1].click();await T(p);await p.click('#tofav');await T(p);ok(await hash(p)==='#favoriten'&&(await p.$$('.cmpx thead .fopen')).length===2,n+'zwei Favoriten verglichen')}
    ok(await wide(p)<=0,n+'nichts ragt seitlich heraus');ok(!p.errs.length,n+'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}}
/* Kriterien wirken bis in die Liste; Wechsel des Wegs und Fortsetzen */
{const p=await open(390,844);await p.evaluate(()=>localStorage.setItem('apurion.buy',JSON.stringify({eq:600000,inc:300000,type:'efh',max:45,calc:1})));await p.click('#intro [data-ip=buy]');await T(p);await p.evaluate(()=>{location.hash='kaufen/2'});await T(p);await p.click('.kfi>summary');
  for(const k of ['tax','price','price'])await p.click(`[data-do="pri:${k}"]`);await T(p);await p.click('[data-do=all]');await T(p,700);
  ok(await p.evaluate(()=>S.q.type==='efh'&&S.q.focus==='tax'&&S.sort==='tax'),'Haus und tiefe Steuern kommen in der Liste an');
  await p.click('#tabbar [data-h=markt]');await p.waitForSelector('.rsrc');ok(/Stand/.test(await p.textContent('.rsrc'))&&await p.$('#tabbar [data-h=markt][aria-current]'),'Markt direkt erreichbar, mit Quelle und Stand');
  await p.click('#tabbar [data-h=""]');await T(p);ok(!(await p.$('#icon')),'Eigenheim: kein zweiter Einstieg neben der Kachel');await p.click('#intro [data-ip=rent]');await T(p);await p.click('#show');await T(p,600);await p.click('#tabbar [data-h=""]');await T(p);await p.click('#icon');await T(p,600);ok(await hash(p)==='#liste','Startseite führt zurück zu den Gemeinden');
  await p.evaluate(()=>sessionStorage.clear());await p.goto(URL+'?x');await p.waitForSelector('#res');await p.click('#res');await T(p,600);ok(await hash(p)==='#liste'&&await p.evaluate(()=>S.q.focus==='rent'),'letzte Suche fortsetzen');
  ok(!p.errs.length,'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}
/* Alte Adressen, Sprachen, schmales Handy */
{const p=await open(390,844);for(const [a,z] of [['#ziel',''],['#suche/3',''],['#liste','']]){await p.evaluate(h=>{location.hash=h},a);await T(p,500);ok((await hash(p)).replace('#','')===z,`alte Adresse ${a} → ${z}`)}await p.context().close()}
for(const l of ['fr','it','en','es']){const p=await open(320,640,l);let w=await wide(p);await p.click('#intro [data-ip=inv]');await T(p);w=Math.max(w,await wide(p));await p.click('#fopt [data-f=ret]');await T(p);w=Math.max(w,await wide(p));await p.click('#next');await T(p);await p.fill('#eq','400000');await p.click('#show');await T(p,700);w=Math.max(w,await wide(p));
  const de=await p.evaluate(()=>['Kriterien','Mietrendite brutto','So liest du die Zahlen','Schätzung|Titel'].filter(k=>T(k)===k.split('|')[0]));ok(w<=0&&!de.length&&!p.errs.length,`${l} 320 px: passt (${w}) und ist übersetzt ${de}`);await p.context().close()}
console.log(res.join('\n'));const f=res.filter(x=>x.startsWith('FAIL')).length;console.log(res.length-f+'/'+res.length);await b.close();process.exit(f?1:0)})();
