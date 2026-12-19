// Checks travel texts for "your places" and the remove-place button in DE/FR/IT/RM/EN (ChatGPT 18.12.2026 05:08). Leaflet is stubbed, other hosts blocked.
// URL=http://localhost:8765/ node uat/app_places_i18n_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const EXP={de:[/km bis Eltern & Co/,/km bis Ort · \d+ km bis Arbeit$/,'Ort entfernen'],fr:[/km jusqu’à Eltern & Co/,/km jusqu’à lieu · \d+ km jusqu’à Travail$/,'Retirer le lieu'],
  it:[/km fino a Eltern & Co/,/km fino a luogo · \d+ km fino a Lavoro$/,'Rimuovi luogo'],rm:[/km bis Eltern & Co/,/km bis Ort · \d+ km bis Arbeit$/,'Ort entfernen'],en:[/km to Eltern & Co/,/km to place · \d+ km to Work$/,'Remove place']};
const WORK={de:'Arbeit',fr:'Travail',it:'Lavoro',rm:'Arbeit',en:'Work'};
for(const lang of Object.keys(EXP)){
  const ctx=await b.newContext({viewport:{width:390,height:844},locale:'de-CH'});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.route(/unpkg\.com.*leaflet.*\.js/,r=>r.fulfill({contentType:'text/javascript',body:`window.L=new Proxy(function(){},{get:(t,k)=>k==='version'?'1.9.4':(function f(){return new Proxy(f,{get:(t2,k2)=>k2==='then'?undefined:f, apply:()=>new Proxy(f,{get:()=>f})})})(), apply:()=>({})});`}));
  await p.route(u=>!/localhost/.test(u.href)&&!/unpkg.*leaflet/.test(u.href),r=>r.abort());
  await p.addInitScript(l=>{localStorage.setItem('apurion.lang',l);localStorage.setItem('apurion.places',JSON.stringify([
    {label:'Eltern & Co',mode:'km',limit:60,lat:47.5,lon:8.72,q:'Winterthur'},{label:'',mode:'km',limit:60,lat:47.37,lon:8.54,q:'Zürich'},{label:'Work',mode:'km',limit:60,lat:47.37,lon:8.54,q:'Zürich'}]))},lang);
  await p.goto(process.env.URL+'app.html');await p.waitForFunction(()=>typeof D!=='undefined'&&D&&D.geo,{timeout:30000});await p.waitForTimeout(800);
  const t=await p.evaluate(async()=>{setMode('expert');placesUI();render();const bfs=D.geo.features[0].id;const pc=placeCheck(bfs);
    const box=document.createElement('p');box.id='t1';box.innerHTML=pc.txt.join(' · ');document.body.appendChild(box);
    const c=cardData(bfs);const n=document.createElement('p');n.id='t2';n.innerHTML=c.note;document.body.appendChild(n);
    const m=document.createElement('p');m.id='t3';m.innerHTML=["12 min by car to","35 min by public transport to"].map(x=>"<span>"+x+" <span translate='no'>Eltern &amp; Co</span></span>").join(' · ');document.body.appendChild(m);
    await new Promise(r=>setTimeout(r,300));return [box.textContent,n.textContent,pc.txt[0],m.textContent]});
  const [e1,e2,e3]=EXP[lang];
  ok(e1.test(t[0])&&e2.test(t[0]),lang+' travel texts: '+t[0]);
  ok(e1.test(t[1]),lang+' card note: '+t[1]);
  ok(t[3]!=="12 min by car to Eltern & Co · 35 min by public transport to Eltern & Co"||lang==='en',lang+' car / public transport templates: '+t[3]);
  ok(/&amp;/.test(t[2])&&!/<span translate='no'>Eltern & Co/.test(t[2]),lang+' place name escaped in HTML');
  // the controls panel is hidden in this test state; show it so the accessibility tree includes the place list
  await p.evaluate(()=>{let e=document.querySelector('#placeList');while(e&&e!==document.body){if(getComputedStyle(e).display==='none')e.style.setProperty('display','block','important');e=e.parentElement}});
  const names=await p.evaluate(()=>[...document.querySelectorAll('#placeList .pl-del')].map(x=>x.textContent));
  const named=await p.getByRole('button',{name:e3+' Eltern & Co',exact:true}).count(),unnamed=await p.getByRole('button',{name:e3,exact:true}).count();
  ok(await p.getByRole('button',{name:e3+' '+WORK[lang],exact:true}).count()===1,lang+' remove button of the assistant place "Work" translated');
  ok(named===1&&unnamed===1,lang+' remove buttons by accessible name: '+JSON.stringify(names));
  // rename the place: accessible name follows without redraw; then remove via click on the visible ✕
  await p.evaluate(()=>{const i=document.querySelector('#placeList .place[data-i="0"] .pl-label');i.value='Büro';i.dispatchEvent(new Event('input',{bubbles:true}))});await p.waitForTimeout(500);
  ok(await p.getByRole('button',{name:e3+' Büro',exact:true}).count()===1,lang+' accessible name follows renamed place');
  await p.evaluate(()=>{document.querySelector('#placeList .place[data-i="0"] .pl-del span[aria-hidden]').click()});await p.waitForTimeout(300);
  ok(await p.evaluate(()=>places.length===2&&document.querySelectorAll('#placeList .place').length===2),lang+' click on ✕ removes the place');
  ok(errs.length===0,lang+' no page errors '+errs.join(' | '));await ctx.close()}
console.log(res.join('\n'));await b.close();process.exit(res.some(r=>r.startsWith('FAIL'))?1:0)})();
