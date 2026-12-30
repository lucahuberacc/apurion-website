// Die kurze Meldung (role=status) wird nach dem Ausblenden geleert, damit Screenreader keinen alten Text vorlesen (Befund ChatGPT 29.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_meldung_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 await Promise.all([['de','Filter zurücksetzen'],['en',null]].map(async([l,txt])=>{const c=await b.newContext({viewport:{width:390,height:844},locale:l+'-CH',serviceWorkers:'block'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');await p.waitForFunction(()=>SCHOK);
  const st=()=>p.$eval('#toast',e=>({t:e.textContent,on:e.classList.contains('on')})),leer=()=>p.waitForFunction(()=>!document.querySelector('#toast').textContent,null,{timeout:6000}).then(()=>1,()=>0);
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'rent',rmax:2500,pri:['price'],w:{price:2},lim:{mat:30}});S.sort='rentc';save();location.hash='liste'});await p.waitForSelector('.alts .alt');
  const x=txt||await p.evaluate(()=>T('Filter zurücksetzen'));await p.locator('.alt',{hasText:x}).first().click();await p.waitForSelector('#lres .kg');
  const k=await p.evaluate(()=>compute().ok.length),a=await st();ok(a.on&&a.t.includes(String(k)),l+' Meldung sichtbar '+JSON.stringify(a)+' '+k);
  ok(await leer()&&!(await st()).on,l+' Meldung danach leer '+JSON.stringify(await st()));
  await p.evaluate(()=>{location.hash='filter'});await p.waitForSelector('#klim input');await p.$eval('[name="kf-mat"]',e=>{e.value=LIMS.mat.indexOf(20)+1;e.dispatchEvent(new Event('input',{bubbles:true}))});await p.click('#show');await p.waitForSelector('#lres .kg');
  const z=await p.evaluate(()=>({k:compute().ok.length,n:document.querySelector('#lcount').textContent}));ok(z.k!==k&&z.n.includes(String(z.k))&&!(await st()).t,l+' kein alter Text neben '+JSON.stringify(z));
  // eine neue Meldung während des Ausblendens bleibt stehen
  const w=await p.evaluate(async()=>{toast('A');const e=document.querySelector('#toast');while(e.classList.contains('on'))await new Promise(r=>setTimeout(r,10));toast('B');await new Promise(r=>setTimeout(r,700));return e.textContent+e.classList.contains('on')});ok(w==='Btrue',l+' neue Meldung bleibt '+w);
  ok(!err.length,l+' '+err[0]);await c.close()}));
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.message);process.exit(1)});
