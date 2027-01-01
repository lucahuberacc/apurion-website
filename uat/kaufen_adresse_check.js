// Ziel «Reisezeit zu» mit Adressen (Prüfläufe 28.12.2026 zu #227): Hinweis «zu weit» nennt den gewählten Namen und nach dem Verlassen das Ziel,
// das weiter gilt; andere Hinweise bleiben; späte Antworten überschreiben keine neuere Wahl. Amtliche Suche und Gemeinde am Punkt werden simuliert.
// URL=http://localhost:8765/ node uat/kaufen_adresse_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const U=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const run=async(name,{g,slow=0,block},f)=>{const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});
 await c.addInitScript(()=>{localStorage.setItem('apurion.lang','de');if(!localStorage.getItem('apurion.buy'))localStorage.setItem('apurion.buy','{"calc":1,"eq":900000,"inc":400000,"max":45}')});
 const R=(r,x)=>r.fulfill({status:200,headers:{'access-control-allow-origin':'*'},contentType:'application/json',body:JSON.stringify(x)});
 await c.route('**/*',async r=>{const u=r.request().url();
  if(/SearchServer/.test(u))return R(r,{results:g==='#'?[{attrs:{label:'Weidhof # <b>5624 Bünzen</b>',lat:47.3,lon:8.3}}]:[{attrs:{label:g==141?'Seestrasse 10 <b>8800 Thalwil</b>':'Bahnhofstrasse 1 <b>8200 Schaffhausen</b>',lat:47.7,lon:8.6}}]});
  if(/identify/.test(u)){await new Promise(z=>setTimeout(z,slow));return R(r,{results:[{attributes:{gde_nr:g,gemname:'x',kanton:g==141?'ZH':'SH'}}]})}
  if(block&&/commute\/\d+\.json/.test(u))return r.abort();
  return u.startsWith(U)?r.continue():r.abort()});
 const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));await p.goto(U+'?y#filter');await p.waitForSelector('[data-dq]');
 const st=()=>p.evaluate(()=>({v:document.querySelector('[data-dq]').value,box:document.querySelector('.kds').innerText.trim(),dest:JSON.parse(localStorage.getItem('apurion.buy')||'{}').dest}));
 const typ=async v=>{await p.click('[data-dq]');await p.fill('[data-dq]',v);await p.waitForTimeout(600)};
 const blur=()=>p.evaluate(()=>document.activeElement&&document.activeElement.blur());
 try{await f({p,typ,blur,st})}catch(e){ok(false,name+': '+e.message)}ok(!errs.length,name+': keine Skriptfehler '+errs.join(' | '));await c.close()};
const SH='Bahnhofstrasse 1 8200 Schaffhausen',weiter=x=>'Keine Reisezeiten für '+x+'. Es gilt weiter Zürich HB.';
const adr=async({typ,p,blur},w)=>{await typ('Bahnhofstr');await p.click('.kds [data-ll]');if(w)await p.waitForTimeout(w);await blur();await p.waitForTimeout(1500)};
await run('Adresse ausserhalb',{g:2939},async x=>{await adr(x,150);const s=await x.st();ok(s.v==='Zürich HB'&&s.box===weiter(SH)&&(s.dest||'hb')==='hb','Adresse ausserhalb: '+JSON.stringify(s))});
await run('Adresse ausserhalb, Antwort nach 600 ms',{g:2939,slow:600},async x=>{await adr(x,0);const s=await x.st();ok(s.box===weiter(SH)&&(s.dest||'hb')==='hb','langsame Antwort: '+JSON.stringify(s))});
await run('Uster, Daten blockiert',{g:2939,block:1},async({typ,p,blur,st})=>{await typ('Uster');await p.click('.kds [data-db="198"]');await p.waitForTimeout(200);await blur();await p.waitForTimeout(700);
  const s=await st();ok(s.box==='Suche gerade nicht möglich'&&(s.dest||'hb')==='hb','blockiert bleibt «Suche gerade nicht möglich»: '+JSON.stringify(s))});
