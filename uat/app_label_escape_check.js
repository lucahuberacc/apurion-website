// Checks that a typed place name containing HTML stays text in the work-place select and in "misses" hints (ChatGPT 18.12.2026 06:08). Leaflet is stubbed, other hosts blocked.
// URL=http://localhost:8765/ node uat/app_label_escape_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const LAB='A & B</option><option value="x">evil</option><img src=x id=pwn>';
const ctx=await b.newContext({viewport:{width:390,height:844}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(/unpkg\.com.*leaflet.*\.js/,r=>r.fulfill({contentType:'text/javascript',body:`window.L=new Proxy(function(){},{get:(t,k)=>k==='version'?'1.9.4':(function f(){return new Proxy(f,{get:(t2,k2)=>k2==='then'?undefined:f, apply:()=>new Proxy(f,{get:()=>f})})})(), apply:()=>({})});`}));
await p.route(u=>!/localhost/.test(u.href)&&!/unpkg.*leaflet/.test(u.href),r=>r.abort());
await p.addInitScript(l=>{localStorage.setItem('apurion.lang','en');localStorage.setItem('apurion.places',JSON.stringify([
  {label:l,mode:'km',limit:1,soft:true,lat:46.0,lon:7.0,q:'far away'}]))},LAB);
await p.goto(process.env.URL+'app.html');await p.waitForFunction(()=>typeof D!=='undefined'&&D&&D.geo,{timeout:30000});await p.waitForTimeout(800);
const r=await p.evaluate(()=>{setMode('expert');placesUI();render();const bfs=D.geo.features[0].id;const pc=placeCheck(bfs);
  const sel=document.getElementById('fWork');
  return {opts:[...sel.options].map(o=>[o.value,o.textContent]),soft:pc.soft,pwn:document.querySelectorAll('img#pwn').length,
    miss:[...document.querySelectorAll('.mmiss,.why,.gbadge')].map(e=>e.textContent).filter(t=>/A & B/.test(t)).length}});
ok(r.opts.length===3&&r.opts[1][0]==='0'&&r.opts[1][1].startsWith(LAB+' ('),'work select keeps one option per place, name as text: '+JSON.stringify(r.opts));
ok(!r.opts.some(o=>o[0]==='x'),'no injected option');
ok(r.soft.length===1&&r.soft[0].startsWith('A &amp; B&lt;/option&gt;'),'misses entry escaped: '+r.soft[0]);
ok(r.pwn===0,'no injected img elements ('+r.pwn+')');
ok(r.miss>0,'misses hint shows the name as typed ('+r.miss+' elements)');
ok(errs.length===0,'no page errors '+errs.join(' | '));await ctx.close();
console.log(res.join('\n'));await b.close();process.exit(res.some(r=>r.startsWith('FAIL'))?1:0)})();
