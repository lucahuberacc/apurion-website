// Checks three more places where typed or looked-up names reach HTML (ChatGPT 18.12.2026 06:59):
// 1) the sort explanation "Shortest travel time to <place>", 2) address suggestions from the geocoder and the found
// place in the guide, 3) input fields keep their value unchanged after a redraw (&, apostrophe, quote, "&amp;").
// The geocoder is simulated; Leaflet is stubbed, other hosts blocked.
// URL=http://localhost:8765/ node uat/app_input_escape_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const LAB='A & B<img src=x id=pwn>';
const RT='R &amp; D \'x\' "y" <b>';
// geocoder label: the page reads it as plain text (tags dropped, entities decoded) and must show the decoded text as text
const GEO='8000 Zü&lt;img src=x id=pwn2&gt;rich';
const ctx=await b.newContext({viewport:{width:390,height:844}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(u=>!/localhost/.test(u.href),r=>r.abort());
await p.route(/unpkg\.com.*leaflet.*\.js/,r=>r.fulfill({contentType:'text/javascript',body:`window.L=new Proxy(function(){},{get:(t,k)=>k==='version'?'1.9.4':(function f(){return new Proxy(f,{get:(t2,k2)=>k2==='then'?undefined:f, apply:()=>new Proxy(f,{get:()=>f})})})(), apply:()=>({})});`}));
await p.route(/api3\.geo\.admin\.ch/,r=>r.fulfill({contentType:'application/json',headers:{'access-control-allow-origin':'*'},
  body:JSON.stringify({results:[{attrs:{label:GEO,lat:47.37,lon:8.54}},{attrs:{label:'<b>Bad</b> coords',lat:'x" onmouseover="1',lon:8}}]})}));
await p.addInitScript(([l,rt])=>{localStorage.setItem('apurion.lang','en');localStorage.setItem('apurion.places',JSON.stringify([
  {label:l,mode:'km',limit:500,soft:true,lat:47.37,lon:8.54,q:rt}]))},[LAB,RT]);
await p.goto(process.env.URL+'app.html');await p.waitForFunction(()=>typeof D!=='undefined'&&D&&D.geo,{timeout:30000});await p.waitForTimeout(800);

// 1) sort explanation
const r1=await p.evaluate(()=>{setMode('expert');placesUI();const sel=document.getElementById('fWork');sel.value='0';
  document.getElementById('fSort').value='time';const fm=document.getElementById('fMax');fm.value=fm.max;render();const w=document.getElementById('rankWhy');
  return {txt:w.textContent,pwn:document.querySelectorAll('img#pwn').length}});
ok(r1.txt.includes('Shortest travel time to A & B<img src=x id=pwn> first.'),'sort explanation shows the name as text: '+JSON.stringify(r1.txt.slice(0,120)));
ok(r1.pwn===0,'no injected img in the sort explanation ('+r1.pwn+')');

// 3a) input fields in "your places" keep their value
const r3=await p.evaluate(()=>{placesUI();const row=document.querySelector('#placeList .place');
  return {label:row.querySelector('.pl-label').value,q:row.querySelector('.pl-q').value}});
ok(r3.label===LAB,'place name field unchanged after redraw: '+JSON.stringify(r3.label));
ok(r3.q===RT,'address field unchanged after redraw: '+JSON.stringify(r3.q));

// 2) geocoder suggestions and found place in the guide (step 3)
await p.evaluate(rt=>{G.work='addr';G.wq=rt;G.wlat=null;G.nq='';G.nlat=null;G.nlabel='';G.step=3;setMode('guide');guideUI()},RT);
const r3b=await p.evaluate(()=>document.getElementById('gWq').value);
ok(r3b===RT,'workplace field in the guide unchanged after redraw: '+JSON.stringify(r3b));
await p.evaluate(()=>{const i=document.getElementById('gNq');i.dispatchEvent(new FocusEvent('focusin',{bubbles:true}));i.value='Zür';i.dispatchEvent(new Event('input',{bubbles:true}))});await p.waitForSelector('#gNs:not(.hide) div',{state:'attached',timeout:5000});
const r2=await p.evaluate(()=>{const box=document.getElementById('gNs');const d=[...box.querySelectorAll('div')];
  return {n:d.length,txt:d.map(x=>x.textContent),l:d.map(x=>x.dataset.l),pwn:document.querySelectorAll('#pwn2').length,
    attrs:d.map(x=>[...x.attributes].map(a=>a.name))}});
ok(r2.n===1,'suggestion with non-numeric coordinates dropped ('+r2.n+' shown)');
ok(r2.txt[0]==='8000 Zü<img src=x id=pwn2>rich','suggestion shows the decoded label as text: '+JSON.stringify(r2.txt[0]));
ok(r2.l[0]==='8000 Zü<img src=x id=pwn2>rich','data-l keeps the label unchanged: '+JSON.stringify(r2.l[0]));
ok(!r2.attrs.flat().includes('onmouseover'),'no injected attributes in suggestions');
await p.evaluate(()=>document.querySelector('#gNs div').click());await p.waitForTimeout(200);
const r2b=await p.evaluate(()=>({nl:G.nlabel,ok:(document.querySelector('#guide .pl-ok')||{}).textContent,pwn:document.querySelectorAll('#pwn2').length,nq:document.getElementById('gNq').value}));
ok(r2b.pwn===0,'no injected img after picking the suggestion ('+r2b.pwn+')');
ok(r2b.ok==='✓ Zü<img src=x id=pwn2>rich','found place shown as text: '+JSON.stringify(r2b.ok));
ok(r2b.nq==='8000 Zü<img src=x id=pwn2>rich','address field in the guide keeps the picked label: '+JSON.stringify(r2b.nq));
ok(errs.length===0,'no page errors '+errs.join(' | '));await ctx.close();
console.log(res.join('\n'));await b.close();process.exit(res.some(r=>r.startsWith('FAIL'))?1:0)})();
