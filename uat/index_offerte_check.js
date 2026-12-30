// «Gute Offerte» auf der Seite Markt: Richtsatz der SNB minus 0.5 Prozentpunkte für 10 und 5 Jahre, als Schätzung von apurion mit Datum erkennbar, nie für SARON oder Variabel; fehlt der Zins, fehlt die Schätzung (Luca 30.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_offerte_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Gute Offerte','Schätzung von apurion'],en:['Good offer','apurion’s estimate'],fr:['Bonne offre','estimation d’apurion'],it:['Buona offerta','stima di apurion'],es:['Buena oferta','estimación de apurion']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),R=await(await fetch(URL+'data/rates.json')).json();
 const open=async(l,w,rates)=>{const c=await b.newContext({viewport:{width:w,height:1500},deviceScaleFactor:2,locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',colorScheme:w===390?'dark':'light'}),p=await c.newPage();p.err=[];p.on('pageerror',e=>p.err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  if(rates)await c.route('**/data/rates.json*',r=>r.fulfill({contentType:'application/json',body:JSON.stringify(rates)}));await p.clock.setFixedTime(new Date('2026-12-30T12:00:00Z'));await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL+'#markt');await p.waitForSelector('.rtk');return p};
 const read=p=>p.evaluate(()=>({G:[...document.querySelectorAll('.rgo')].map(x=>[x.closest('.rch').querySelector('b').textContent,x.textContent]),s:document.querySelector('.rtk .rsrc').textContent,vis:[...document.querySelectorAll('.rgo'),document.querySelector('.rtk .rsrc')].every(x=>x.offsetHeight>0),wide:document.documentElement.scrollWidth>innerWidth+1,cut:[...document.querySelectorAll('.rch,.rch *')].some(x=>x.scrollWidth>x.clientWidth+1&&x.clientWidth)}));
 const z=s=>parseFloat(s.match(/\d+[.,]\d\d/)[0].replace(',','.')),nah=(a,b)=>Math.abs(a-b)<.006;
 for(const l of Object.keys(W))for(const w of [320,390,1280]){const p=await open(l,w),t=l+' '+w+' ',r=await read(p);
  ok(r.G.length===2&&nah(z(r.G[0][0]),R.med.fix10.rate)&&nah(z(r.G[1][0]),R.med.fix5.rate),t+'nur 10 und 5 Jahre '+JSON.stringify(r.G));
  ok(r.G.length===2&&nah(z(r.G[0][1]),R.med.fix10.rate-.5)&&nah(z(r.G[1][1]),R.med.fix5.rate-.5)&&r.G.every(x=>x[1].startsWith(W[l][0])&&x[1].includes('≈')),t+'minus 0.5 '+JSON.stringify(r.G));
  ok(r.s.includes(W[l][1])&&/0[.,]5/.test(r.s)&&/20\d\d/.test(r.s)&&r.vis,t+'als Schätzung mit Datum sichtbar '+r.s);ok(!r.wide&&!r.cut&&!p.err.length,t+'Darstellung '+p.err);
  if(OUT)await(await p.$('.rtk')).screenshot({path:`${OUT}/offerte-${l}-${w}.png`});await p.context().close()}
 {const p=await open('de',390,{fix10:{month:'2026-10',rate:.4},fix5:{month:'2026-10',rate:.3}}),r=await read(p);ok(!r.G.length&&!/Offerte/.test(r.s)&&!p.err.length,'sehr tiefer Richtsatz: keine Schätzung '+JSON.stringify(r));await p.context().close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
