// Wechsel zu «Vermieten» nimmt die Höchstzeit der früheren Suche nicht mit (Luca 02.01.2027); selbst gewählte Grenzen und andere Wechsel bleiben.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/kaufen_wechsel_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
 await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await p.goto(URL);await p.waitForSelector('#intro .kin');
 const start=async q=>{await p.evaluate(q=>{S.q=Object.assign({},DEF,q);save();location.hash='x'},q);await p.waitForTimeout(150);await p.evaluate(()=>{location.hash='filter'});await p.waitForSelector('[data-do^="goal:"],[data-do^="use:"]');await p.waitForTimeout(150)};
 const kl=async s=>{await p.click(`[data-do='${s}']`);await p.waitForTimeout(150)},q=()=>p.evaluate(()=>({com:!!S.q.com,max:S.q.max,path:S.q.path,dest:S.q.dest}));
 const miet={path:'live',focus:'rent',rmax:2500,dest:'apt',com:true,max:30},kauf={path:'live',focus:'afford',eq:300000,inc:200000,dest:'win',com:true,max:30};
 await start(kauf);ok((await q()).com,'Anfang mit Grenze');await kl('use:inv');let x=await q();ok(x.path==='inv'&&!x.com&&x.dest==='win','Kaufen → Vermieten ohne Grenze, Ziel bleibt '+JSON.stringify(x));
 await p.evaluate(()=>{S.q.com=true;S.q.max=45;save();location.hash='x'});await p.waitForTimeout(150);await p.evaluate(()=>{location.hash='filter'});await p.waitForTimeout(300);await kl('use:inv');x=await q();ok(x.com&&x.max===45,'eigene Grenze beim Vermieten bleibt '+JSON.stringify(x));
 await kl('use:own');x=await q();ok(x.path!=='inv'&&x.com&&x.max===45,'Vermieten → Selbst wohnen behält die Grenze '+JSON.stringify(x));
 await start(miet);await p.evaluate(()=>{location.hash=''});await p.waitForSelector('[data-do="tile:buy"]');await kl('tile:buy');await p.waitForSelector('[data-do="use:inv"]');if((await q()).path!=='inv')await kl('use:inv');x=await q();ok(x.path==='inv'&&!x.com,'Mieten → Vermieten ohne Grenze '+JSON.stringify(x));
 await start(kauf);await p.evaluate(()=>{location.hash=''});await p.waitForSelector('[data-do="tile:rent"]');await kl('tile:rent');x=await q();ok(x.com&&x.max===30,'Kaufen → Mieten behält die Grenze '+JSON.stringify(x));
 ok(!err.length,err[0]);await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
