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
  for(const [path,goal] of [['live','afford'],['live','rent'],['inv','ret'],['inv','growth'],['inv','ryield']]){const n=`${name} ${path}/${goal}: `,p=await open(w,h);
    ok(await inView(p,`#intro [data-ip=${path}]`),n+'Einstieg ohne Scrollen sichtbar');
    await p.click(`#intro [data-ip=${path}]`);await T(p);ok(await hash(p)==='#suche/1'&&await p.$('.st.on#st1'),n+'Schritt 1 aktiv');
    await p.click(`#fopt [data-f=${goal}]`);await T(p);ok(await hash(p)==='#suche/2'&&await p.$('.st.on#st2'),n+'Schritt 2 aktiv');
    await p.click('#next');await T(p);ok(await hash(p)==='#suche/3'&&await p.$('.st.on#st3'),n+'Schritt 3 aktiv');
    const id=goal==='rent'?'#rmx':'#eq',v=goal==='rent'?'2600':'300000';await p.fill(id,v);await T(p);
    const shown=parseInt(await p.textContent('#show'));
    /* zurück bis Schritt 1 und wieder vor: Eingaben bleiben */
    await p.click('#st1');await T(p);await p.click('#st3');await T(p);ok((await p.inputValue(id)).replace(/\D/g,'')===v,n+'Eingabe bleibt nach Zurück');
    await p.click('#show');await T(p,700);const c=await count(p);ok(await hash(p)==='#liste'&&c>0&&c===shown,n+`Liste zeigt ${c} wie angekündigt ${shown}`);
    ok(await p.$eval('#lres .row .rn',(e)=>e.getBoundingClientRect().bottom<document.getElementById('tabbar').getBoundingClientRect().top),n+'erste Gemeinde ohne Scrollen sichtbar');
    ok(await p.$$eval('#lres .list .why',a=>a.length&&a.every(e=>e.textContent.includes('✓'))),n+'jede Gemeinde mit Grund');
    if(path==='inv')ok(await p.$$eval('#lres .list .row',a=>a.every(r=>r.querySelectorAll('.ifx>div').length===2)),n+'Mietrendite und Wertsteigerung getrennt');
    const map=()=>p.$eval('#lmapd',e=>e.offsetParent!==null);
    if(w<900){ok(!(await map()),n+'zuerst die Liste');await p.click('#lvt [data-v=map]');ok(await map(),n+'Karte umschaltbar');await p.click('#lvt [data-v=list]')}else ok(await map(),n+'Karte neben der Liste');
    if(c>1){const hs=await p.$$('#lres .heart');await hs[0].click();await hs[1].click();await T(p);await p.click('#tofav');await T(p);ok(await hash(p)==='#favoriten'&&(await p.$$('.cmpx thead .fopen')).length===2,n+'zwei Favoriten verglichen')}
    ok(await wide(p)<=0,n+'nichts ragt seitlich heraus');ok(!p.errs.length,n+'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}}
/* Kriterien wirken bis in die Liste; Wechsel des Wegs und Fortsetzen */
{const p=await open(390,844);await p.click('#intro [data-ip=live]');await T(p);await p.click('#fopt [data-f=afford]');await T(p);
  await p.click('#view .seg[data-k=type] [data-v=efh]');await T(p);await p.click('#fcrit [data-f=tax]');await p.click('#next');await T(p);await p.fill('#eq','600000');await p.fill('#inc','300000');await p.click('#show');await T(p,700);
  ok(await p.evaluate(()=>S.q.type==='efh'&&S.q.focus==='tax'&&S.sort==='tax'),'Haus und tiefe Steuern kommen in der Liste an');
  await p.click('#tabbar [data-h=markt]');await p.waitForSelector('.rsrc');ok(/Stand/.test(await p.textContent('.rsrc'))&&await p.$('#tabbar [data-h=markt][aria-current]'),'Markt direkt erreichbar, mit Quelle und Stand');
  await p.click('#tabbar [data-h=""]');await T(p);await p.click('#icon');await T(p,600);ok(await hash(p)==='#liste','Startseite führt zurück zu den Gemeinden');
  await p.evaluate(()=>sessionStorage.clear());await p.goto(URL+'?x');await p.waitForSelector('#res');await p.click('#res');await T(p,600);ok(await hash(p)==='#liste'&&await p.evaluate(()=>S.q.type==='efh'),'letzte Suche fortsetzen');
  ok(!p.errs.length,'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}
/* Sortierung passt nach Wechsel Wohnung → Haus (Befund Claude Luca 27.12.2026) */
for(const so of ['m2','rent','ret']){const p=await open(390,844);await p.click('#intro [data-ip=live]');await T(p);await p.click('#fopt [data-f=afford]');await T(p);await p.click('#next');await T(p);await p.fill('#eq','300000');await p.click('#show');await T(p,700);
  await p.selectOption('#sort',so);await T(p);await p.click('#st2');await T(p);await p.click('#view .seg[data-k=type] [data-v=efh]');await T(p);await p.click('#next');await T(p);await p.click('#show');await T(p,700);
  const st=await p.evaluate(()=>({t:S.q.type,s:S.sort,v:document.getElementById('sort')&&document.getElementById('sort').value}));ok(st.t==='efh'&&st.s==='price'&&st.v==='price',`Sortierung ${so} → Haus: ${st.s}/${st.v}`);
  ok(!p.errs.length,'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}
/* «Letzte Suche fortsetzen» mit gespeicherter ungültiger Sortierung (Haus + Preis pro m², Befund Claude Luca 27.12.2026 06:54) */
{const p=await open(390,844);await p.click('#intro [data-ip=live]');await T(p);await p.click('#fopt [data-f=afford]');await T(p);await p.click('#view .seg[data-k=type] [data-v=efh]');await T(p);await p.click('#next');await T(p);await p.fill('#eq','300000');await p.click('#show');await T(p,700);
  const had=await p.evaluate(()=>{const l=JSON.parse(localStorage.getItem('apurion.demo.last'));if(!l||!l.q||l.q.type!=='efh')return false;l.sort='m2';localStorage.setItem('apurion.demo.last',JSON.stringify(l));sessionStorage.clear();return true});
  await p.goto(URL+'?alt');await p.waitForSelector('#res');await p.click('#res');await T(p,700);
  const st=await p.evaluate(()=>({t:S.q.type,s:S.sort,v:document.getElementById('sort')&&document.getElementById('sort').value}));ok(had&&st.t==='efh'&&st.s==='price'&&st.v==='price',`alte Suche Haus/m2 fortsetzen: ${st.s}/${st.v}`);
  ok(!p.errs.length,'keine Seitenfehler '+p.errs.join('|'));await p.context().close()}
/* Alte Adressen, Sprachen, schmales Handy */
{const p=await open(390,844);for(const [a,z] of [['#ziel','#suche/1'],['#suche/3','#suche/1'],['#liste','#suche']]){await p.evaluate(h=>{location.hash=h},a);await T(p,500);ok(await hash(p)===z,`alte Adresse ${a} → ${z}`)}await p.context().close()}
for(const l of ['fr','it','en','es']){const p=await open(320,640,l);let w=await wide(p);await p.click('#intro [data-ip=inv]');await T(p);w=Math.max(w,await wide(p));await p.click('#fopt [data-f=ret]');await T(p);w=Math.max(w,await wide(p));await p.click('#next');await T(p);await p.fill('#eq','400000');await p.click('#show');await T(p,700);w=Math.max(w,await wide(p));
  const de=await p.evaluate(()=>['Kriterien','Mietrendite brutto','So liest du die Zahlen','Schätzung|Titel'].filter(k=>T(k)===k.split('|')[0]));ok(w<=0&&!de.length&&!p.errs.length,`${l} 320 px: passt (${w}) und ist übersetzt ${de}`);await p.context().close()}
console.log(res.join('\n'));const f=res.filter(x=>x.startsWith('FAIL')).length;console.log(res.length-f+'/'+res.length);await b.close();process.exit(f?1:0)})();
