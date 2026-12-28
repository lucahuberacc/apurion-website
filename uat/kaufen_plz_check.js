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
await typ('8816');await p.click('.kds button[data-db="295"]');await p.waitForTimeout(1200);
ok(await p.inputValue('[data-dq]')==='8816 Hirzel','Auswahl steht im Feld');
ok(await p.evaluate(()=>JSON.parse(localStorage.getItem('apurion.buy')||'{}').dest)==='g295','Ziel = Gemeinde Horgen');
ok(!errs.length,'keine Skriptfehler: '+errs.join(' | '));
console.log((bad?'FEHLER ':'OK ')+(n-bad)+'/'+n);await b.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message);process.exit(1)});
