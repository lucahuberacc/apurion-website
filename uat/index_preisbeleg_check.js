// Wie gut ist der Preis belegt? (28.12.2026) Unter dem Preisdiagramm: Jahr des Preises und Zahl der letzten 10 Jahre mit Preis; bei höchstens 3 mit «≈» und «nur».
// Aufruf: PW=… CHROME=… URL=http://localhost:8773/ node uat/index_preisbeleg_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8773/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const L={de:['Preis aus {0} · {1} von 10 Jahren mit Preis','≈ Preis aus {0} · nur {1} von 10 Jahren mit Preis'],en:['Price from {0} · {1} of 10 years with a price','≈ Price from {0} · only {1} of 10 years with a price'],fr:['Prix de {0} · {1} années sur 10 avec un prix','≈ Prix de {0} · seulement {1} sur 10 années avec un prix'],it:['Prezzo del {0} · {1} anni su 10 con un prezzo','≈ Prezzo del {0} · solo {1} su 10 anni con un prezzo'],es:['Precio de {0} · {1} de 10 años con precio','≈ Precio de {0} · solo {1} de 10 años con precio']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 await Promise.all(Object.keys(L).map(async l=>{for(const w of [320,390]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),errs=[];p.on('pageerror',e=>errs.push(e.message));p.setDefaultTimeout(8000);
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await p.goto(URL);await p.waitForSelector('#intro .kin');
  const R=await p.evaluate(()=>{const o=[];for(const t of['etw','efh']){S.q=Object.assign({},DEF,{path:'live',focus:'afford',type:t});for(const[b,m]of Object.entries(DATA.m)){const ys=Object.keys(m[t]||{}).map(Number).filter(y=>m[t][y]&&y<=HY1),last=Math.max(0,...ys);vDetail(b);const e=document.querySelector('#psure');
     o.push({b,t,last,k:ys.filter(y=>y>HY1-10).length,now:last>=RECENT,x:e&&e.textContent,over:document.documentElement.scrollWidth>innerWidth||!!e&&e.scrollWidth>e.clientWidth+1})}}
   S.q=Object.assign({},DEF,{path:'live',focus:'rent'});vDetail('261');return{o,rent:!!document.querySelector('#psure')}});
  const T=l+' '+w,bad=R.o.filter(x=>x.now?x.x!==L[l][x.k<=3?1:0].replace('{0}',x.last).replace('{1}',x.k):x.x!=null);
  ok(R.o.length===320&&R.o.some(x=>x.now&&x.k<=3)&&R.o.some(x=>x.k===10),T+' Beispiele fehlen');ok(!bad.length,T+' Text '+JSON.stringify(bad.slice(0,2)));
  ok(!R.o.some(x=>x.over),T+' läuft über');ok(!R.rent,T+' Mieten: keine Preiszeile');ok(!errs.length,T+' Fehler '+errs);await c.close()}}));
 await b.close();console.log(`${n-f}/${n} ok`);process.exit(f?1:0)})().catch(e=>{console.error(e);process.exit(1)});
