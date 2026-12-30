// «Was muss erfüllt sein?»: freiwillige Grenzen blenden Gemeinden aus; nichts ist vorgewählt (Luca 29.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_filter_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Was muss erfüllt sein?','Nur mit: '],en:['What is a must?','Only with: '],fr:['Qu’est-ce qui est indispensable ?','Seulement avec : '],it:['Che cosa è indispensabile?','Solo con: '],es:['¿Qué es imprescindible?','Solo con: ']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const lauf=async(l,w)=>{const c=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:OUT?2:1,locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',colorScheme:w===320?'dark':'light'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');await p.waitForFunction(()=>SCHOK);
  const start=(o={})=>p.evaluate(o=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:3000000,inc:2000000,pri:['price'],w:{price:2}},o);save();location.hash='';},o).then(()=>p.waitForSelector('#intro .kin')).then(()=>p.evaluate(()=>{location.hash='filter'})).then(()=>p.waitForSelector('#klim input'));
  const pick=(k,v)=>p.$eval(`[name="kf-${k}"]`,(e,[k,v])=>{const i=LIMS[k].indexOf(v)+1;e.value=k==="tax"?LIMS[k].length-i:i;e.dispatchEvent(new Event('input',{bubbles:true}))},[k,v]),num=()=>p.$eval('#show',e=>+(e.textContent.match(/\d+/)||[0])[0]);
  await start();const all=await num();
  const g=await p.evaluate(()=>{const s=document.querySelector('#klim');return{h:s.querySelector('h2').textContent,aus:[...s.querySelectorAll('input')].every(e=>e.value===(e.name==='kf-tax'?e.max:'0'))&&!s.querySelector('output.on'),z:s.querySelectorAll('input[type=range]').length,nach:s.previousElementSibling.matches('.kgw'),eng:[...s.querySelectorAll('span,b')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),breit:document.documentElement.scrollWidth<=innerWidth+1}});
  ok(g.h===W[l][0]&&g.aus&&g.z===3&&g.nach&&!g.eng.length&&g.breit,t+'Bereich '+JSON.stringify(g));
  await pick('tax',100);const a=await num();await pick('growth',3);const d=await num();await pick('mat',20);const e=await num(),e0=e;ok(all>a&&a>d&&d>=e&&e>0,t+'jede Grenze blendet weiter aus '+[all,a,d,e]);
  // Regler: Griff mit dem Finger/der Maus ziehen, Wert steht daneben, Tasten gehen auch
  {const e=p.locator('[name="kf-tax"]'),B=async()=>{await e.scrollIntoViewIfNeeded();return e.boundingBox()},V=()=>p.evaluate(()=>[+document.querySelector('[name="kf-tax"]').value,document.querySelector('#kfo-tax').textContent,document.querySelector('[name="kf-tax"]').getAttribute('aria-valuetext'),S.q.lim&&S.q.lim.tax]);await pick('tax',0);const x=await B();await p.mouse.move(x.x+x.width-16,x.y+x.height/2);await p.mouse.down();await p.mouse.move(x.x+x.width*.6,x.y+x.height/2,{steps:6});await p.mouse.up();const v=await V();ok(v[0]>25&&v[0]<37&&v[1]===v[2]&&v[1].includes(String(v[3]))&&x.height>=44,t+'ziehen '+v);await e.press('ArrowRight');const y=await V();ok(y[3]===v[3]+1,t+'Pfeiltaste: rechts = grössere Zahl '+y);await e.press('Home');ok((await V())[3]===75,t+'ganz links 75');await e.press('End');ok((await V())[3]==null,t+'ganz rechts Aus');await pick('tax',100);ok(await num()===e0,t+'zurück auf 100')}
  if(OUT)await(await p.$('#klim')).screenshot({path:`${OUT}/filter-${l}-${w}.png`});
  await p.click('#show');await p.waitForSelector('#lres .kg');
  const r=await p.evaluate(()=>{const B=compute().ok.map(x=>x.b);return{n:B.length,c:document.querySelectorAll('#lres .kgv .kg').length,ok:B.every(b=>{const m=DATA.m[b];return m.tax<=100&&Math.round(m.sm)>=20&&gShow(m,'etw').pa>=3}),
    alle:Object.keys(DATA.m).filter(b=>{const m=DATA.m[b],x=gShow(m,'etw');return m.tax<=100&&m.sm&&Math.round(m.sm)>=20&&x&&Math.round(x.pa*10)/10>=3&&latest(m,'etw')}).length,t:document.querySelector('#lflt').textContent,breit:document.documentElement.scrollWidth<=innerWidth+1}});
  ok(r.n===e&&r.c===e&&r.ok&&r.alle===e&&r.breit,t+'Resultate '+JSON.stringify(r)+' erwartet '+e);ok(r.t.startsWith(W[l][1])&&r.t.split(' · ').length===3,t+'Hinweis '+r.t);
  if(OUT)await p.screenshot({path:`${OUT}/resultate-${l}-${w}.png`});
  // bleibt nach dem Neuladen; «Aus» zeigt wieder alles
  await p.reload();await p.waitForSelector('#lflt');await p.evaluate(()=>{location.hash='filter'});await p.waitForSelector('#klim input');ok(await num()===e,t+'nach Neuladen');
  for(const k of ['tax','growth','mat'])await pick(k,0);ok(await num()===all,t+'Aus zeigt wieder alle');
  if(l==='de'&&w===390){
   // Kein Treffer: Zurücksetzen hilft
   await start({eq:300000,inc:180000});ok(await num()>0,t+'Ausgangslage hat Treffer');await pick('tax',90);await pick('mat',30);ok(await num()===0,t+'kein Treffer');await p.click('#show');await p.waitForSelector('.alts .alt',{timeout:8000});const z=p.locator('.alt',{hasText:'Filter zurücksetzen'});ok(await z.count()===1,t+'Zurücksetzen angeboten');await z.click();await p.waitForSelector('#lres .kg');ok(!(await p.$('#lflt')),t+'Filter weg');
   await p.evaluate(()=>{location.hash='filter'});await p.waitForSelector('#klim input');ok(await p.evaluate(()=>[...document.querySelectorAll('#klim input')].every(e=>e.value===(e.name==='kf-tax'?e.max:'0'))),t+'Filterseite auch zurückgesetzt');
   // Vermieten: Wachstum und Mietrendite; Mieten: Steuerfuss und Matura. Grenzen einer anderen Sicht wirken nicht unsichtbar
   await start();await pick('tax',90);await p.click('[data-do="use:inv"]');const names=()=>p.evaluate(()=>[...new Set([...document.querySelectorAll('#klim input')].map(e=>e.name.slice(3)))].join());ok(await names()==='growth,ry',t+'Vermieten');ok(await p.evaluate(()=>!S.q.lim),t+'Steuergrenze gilt nicht beim Vermieten');
   const i0=await num();await pick('ry',2);ok(await num()<i0&&await p.evaluate(()=>compute().ok.every(x=>Math.round(yMap()[x.b].y*10)/10>=2)),t+'Mietrendite');
   await p.click('[data-do="goal:rent"]');await p.waitForFunction(()=>document.querySelector('[name="kf-tax"]'));ok(await names()==='tax,mat',t+'Mieten');
   // gespeicherte Werte: nur sichtbare Stufen
   ok(await p.evaluate(()=>{const q=x=>cleanQ(Object.assign({},DEF,{path:'live',focus:'afford',lim:x})).lim;return q({tax:80}).tax===80&&q({tax:80.5})===null&&q({tax:20})===null&&q('<img>')===null&&q({tax:'100'})===null&&q({ry:2})===null&&q({tax:100,x:1}).tax===100&&Object.keys(q({tax:100,x:1})).length===1}),t+'gespeicherte Werte geprüft')}
  ok(!err.length,t+err[0]);await c.close()};
 // zwei Breiten gleichzeitig, damit der Test schnell bleibt
 for(const l of Object.keys(W))await Promise.all([320,390].map(w=>lauf(l,w)));
 // Ohne Schuldatei leert die Matura-Grenze die Liste nicht
 {const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',serviceWorkers:'block'}),p=await c.newPage();await c.route('**/*',r=>r.request().url().includes('schools.json')||!r.request().url().startsWith(URL)?r.abort():r.continue());await p.goto(URL);await p.waitForSelector('#intro .kin');
  ok(await p.evaluate(()=>{const n=l=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:3000000,inc:2000000,lim:l});return compute().ok.length};return n({mat:30})===n(null)&&n(null)>20}),'ohne Schuldatei');await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.message);process.exit(1)});
