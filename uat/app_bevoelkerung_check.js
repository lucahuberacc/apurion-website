// Population box of the full version: no empty box, merger note where the figures are older than the merger, in DE/FR/IT/RM/EN (Luca 1.1.2027). Leaflet is stubbed, other hosts blocked.
// URL=http://localhost:8765/ node uat/app_bevoelkerung_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
let bad=0;const ok=(c,m)=>{if(!c)bad=1;console.log((c?'OK   ':'FAIL ')+m)};
const NOTE={de:y=>'Werte für das Gebiet vor der Fusion von '+y+'.',fr:y=>'Valeurs pour le territoire d’avant la fusion de '+y+'.',it:y=>'Valori per il territorio prima della fusione del '+y+'.',
  rm:y=>'Valurs per il territori avant la fusiun dal '+y+'.',en:y=>'Figures cover the area before the '+y+' merger.'};
const LEER=['291','4185','4186','4324'],FUSION={4139:2023,4021:2024,4095:2026};
for(const lang of Object.keys(NOTE)){
  const ctx=await b.newContext({viewport:{width:390,height:844},locale:'de-CH'});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.route(/unpkg\.com.*leaflet.*\.js/,r=>r.fulfill({contentType:'text/javascript',body:`window.L=new Proxy(function(){},{get:(t,k)=>k==='version'?'1.9.4':(function f(){return new Proxy(f,{get:(t2,k2)=>k2==='then'?undefined:f, apply:()=>new Proxy(f,{get:()=>f})})})(), apply:()=>({})});`}));
  await p.route(u=>!/localhost/.test(u.href)&&!/unpkg.*leaflet/.test(u.href),r=>r.abort());
  await p.addInitScript(l=>localStorage.setItem('apurion.lang',l),lang);
  await p.goto(process.env.URL+'app.html');await p.waitForFunction(()=>typeof D!=='undefined'&&D&&D.geo&&typeof POP!=='undefined'&&POP,{timeout:30000});
  const see=await p.evaluate(async ids=>{const o={};for(const i of ids){const e=document.createElement('div');e.innerHTML=popBox(i);document.body.append(e);await new Promise(r=>setTimeout(r,60));
    o[i]={rows:e.querySelectorAll('.envrow').length,ps:[...e.querySelectorAll('p')].map(x=>x.textContent)};e.remove()}return o},[...LEER,...Object.keys(FUSION),'230','4001']);
  for(const i of LEER)ok(see[i].rows===0&&see[i].ps.length===0,lang+' '+i+' ohne Werte: keine Box');
  for(const i in FUSION)ok(see[i].rows===4&&see[i].ps.length===2&&see[i].ps[0]===NOTE[lang](FUSION[i]),lang+' '+i+' mit Hinweis: '+see[i].ps[0]);
  for(const i of ['230','4001'])ok(see[i].rows===4&&see[i].ps.length===1,lang+' '+i+' ohne Fusion: Box ohne Hinweis');
  if(lang==='de'){
    // the list in app.html against the official mergers: same BFS number, after the 2021 portraits, figures present
    const l=await p.evaluate(async()=>{const S=await Promise.all(['zh','ag'].map(k=>fetch('data/steuer_'+k+'.json').then(r=>r.json()))),w={};
      for(const d of S)for(const[b,z]of Object.entries(d.zu||{})){const y=Math.max(...z.map(x=>x[0]));if(y>2021&&POP[b]&&Object.keys(POP[b]).length)w[b]=y}return [w,POP_MERGED]});
    ok(JSON.stringify(l[0])===JSON.stringify(l[1]),'Liste stimmt mit den Eingemeindungen überein: '+JSON.stringify(l));
    const sec=await p.evaluate(async()=>{const o={};for(const i of ['291','230']){const h=simpleDetail(i);o[i]=/<span>Population<\/span>/.test(h)}return o}).catch(e=>({err:e.message}));
    ok(sec['291']===false&&sec['230']===true,'Abschnitt auf der Gemeindeseite nur mit Werten: '+JSON.stringify(sec))}
  ok(!errs.length,lang+' keine Seitenfehler '+errs.join(' | '));await ctx.close()}
await b.close();process.exit(bad)})();