await run('Strasse ohne Hausnummer',{g:'#'},async({typ,st})=>{await typ('Weidhof');const s=await st();ok(s.box==='Weidhof 5624 Bünzen','ohne «#»: '+JSON.stringify(s))});
await run('PLZ 8200',{g:1},async({typ,blur,p,st})=>{await typ('8200');await blur();await p.waitForTimeout(600);const s=await st();ok(s.box===weiter('8200'),'PLZ 8200: '+JSON.stringify(s))});
await run('späte Antwort, dann neu getippt',{g:2939,slow:1500},async({typ,p,st})=>{await typ('Bahnhofstr');await p.click('.kds [data-ll]');await typ('Uster');await p.waitForTimeout(1500);
  const s=await st();ok(/Uster/.test(s.box)&&!/Zu weit|Keine Reisezeiten/.test(s.box),'späte Antwort ersetzt die neuen Vorschläge nicht: '+JSON.stringify(s))});
await run('späte Antwort Thalwil, dann Flughafen',{g:141,slow:1500},async({typ,p,st})=>{await typ('Seestrasse');await p.click('.kds [data-ll]');await p.click('[data-dq]');await p.fill('[data-dq]','');await p.waitForTimeout(300);
  await p.click('.kds [data-dk=apt]');await p.waitForTimeout(2200);const s=await st();ok(s.dest==='apt','Flughafen bleibt gewählt: '+JSON.stringify(s))});
await run('zweites Feld leer, Adresse ausserhalb',{g:2939},async({p})=>{await p.click('.kdp');const F=".kdf[data-i='1'] ";await p.fill(F+'[data-dq]','Bahnhofstr');await p.waitForTimeout(600);await p.click(F+'.kds [data-ll]');await p.waitForTimeout(900);
  const t=await p.$eval(F+'.kds',e=>e.innerText.trim());ok(t==='Zu weit von Zürich entfernt','zweites Feld: Hinweis bleibt: '+JSON.stringify(t))});
/* Späte Antworten (Prüflauf 28.12.2026): eine langsame Antwort überschreibt keine neuere Wahl im selben Feld, auch nach Wechsel Wohnung/Haus;
   blosses Antippen verwirft eine gültige Wahl nicht. geo = Verzögerung der Gemeinde am Punkt, load = Verzögerung der Reisezeiten von Thalwil (141) */
const seq=async(name,want,{geo=0,load=0,load2=0},f)=>{const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});
 await c.addInitScript(()=>{localStorage.setItem('apurion.lang','de');if(!localStorage.getItem('apurion.buy'))localStorage.setItem('apurion.buy','{"calc":1,"eq":900000,"inc":400000,"max":45}')});
 const R=(r,x)=>r.fulfill({status:200,headers:{'access-control-allow-origin':'*'},contentType:'application/json',body:JSON.stringify(x)});
 await c.route('**/*',async r=>{const u=r.request().url();
  if(/SearchServer/.test(u))return R(r,{results:[{attrs:{label:'Seestrasse 10 <b>8800 Thalwil</b>',lat:47.29,lon:8.56}}]});
  if(/identify/.test(u)){await new Promise(z=>setTimeout(z,geo));return R(r,{results:[{attributes:{gde_nr:141,gemname:'Thalwil',kanton:'ZH'}}]})}
  if(/commute\/141\.json/.test(u)&&load)await new Promise(z=>setTimeout(z,load));
  if(/commute\/198\.json/.test(u)&&load2)await new Promise(z=>setTimeout(z,load2));
  return u.startsWith(U)?r.continue():r.abort()});
 const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));await p.goto(U+'?y#filter');await p.waitForSelector('.kdz',{state:'attached'});
 const auf=()=>p.evaluate(()=>document.querySelectorAll('.kvo').forEach(d=>d.open=true));await auf();const F=i=>".kdf[data-i='"+i+"'] ";
 const pick=async(i,txt,sel)=>{await p.click(F(i)+'[data-dq]');await p.fill(F(i)+'[data-dq]',txt);await p.waitForSelector(F(i)+'.kds '+sel);if(/ll/.test(sel))await p.waitForTimeout(100);await p.click(F(i)+'.kds '+sel)};
 const V=async(i,t,n)=>{const v=await p.evaluate(s=>{const x=document.querySelector(s+'[data-dq]');return [x&&x.value,document.activeElement===x,document.querySelectorAll(s+'.kds button').length]},F(i));ok(v[0]===t&&v[1]&&v[2]>0,n+': Text, Fokus und Vorschläge im anderen Feld bleiben '+JSON.stringify(v))};
 try{await f({p,pick,auf,F,V,w:t=>p.waitForTimeout(t)});await p.waitForTimeout(2300);
  const s=await p.evaluate(()=>{const q=JSON.parse(localStorage.getItem('apurion.buy'));return [q.dest||'hb',q.d2?q.d2.dest:null]});ok(s.join(',')===want,name+': erwartet '+want+', erhalten '+s.join(','))}catch(e){ok(false,name+': '+e.message)}
 ok(!errs.length,name+': keine Skriptfehler '+errs.join(' | '));await c.close()};
