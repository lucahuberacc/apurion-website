// Verbindungen pro Stunde filtern, Kantonsfahnen auf allen Kantonstasten, Bankliste (Luca 28.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/kaufen_verbindungen_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','en','fr','it','es'])for(const w of [320,390]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');
  const flag=async(q,o)=>{await p.waitForFunction(q=>{const L=[...document.querySelectorAll(q+' img.kf')];return L.length>=5&&L.every(i=>i.complete)},q);const r=await p.$$eval(q+' button',B=>B.map(x=>({k:x.textContent.trim(),s:x.querySelector('img').getAttribute('src'),ok:x.querySelector('img').naturalWidth>0&&x.querySelector('img').alt==='',cut:x.scrollWidth>x.clientWidth+1})));ok(r.length===5&&r.every(x=>x.ok&&!x.cut&&x.s==='/icons/kantone/'+x.k.toLowerCase()+'.svg'),t+o+' '+JSON.stringify(r))};
  await flag('#intro .kpick','Fahnen Start');await p.evaluate(()=>{location.hash='karte/zh'});await flag('.mkt','Fahnen Karte');
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:3000000,inc:2000000});save();location.hash='filter'});await p.waitForSelector('#kph');await flag('.ksw .kpick','Fahnen Filter');
  const N=()=>p.evaluate(()=>compute().ok.map(x=>[x.b,x.m.pt&&x.m.pt.ph]));const all=(await N()).length;let vor=all;
  for(const h of [2,4,6]){await p.click(`[data-do="set:ph:${h}"]`);const L=await N();ok(L.length<=vor&&L.length>0&&L.every(([g,x])=>g==='261'||x>=h),t+h+'+ '+L.length);ok((await p.innerText('#show')).includes(String(L.length)),t+h+'+ Zahl auf der Taste');vor=L.length}
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&![...document.querySelectorAll('#kph button,#kph h2')].some(e=>e.scrollWidth>e.clientWidth+1)),t+'nichts abgeschnitten');if(OUT)await(await p.$('#kph')).screenshot({path:`${OUT}/ph-${l}-${w}.png`});
  await p.reload();await p.waitForSelector('#kph');ok(await p.$eval('[data-do="set:ph:6"]',e=>e.getAttribute('aria-pressed')==='true')&&(await N()).length===vor,t+'bleibt nach Neuladen');
  await p.click('[data-dm=car]');await p.waitForTimeout(80);ok(!(await p.isVisible('#kph'))&&(await N()).length===all,t+'mit dem Auto ohne Wirkung');await p.click('[data-dm=pt]');await p.waitForTimeout(80);ok(await p.isVisible('#kph')&&(await N()).length===vor,t+'mit ÖV wieder da');
  // keine Gemeinde: Lockerung wird angeboten
  ok(await p.evaluate(()=>{const q=Object.assign({},S.q,{com:true,max:10,ph:6,eq:200000,inc:120000});return qCount(q)>0||qAlts(q).every(a=>a.n>0)}),t+'Vorschläge');
  await p.evaluate(()=>{location.hash='kaufen/brief/bank'});await p.waitForSelector('.kbk');const B=await p.$$eval('.kbk a',a=>a.map(x=>({n:x.textContent.replace(' ↗',''),h:x.href,r:x.rel,cut:x.scrollWidth>x.clientWidth+1})));ok(B.length===4&&B.every(x=>/^https:/.test(x.h)&&/noopener/.test(x.r)&&!x.cut)&&B.map(x=>x.n).join()===B.map(x=>x.n).sort((a,z)=>a.localeCompare(z,'de')).join(),t+'Banken '+JSON.stringify(B));
  await p.evaluate(()=>{location.hash='kaufen/brief/notar'});await p.waitForSelector("#kta[data-k='notar']");ok(!(await p.$('.kbk')),t+'nur bei der Bank');ok(!err.length,t+err[0]);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
