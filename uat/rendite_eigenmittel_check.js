// rendite.html: Der Teil für Anleger rechnet mit mindestens 25 % Eigenmitteln, der Teil fürs Selbstwohnen mit der Eingabe (Vorgabe 20 %). 29.12.2026
// Aufruf: PW=… URL=http://localhost:8765/ node uat/rendite_eigenmittel_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','fr','it','en','es']){const c=await b.newContext({viewport:{width:320,height:844},locale:l+'-CH',serviceWorkers:'block'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL+'rendite.html#230');await p.waitForSelector('#t3 td',{state:'attached'});
  const set=x=>p.evaluate(x=>{const e=document.getElementById('iEq');e.value=x;e.dispatchEvent(new Event('input'));return{k:document.getElementById('k1').innerText,t:document.getElementById('t3').textContent,s:document.getElementById('s3').textContent,h:sim('base').D0/v('iPrice'),i:sim('base',25).D0/v('iPrice')}},x);
  ok(await p.$eval('#iEq',e=>e.value)==='20',l+' Vorgabe 20 %');
  const a=await set(20),z=await set(25),h=await set(40);
  ok(Math.abs(a.h-.8)<1e-9&&Math.abs(a.i-.75)<1e-9&&Math.abs(h.h-.6)<1e-9&&Math.abs(h.i-.6)<1e-9,l+' Hypothek '+JSON.stringify([a.h,a.i,h.h,h.i]));
  ok(a.t===z.t&&a.s===z.s&&a.k!==z.k,l+' bei 20 % rechnet nur der Anlegerteil mit 25 %');ok(h.t!==z.t,l+' mehr Eigenmittel zählen');
  ok(/25/.test(await p.$eval('[data-t=c3s]',e=>e.textContent)),l+' 25 % sichtbar');ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),l+' Breite');ok(!err.length,l+' '+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
