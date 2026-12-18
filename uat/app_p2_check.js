// Checks for the three P2 points from Claude Luca, 17.12.2026 (profile marker, German status after removing, focus after step change during location). Leaflet is stubbed, other hosts blocked.
// URL=http://localhost:8765/ node uat/app_p2_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const ctx=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',permissions:['geolocation'],geolocation:{latitude:47.2607,longitude:8.5966}});
const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(/unpkg\.com.*leaflet.*\.js/,r=>r.fulfill({contentType:'text/javascript',body:`window.L=new Proxy(function(){},{get:(t,k)=>k==='version'?'1.9.4':(function f(){return new Proxy(f,{get:(t2,k2)=>k2==='then'?undefined:f, apply:()=>new Proxy(f,{get:()=>f})})})(), apply:()=>({})});`}));
await p.route(u=>!/localhost/.test(u.href)&&!/unpkg.*leaflet/.test(u.href),r=>r.abort());
await p.addInitScript(()=>{localStorage.setItem('apurion.lang','de')});
await p.goto(process.env.URL+'app.html');await p.waitForFunction(()=>typeof D!=='undefined'&&D&&D.geo,{timeout:30000});await p.waitForTimeout(800);
// 1 profile marker
const r1=await p.evaluate(()=>{setMode('expert');applyPersona(PERSONAS.find(x=>x.id==='investor'));const a=document.querySelector('.personas button[data-p=investor]').getAttribute('aria-pressed');
  render();const a2=document.querySelector('.personas button[data-p=investor]').getAttribute('aria-pressed');
  setMode('simple');applyG();render();setMode('expert');render();const a3=document.querySelector('.personas button[data-p=investor]').getAttribute('aria-pressed');
  applyPersona(PERSONAS.find(x=>x.id==='investor'));$("fSort").value=$("fSort").value==='cost'?'adv':'cost';render();const a4=document.querySelector('.personas button[data-p=investor]').getAttribute('aria-pressed');
  return [a,a2,a3,a4,PERS_ON]});
ok(r1[0]==='true'&&r1[1]==='true','profile marked after choosing it and stays on plain re-render ('+r1[0]+','+r1[1]+')');
ok(r1[2]==='false','marker cleared after assistant/simple view changed its values ('+r1[2]+')');
ok(r1[3]==='false'&&r1[4]===null,'marker cleared after sort change without event ('+r1[3]+')');
const r0=await p.evaluate(()=>PERSONAS.map(x=>{applyPersona(x);render();return x.id+':'+document.querySelector('.personas button[data-p='+x.id+']').getAttribute('aria-pressed')}));
ok(r0.every(x=>x.endsWith(':true')),'every profile stays marked after choosing it ('+r0.join(' ')+')');
// 2 focus on step change during location
await p.evaluate(()=>{try{WELCOME=false}catch(e){}G.step=3;G.work='addr';saveG();setMode('guide');guideUI();document.body.classList.remove('home');
  const o=myPos;window.myPos=()=>new Promise(ok=>setTimeout(()=>ok({lat:47.2607,lon:8.5966}),900))});
const hb=await p.$("#guide [data-act='hereW']");ok(!!hb,'location button on step 3');
if(hb){await p.evaluate(()=>{const x=document.querySelector("#guide [data-act='hereW']");x.focus();x.click()});await p.waitForTimeout(150);await p.evaluate(()=>{const x=document.querySelector("#guide [data-act='back']");x.focus();x.click()});await p.waitForTimeout(100);
  const before=await p.evaluate(()=>[G.step,document.activeElement.tagName]);await p.waitForTimeout(1300);
  const after=await p.evaluate(()=>[G.step,document.activeElement.tagName,document.activeElement.isConnected,G.wq]);
  ok(after[0]===2&&after[1]!=='BODY'&&after[2],'focus kept after step change during location: before '+before+' after '+after.slice(0,3)+' · saved: '+after[3]);
  await p.evaluate(()=>{G.step=3;saveG();guideUI()});await p.evaluate(()=>{const x=document.querySelector("#guide [data-act='hereW']");x.focus();x.click()});await p.waitForTimeout(1300);
  ok(await p.evaluate(()=>document.activeElement.dataset.act==='hereW'),'same step: focus back on the location button')}
// 3 status message translated
const m=await p.evaluate(async()=>{const b=Object.keys(D.names)[0];SHORT.push('261');saveShort();setMode('simple');simpleUI();render();await new Promise(r=>setTimeout(r,200));
  const x=document.querySelector("#simpleBar [data-act='unsave'][data-v='261']");if(!x)return 'no button';x.focus();x.click();await new Promise(r=>setTimeout(r,400));return $("shortMsg").textContent});
ok(/entfernt/.test(m)&&/Zürich/.test(m),'status after removing in German: '+m);
ok(errs.length===0,'no page errors '+errs.join(' | '));console.log(res.join('\n'));await b.close()})();
