// Schulen in Stufen 1 bis 5 mit Farbe auf der Gemeindeseite (Luca 29.12.2026): Stufe stimmt mit data/schools.json, Lücken als «keine Angabe», nirgends mehr Klassengrösse, alle Sprachen, kaputte Daten zeigen nichts.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_schulen_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Schulen','Stufe 5 von 5','ab 30 %','keine Angabe'],en:['Schools','Level 5 of 5','30% or more',null],fr:['Écoles','Niveau 5 sur 5','30 % ou plus',null],it:['Scuole','Livello 5 su 5','30 % o più',null],es:['Escuelas','Nivel 5 de 5','30 % o más',null]};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const [w,dark] of [[320,0],[390,1]]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',colorScheme:dark?'dark':'light'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);
  const open=async x=>{await p.goto(URL+'?x='+x+'#gemeinde/'+x);await p.waitForSelector('#schulen:not([hidden])');return p.evaluate(()=>({txt:document.querySelector('#schulen').innerText,sc:[...document.querySelectorAll('#schulen .sc')].map(e=>[e.getAttribute('aria-label'),e.querySelector('[class]').textContent,e.querySelectorAll('[class]').length,getComputedStyle(e.querySelector('[class]')).backgroundColor])}))};
  const D=await (await c.request.get(URL+'data/schools.json')).json();
  // Erlenbach: höchste Quote (Stufe 5)
  const e=await open('151');ok(D.byBfs['151'].m===5&&Object.values(D.byBfs).every(x=>!('k' in x)),t+'Daten Erlenbach');ok(({de:/Maturaabschluss/,en:/University entrance/,fr:/université/,it:/università/,es:/universidad/})[l].test(e.txt.replace(/\u00ad/g,''))&&e.txt.includes(W[l][0])&&e.txt.includes(W[l][2]),t+'Text '+e.txt);
  ok(e.sc.length===1&&e.sc[0][0]===W[l][1]&&e.sc[0][1]==='5'&&e.sc[0][2]===1,t+'Stufen '+JSON.stringify(e.sc));
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('#schulen .sr')].every(r=>r.scrollWidth<=r.clientWidth+1)),t+'abgeschnitten');
  if(OUT)await p.locator('#schulen').screenshot({path:`${OUT}/schulen-${l}-${w}.png`});
  await p.click('#schulen summary');ok(await p.evaluate(l=>{const x=document.querySelector('#schulen details').innerText;return x.includes('2025')&&!/\{\d\}/.test(x)&&(l==='de'||!/Maturaab|Abschluss|Bildungsdirektion|tiefste/.test(x))},l),t+'Info');
  const z=await open('261');ok(z.sc.length===1&&z.sc[0][1]==='4'&&z.sc[0][3]!==e.sc[0][3]&&!/Klasse|class/i.test(z.txt),t+'Stadt Zürich '+z.txt);
  const leer=Object.keys(D.byBfs).find(k=>D.byBfs[k].m==null),q=await open(leer);ok(q.sc.length===0&&(W[l][3]?q.txt.includes(W[l][3]):!q.txt.includes('keine Angabe')),t+'Lücke '+q.txt);
  // Filter wie Steuern: Maturaabschluss gewichtbar, blendet nichts aus, ohne Angabe ans Ende mit Hinweis
  for(const rent of [0,1]){await p.evaluate(r=>{S.q=Object.assign({},DEF,{path:'live',focus:r?'rent':'afford',eq:3000000,inc:2000000,rmax:9000,pri:['price'],w:{price:1}});S.sort=qSort(S.q);save();location.hash='';location.hash='suche'},rent);await p.waitForSelector('.kgw [name=kw-mat]');
   const n0=await p.evaluate(()=>compute().ok.length),set=async(k,v)=>p.locator(`.kgw [name=kw-${k}][value="${v}"]`).check({force:true});await set('mat',3);await set('price',0);
   ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('.kgw>div>b')].every(e=>e.scrollWidth<=e.clientWidth+1)),t+'Filter abgeschnitten');if(OUT&&!rent)await p.locator('.kgw').screenshot({path:`${OUT}/filter-${l}-${w}.png`});
   const m=await p.evaluate(()=>({q:S.q.pri.join(),s:S.sort,L:compute().ok.map(x=>x.m.sm)}));const da=m.L.filter(x=>x!=null);ok(m.q==='mat'&&m.s==='mix'&&m.L.length===n0&&da.every((x,i)=>!i||x<=da[i-1])&&m.L.slice(0,da.length).every(x=>x!=null),t+rent+' Matura '+JSON.stringify(m));
   ok(!(await p.$('[name=kw-kl]')),t+'keine Klassen im Filter');await set('mat',2);if(!rent)await set('price',1);await p.evaluate(()=>{location.hash='liste'});await p.waitForSelector('.kg');const g=await p.evaluate(()=>({a:document.querySelector('.kg').innerText,nd:[...document.querySelectorAll('.kg')].filter(e=>e.querySelector('.nd')).length,leer:compute().ok.filter(x=>x.m.sm==null).length,breit:document.documentElement.scrollWidth<=innerWidth+1}));
   ok(g.breit&&g.nd===g.leer&&(l==='de'?/Maturaabschluss/.test(g.a):!/Maturaab|keine Angabe/.test(g.a)),t+rent+' Liste '+JSON.stringify(g));if(OUT&&!rent)await p.locator('.kg').first().screenshot({path:`${OUT}/karte-${l}-${w}.png`});
   await p.evaluate(()=>{S.saved=['151','261','230'];save();location.hash='favoriten';vFav()});await p.waitForSelector('.nzr');ok(await p.evaluate(l=>{const x=document.querySelector('#view').textContent,b=[...document.querySelectorAll('.nzt')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth});return b&&document.documentElement.scrollWidth<=innerWidth+1&&!/undefined|NaN/.test(x)&&(l==='de'||!/Maturaab|Schulen/.test(x))},l),t+rent+' Favoriten');if(OUT&&!rent)await p.screenshot({path:`${OUT}/fav-${l}-${w}.png`,fullPage:true});
   await p.evaluate(()=>{S.saved=[];save()})}
  // Vermieten: keine Schulen im Filter
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'inv',focus:'ret',pri:['growth','ry','mat'],w:{growth:2,ry:2,mat:3}});S.q=cleanQ(S.q);save();location.hash='suche'});await p.waitForSelector('.kgw [name=kw-ry]');ok(await p.evaluate(()=>!document.querySelector('[name=kw-mat]')&&!schW(S.q).length&&!S.q.pri.includes('mat')),t+'Vermieten ohne Schulen');
  ok(!err.length,t+err[0]);await c.close()}
 // Kaputte oder fremde Werte: keine Stufe, kein HTML
 const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',serviceWorkers:'block'}),p=await c.newPage();await c.route('**/*',r=>r.request().url().includes('schools.json')?r.fulfill({json:{meta:{year:2025},byBfs:{151:{m:'<img src=x>'}}}}):r.request().url().startsWith(URL)?r.continue():r.abort());
 await p.goto(URL+'#gemeinde/151');await p.waitForSelector('#schulen:not([hidden])');ok(await p.evaluate(()=>!document.querySelector('#schulen img,#schulen .sc')),'kaputte Werte');
 // Datei fehlt: Suche läuft trotzdem
 {const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',serviceWorkers:'block'}),p=await c.newPage();await c.route('**/*',r=>r.request().url().includes('schools.json')||!r.request().url().startsWith(URL)?r.abort():r.continue());await p.goto(URL);await p.waitForSelector('#intro .kin');ok(await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:3000000,inc:2000000,pri:['price','mat'],w:{price:1,mat:3}});S.sort=qSort(S.q);return compute().ok.length>20}),'ohne schools.json')}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