const A='[data-ll]',TH='[data-db="141"]',AP='[data-dk=apt]',WI='[data-db="230"]';
await seq('Thalwil langsam, dann Flughafen','apt,',{load:1500},async({pick})=>{await pick(0,'Thalwil',TH);await pick(0,'',AP)});
await seq('Adresse F1 langsam, F2 Flughafen, F1 Winterthur','win,apt',{geo:1800},async({p,pick,w})=>{await p.click('.kdp');await pick(0,'Seestrasse',A);await pick(1,'',AP);await w(300);await pick(0,'Winterthur',WI)});
await seq('Adresse F1 langsam, nur F2','g141,apt',{geo:1500},async({p,pick})=>{await p.click('.kdp');await pick(0,'Seestrasse',A);await pick(1,'',AP)});
await seq('Thalwil langsam, Wohnung/Haus, dann Flughafen','apt,',{load:2000},async({p,pick,auf,w})=>{await pick(0,'Thalwil',TH);await p.click('[data-do="set:type:efh"]');await w(200);await auf();await pick(0,'',AP)});
await seq('Thalwil langsam, Feld nochmals antippen, verlassen','g141,',{load:1500},async({p,pick,w})=>{await pick(0,'Thalwil',TH);await p.evaluate(()=>document.activeElement.blur());await w(100);await p.click('[data-dq]');await w(100);await p.evaluate(()=>document.activeElement.blur())});
await seq('Thalwil langsam, Neue Suche','hb,',{load:1500},async({p,pick,w})=>{await pick(0,'Thalwil',TH);await w(100);await p.evaluate(()=>restart())});
await seq('Thalwil langsam, im zweiten Feld Uster tippen','g141,',{load:1500},async({p,pick,w,F,V})=>{await p.click('.kdp');await pick(0,'Thalwil',TH);await p.click(F(1)+'[data-dq]');await p.fill(F(1)+'[data-dq]','Uster');await w(2000);await V(1,'Uster','zweites Feld')});
await seq('wie oben, zweites Feld erst danach geöffnet','g141,',{load:1500},async({p,pick,w,F,V})=>{await pick(0,'Thalwil',TH);await p.click('.kdp');await p.fill(F(1)+'[data-dq]','Uster');await w(2000);await V(1,'Uster','zweites Feld später')});
await seq('zweites Feld Thalwil langsam, im ersten Uster tippen','hb,g141',{load:1500},async({p,pick,w,F,V})=>{await p.click('.kdp');await pick(1,'Thalwil',TH);await p.click(F(0)+'[data-dq]');await p.fill(F(0)+'[data-dq]','Uster');await w(2000);await V(0,'Uster','erstes Feld')});
await seq('Thalwil langsam, im zweiten Feld Uster per Enter (noch langsamer)','g141,g198',{load:1500,load2:2400},async({p,pick,w,F})=>{await p.click('.kdp');await pick(0,'Thalwil',TH);await p.click(F(1)+'[data-dq]');await p.fill(F(1)+'[data-dq]','Uster');await p.waitForSelector(F(1)+'[data-db="198"]');await p.keyboard.press('Enter');await w(1500)});
console.log((bad?'FEHLER ':'OK ')+(n-bad)+'/'+n);await b.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message);process.exit(1)});
