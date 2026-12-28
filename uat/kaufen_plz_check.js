// PLZ und Ortschaften im Feld «Reisezeit zu» (Luca 21.12.2026): PLZ ab der ersten Ziffer mit Ort, nicht vorhandene PLZ (8000) zeigt die nächsten,
// Ortschaft ohne eigene Gemeinde (Hirzel) wird ergänzt und führt zur Gemeinde (Horgen). Lokal aus data/plz.json, ohne die amtliche Suche (blockiert).
// URL=http://localhost:8765/ node uat/kaufen_plz_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});await c.route(/api3\.geo\.admin/,r=>r.abort());
await c.addInitScript(()=>{try{localStorage.setItem('apurion.lang','de')}catch(e){}});
const p=await c.newPage(),errs=[];p.on('pageerror',e=>errs.push(e.message));await p.goto(URL+'?y#filter');await p.waitForSelector('[data-dq]');
const typ=async v=>{await p.focus('[data-dq]');await p.fill('[data-dq]','');await p.type('[data-dq]',v,{delay:20});await p.waitForTimeout(600);
  return p.$$eval('.kds button',e=>e.map(x=>({t:x.textContent.trim(),db:x.dataset.db||'',da:x.dataset.da||''})))};
let L=await typ('8');ok(L.length>0&&L.every(x=>/^8\d{3} /.test(x.t)),'«8» zeigt PLZ mit Ort: '+JSON.stringify(L));
L=await typ('8000');ok(L.length>0&&L[0].t.startsWith('8001 Zürich'),'«8000» zeigt die nächste PLZ: '+JSON.stringify(L));
L=await typ('8304');ok(L.length===1&&L[0].t==='8304 Wallisellen'&&L[0].db==='69','«8304» = Wallisellen: '+JSON.stringify(L));
L=await typ('Hirz');ok(L.some(x=>x.t.startsWith('8816 Hirzel')&&x.db==='295'),'«Hirz» ergänzt Hirzel (Horgen): '+JSON.stringify(L));
L=await typ('Wint');ok(L[0]&&L[0].t.startsWith('Winterthur')&&L.filter(x=>/^Winterthur/.test(x.t)).length===1,'«Wint»: Gemeinde Winterthur zuerst, nicht doppelt: '+JSON.stringify(L));
/* Befund Prüflauf 28.12.2026: nur Orte mit Reisezeiten; weit weg = Hinweis, der beim Verlassen des Felds stehen bleibt */
const reach=await p.evaluate(()=>cIx().then(()=>PLZ.filter(x=>CIX.d[x.b]||DFIX[x.b]).map(x=>x.b)));const R=new Set(reach);
for(const v of ['8','80','84','5','62','Wint','Hirz','Ba']){L=await typ(v);ok(L.length>0&&L.every(x=>!x.db||R.has(x.db)||!/^\d{4} /.test(x.t)),'«'+v+'» nur Orte mit Reisezeiten: '+JSON.stringify(L.filter(x=>x.db&&!R.has(x.db))))}
for(const v of ['8200','1003','5000','8280','9999']){await typ(v);const t=await p.$$eval('.kds > *',e=>e.map(x=>x.textContent.trim()));
  ok(t.length===1&&t[0]==='Zu weit von Zürich entfernt','«'+v+'» zeigt «Zu weit»: '+JSON.stringify(t))}
await typ('8200');await p.evaluate(()=>document.activeElement&&document.activeElement.blur());await p.waitForTimeout(600);
{const t=await p.$$eval('.kds p',e=>e.map(x=>x.textContent)),v=await p.inputValue('[data-dq]');
 ok(t.length===1&&t[0]==='Keine Reisezeiten für 8200. Es gilt weiter '+v+'.'&&v.length>0,'nach dem Verlassen: Hinweis passt zum alten Ziel im Feld: '+JSON.stringify([t,v]))}
