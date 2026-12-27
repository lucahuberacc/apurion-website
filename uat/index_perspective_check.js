// Jede Seite denkt aus der Sicht der Person (Luca 28.12.2026): Mieten ohne Kaufpreise, Preisanstieg und Rendite, Eigenheim ohne Rendite, Investieren mit Rendite.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_perspective_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
const BAD=/rendite|ertrag|preisanstieg|wertsteigerung|medianpreis|kaufpreis|jahresmieten|preis pro m|preis-leistung|höchstpreis|maximalpreis|\byields?\b|\breturns?\b|price (rise|growth|increase)|median price|rendement|hausse des prix|prix médian|rendimento|aumento dei prezzi|prezzo mediano|rentabilidad|rendimiento|subida de precios|precio mediano|indexiert|CHF [\d.]+ (Mio|M)\b|CHF \d+k\b/i;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const [l,w] of [['de',390],['de',320],['de',1280],['en',390],['fr',390],['it',390],['es',390]]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro [data-ip=rent]');
  const look=async t=>{await p.evaluate(()=>document.querySelectorAll('#view details').forEach(d=>d.open=true));await p.waitForTimeout(250);const x=(await p.innerText('#view')).split('\n').filter(z=>BAD.test(z));ok(!x.length,`${l} ${w} ${t}: ${x.slice(0,3).join(' | ').slice(0,200)}`);
   ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${l} ${w} ${t}: ragt heraus`)};
  await p.click('#intro [data-ip=rent]');await p.waitForSelector('#show:not([disabled])');await look('Angaben');ok(!(await p.$('#gr'))&&!!(await p.$('#xr')),`${l} ${w} nur Steuerfilter`);
  await p.click('#show');await p.waitForSelector('#lres .row');await look('Liste');ok(await p.$$eval('#sort option',o=>o.map(x=>x.value).join())==='rentc,time,tax',`${l} ${w} Sortierung`);
  const r=await p.$$eval('#lres .row .rp',e=>e.map(x=>+x.firstChild.textContent.replace(/\D/g,'')));ok(r.length>5&&r.every((x,i)=>x>500&&(!i||x>=r[i-1])),`${l} ${w} tiefste Miete zuerst`);
  // alte gespeicherte Filter und Sortierungen aus der Kaufsuche wirken beim Mieten nicht
  const k=r.length;await p.evaluate(()=>{S.q.gmin=9;S.q.ymin=9;S.q.gk='yield';S.sort='ret';vList()});await p.waitForTimeout(200);ok((await p.$$('#lres .row')).length===k&&await p.$eval('#sort',s=>s.value)==='rentc',`${l} ${w} alte Filter wirkungslos`);
  await p.click('#vw');await p.waitForSelector('.fcard');await look('Fotokarten');await p.evaluate(()=>{S.view='list';S.saved=[...new Set(compute().ok.slice(0,3).map(x=>x.b))];save();location.hash='gemeinde/118'});await p.waitForSelector('.glance');await look('Gemeinde');
  await p.evaluate(()=>{location.hash='favoriten'});await p.waitForSelector('.cmpx');await look('Favoriten');
  // Eigenheim: Preis und Wertentwicklung, aber keine Rendite. Investieren: Rendite bleibt.
  if(l==='de'&&w===390)for(const [q,inv] of [[{path:'live',focus:'afford'},false],[{path:'inv',focus:'ret'},true]]){await p.evaluate(q=>{S.q=Object.assign({},DEF,q);S.sort='ret';save();location.hash='favoriten'},q);await p.waitForTimeout(200);await p.evaluate(()=>{location.hash='gemeinde/118'});await p.waitForSelector('.glance');await p.evaluate(()=>{vDetail('118');document.querySelectorAll('#view details').forEach(d=>d.open=true)});
   const x=await p.innerText('#view');ok(/rendite|ersparte miete/i.test(x)===inv&&/Jahresmieten/.test(x)===inv,'Gemeinde Rendite nur beim Investieren '+q.path);ok(!!(await p.$('.pchart'))&&(inv||/Wertentwicklung/i.test(await p.innerText('.glance'))),'Preisverlauf bleibt '+q.path);
   await p.evaluate(()=>{location.hash='liste'});await p.waitForSelector('#sort');const o=await p.$$eval('#sort option',o=>o.map(x=>x.value));ok(o.includes('ret')===inv&&o.includes('rent')===inv&&await p.$eval('#sort',s=>!!s.value),'Sortierung '+q.path+' '+o)}
  ok(!err.length,`${l} ${w} Fehler: ${err[0]}`);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.message);process.exit(1)});
