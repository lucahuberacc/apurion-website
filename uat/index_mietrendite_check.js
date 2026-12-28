// Eine Mietrendite überall (28.12.2026): Startseite, Liste, Gemeinde und Favoriten zeigen je Gemeinde denselben Wert in derselben Reihenfolge: Miete im letzten Jahr ÷ Mittel der Medianpreise der letzten drei Jahre.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_mietrendite_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const Z=t=>((t||'').match(/\d+[.,]\d(?=\s*%)/)||[''])[0].replace(',','.');
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','en','fr','it','es']){const c=await b.newContext({viewport:{width:390,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);await p.goto(URL);await p.waitForSelector('#dr5 .ybr',{state:'attached'});
  // unabhängig nachgerechnet
  const S=await p.$$eval('#dr5 .ybr',e=>e.map(x=>({b:x.dataset.b,t:x.querySelector('b').textContent})));
  const R=await p.evaluate(()=>Object.fromEntries(Object.entries(DATA.m).filter(([b,m])=>m.rent&&m.rent.r4&&m.etw).map(([b,m])=>{const P=[2023,2024,2025].map(y=>m.etw[y]).filter(Boolean);return[b,1200*m.rent.r4*rentF(2025)/(P.reduce((a,x)=>a+x,0)/P.length)]})));
  ok(S.length>=29&&S.every(x=>/^≈ /.test(x.t)&&Z(x.t)===R[x.b].toFixed(1)),l+' Startseite nachgerechnet '+JSON.stringify(S.filter(x=>Z(x.t)!==R[x.b].toFixed(1)).slice(0,3)));ok(S.every((x,i)=>!i||R[x.b]<=R[S[i-1].b]+1e-9),l+' Startseite sortiert');
  ok(await p.evaluate(()=>/2025/.test(document.querySelector('#dp5 .hint').textContent)&&/2023–2025/.test(document.querySelector('#dp5 .hint').textContent)&&!/\{\d\}/.test(document.querySelector('#dp5').textContent)),l+' Zeitraum genannt');
  // Liste «Vermieten», nach Mietrendite sortiert, hohes Budget: gleiche Werte, gleiche Reihenfolge
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'inv',focus:'ryield',eq:5e6,inc:3e6});S.sort='ry';save();location.hash='liste'});await p.waitForSelector('#lres .ifx');
  const L=await p.evaluate(()=>compute().ok.map(x=>({b:x.b,t:(document.createRange().createContextualFragment(invFacts(x,S.q)).textContent.split('+').slice(-1)[0])})));ok(L.length===S.length&&L.map(x=>x.b).join()===S.map(x=>x.b).join(),l+' Liste: Reihenfolge '+L.length+'/'+S.length);
  for(const x of S)ok(Z((L.find(y=>y.b===x.b)||{}).t)===Z(x.t),l+' Liste '+x.b+' '+(L.find(y=>y.b===x.b)||{}).t+' statt '+x.t);
  // Gemeinde und Favoriten: Dietikon, Regensdorf und die erste
  const F=['243','96',S[0].b];for(const g of F){const w=Z((S.find(x=>x.b===g)||{}).t);ok(w,l+' fehlt '+g);await p.evaluate(g=>{location.hash='gemeinde/'+g},g);await p.waitForSelector('.gd .ifx');const t=await p.$$eval('.gd .ifx>div',e=>e.map(x=>x.querySelector('b').textContent));ok(Z(t[1])===w,l+' Gemeinde '+g+' '+t+' statt '+w)}
  await p.evaluate(F=>{S.saved=F;save();location.hash='favoriten'},F);await p.waitForSelector('.cmpx');const V=await p.evaluate(()=>[...document.querySelectorAll('.cmpx tr')].map(r=>r.innerText.replace(/\s+/g,' ')).join('\n')),n1=await p.evaluate(()=>T('Mietrendite'));const row=V.split('\n').find(r=>r.startsWith(n1));ok(row&&F.every(g=>(row.replace(/,/g,'.')).includes(Z(S.find(x=>x.b===g).t)+' %')||(row.replace(/,/g,'.')).includes(Z(S.find(x=>x.b===g).t)+'%')),l+' Favoriten '+row);
  ok(!err.length,l+' Fehler '+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