/* «Kloten»: Gemeinde vor dem Flughafen; «Zürich» und «Flughafen»: feste Ziele bleiben vorne (Prüflauf 28.12.2026) */
L=await typ('Kloten');ok(L[0]&&L[0].t.startsWith('Kloten')&&L.some(x=>/Flughafen/.test(x.t)),'«Kloten»: Gemeinde zuerst, Flughafen danach: '+JSON.stringify(L.map(x=>x.t)));
L=await typ('Flughafen');ok(L[0]&&/Flughafen/.test(L[0].t),'«Flughafen»: Flughafen zuerst: '+JSON.stringify(L.map(x=>x.t)));
L=await typ('Zürich');ok(L[0]&&/Zürich HB/.test(L[0].t),'«Zürich»: Zürich HB zuerst: '+JSON.stringify(L.map(x=>x.t)));
await typ('8816');await p.click('.kds button[data-db="295"]');await p.waitForTimeout(1200);
ok(await p.inputValue('[data-dq]')==='8816 Hirzel','Auswahl steht im Feld');
ok(await p.evaluate(()=>JSON.parse(localStorage.getItem('apurion.buy')||'{}').dest)==='g295','Ziel = Gemeinde Horgen');
ok(!errs.length,'keine Skriptfehler: '+errs.join(' | '));
/* Prüflauf 28.12.2026 zu #227: nur «zu weit» wird umformuliert; andere Hinweise bleiben nach dem Verlassen stehen */
{const blur=async()=>{await p.evaluate(()=>document.activeElement&&document.activeElement.blur());await p.waitForTimeout(600)},kds=(i)=>p.$$eval('.kdf[data-i="'+i+'"] .kds p',e=>e.map(x=>x.textContent));
 const pick=async(i,v,txt)=>{const f='.kdf[data-i="'+i+'"] [data-dq]';await p.focus(f);await p.fill(f,'');await p.type(f,v,{delay:20});await p.waitForTimeout(600);await p.click('.kdf[data-i="'+i+'"] .kds button:has-text("'+txt+'")');await p.waitForTimeout(900)};
 await pick(0,'Winterth','Winterthur');ok(await p.inputValue('.kdf[data-i="0"] [data-dq]')==='Winterthur','erster Ort Winterthur');
 await p.click('.kdp');await p.waitForTimeout(300);await pick(1,'Uster','Uster');ok(await p.inputValue('.kdf[data-i="1"] [data-dq]')==='Uster','zweiter Ort Uster');
 await pick(1,'Winterth','Winterthur');ok((await kds(1)).includes('Ort schon gewählt'),'Winterthur doppelt: «Ort schon gewählt»');
 await blur();{const t=await kds(1);ok(t.length===1&&t[0]==='Ort schon gewählt','«Ort schon gewählt» bleibt nach dem Verlassen: '+JSON.stringify(t))}}
{const c2=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});await c2.route(/api3\.geo\.admin/,r=>r.abort());
 await c2.route(/\/data\/commute\/\d+\.json/,r=>r.abort());await c2.addInitScript(()=>{try{localStorage.setItem('apurion.lang','de')}catch(e){}});
 const q=await c2.newPage();await q.goto(URL+'?y#filter');await q.waitForSelector('[data-dq]');await q.focus('[data-dq]');await q.fill('[data-dq]','');await q.type('[data-dq]','Uster',{delay:20});await q.waitForTimeout(600);
 await q.click('.kds button[data-db="198"]');await q.waitForTimeout(1200);ok((await q.$$eval('.kds p',e=>e.map(x=>x.textContent))).includes('Suche gerade nicht möglich'),'Daten blockiert: «Suche gerade nicht möglich»');
 await q.evaluate(()=>document.activeElement&&document.activeElement.blur());await q.waitForTimeout(600);{const t=await q.$$eval('.kds p',e=>e.map(x=>x.textContent));ok(t.length===1&&t[0]==='Suche gerade nicht möglich','bleibt nach dem Verlassen, wird nicht zu «Keine Reisezeiten»: '+JSON.stringify(t))}
 await c2.close()}
console.log((bad?'FEHLER ':'OK ')+(n-bad)+'/'+n);await b.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message);process.exit(1)});
