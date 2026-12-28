// Ohne Daten wird nichts angezeigt (Luca 27.12.2026): keine Zeile «Keine Daten», keine Kachel mit «–», keine leere Karte. Alle Zürcher Gemeinden, Wohnung und Haus, dazu Investieren-Liste.
// URL=http://localhost:8765/ node uat/index_no_data_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});
await c.addInitScript(()=>{try{localStorage.setItem('apurion.lang','de')}catch(e){}});await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
const p=await c.newPage();const err=[];p.on('pageerror',e=>err.push(e.message));await p.goto(URL);await p.waitForSelector('.kin');
for(const t of ['etw','efh']){const R=await p.evaluate(async t=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',type:t});const out=[];
  for(const b of Object.keys(DATA.m)){vDetail(b);const v=document.getElementById('view'),x=v.textContent;if(/Keine Daten|Keine bestätigten Daten/.test(x))out.push(b+' Text');if([...v.querySelectorAll('.kv>div>b')].some(e=>e.textContent.trim()==='–'))out.push(b+' Strich');
    if([...v.querySelectorAll('.card')].some(e=>!e.textContent.trim()&&!e.querySelector('svg,img,.spin')))out.push(b+' leere Karte');if([...v.querySelectorAll('.glg')].some(e=>!e.nextElementSibling||!e.nextElementSibling.classList.contains('gl')))out.push(b+' leere Gruppe');if(v.textContent.length<200)out.push(b+' fast leer')}
  return{out,n:Object.keys(DATA.m).length}},t);ok(R.n>150&&!R.out.length,t+': '+R.out.slice(0,8))}
const z=await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford'});vDetail('261');document.querySelector('.more').open=true;return document.querySelector('.glance').innerText});ok(!/Reisezeit/i.test(z)&&/Steuerfuss/.test(z),'Zürich: Gruppe Reisezeit fehlt, Steuerfuss bleibt');
await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'inv',focus:'growth',eq:900000,inc:400000,type:'etw'});location.hash='liste'});await p.waitForSelector('#lres .kg');ok(!/Keine Daten/.test(await p.innerText('#lres')),'Anlageobjekt-Liste ohne «Keine Daten»');
ok(!err.length,'keine Seitenfehler '+err.slice(0,2));console.log(n-bad+'/'+n);await b.close();process.exit(bad?1:0)})();
