// Schulen in Stufen 1 bis 5 mit Farbe auf der Gemeindeseite (Luca 29.12.2026): Stufe stimmt mit data/schools.json, Lücken als «keine Angabe», Stadt Zürich ohne Stufe bei der Klassengrösse, alle Sprachen, kaputte Daten zeigen nichts.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_schulen_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Schulen','Stufe 5 von 5','ab 30 %','keine Angabe','Schulkreis'],en:['Schools','Level 5 of 5','30% or more',null,'school district'],fr:['Écoles','Niveau 5 sur 5','30 % ou plus',null,'arrondissement'],it:['Scuole','Livello 5 su 5','30 % o più',null,'circondario'],es:['Escuelas','Nivel 5 de 5','30 % o más',null,'distrito']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const [w,dark] of [[320,0],[390,1]]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',colorScheme:dark?'dark':'light'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);
  const open=async x=>{await p.goto(URL+'?x='+x+'#gemeinde/'+x);await p.waitForSelector('#schulen:not([hidden])');return p.evaluate(()=>({txt:document.querySelector('#schulen').innerText,sc:[...document.querySelectorAll('#schulen .sc')].map(e=>[e.getAttribute('aria-label'),e.querySelector('[class]').textContent,e.querySelectorAll('[class]').length,getComputedStyle(e.querySelector('[class]')).backgroundColor])}))};
  const D=await (await c.request.get(URL+'data/schools.json')).json();
  // Erlenbach: höchste Quote (Stufe 5), Klassen 21 bis 23 (Stufe 4)
  const e=await open('151');ok(D.byBfs['151'].m===5&&D.byBfs['151'].k===4,t+'Daten Erlenbach');ok(e.txt.includes(W[l][0])&&e.txt.includes(W[l][2]),t+'Text '+e.txt);
  ok(e.sc.length===2&&e.sc[0][0]===W[l][1]&&e.sc[0][1]==='5'&&e.sc[1][1]==='4'&&e.sc.every(x=>x[2]===1)&&e.sc[0][3]!==e.sc[1][3],t+'Stufen '+JSON.stringify(e.sc));
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('#schulen .sr')].every(r=>r.scrollWidth<=r.clientWidth+1)),t+'abgeschnitten');
  if(OUT)await p.locator('#schulen').screenshot({path:`${OUT}/schulen-${l}-${w}.png`});
  await p.click('#schulen summary');ok(await p.evaluate(l=>{const x=document.querySelector('#schulen details').innerText;return x.includes('2025')&&!/\{\d\}/.test(x)&&(l==='de'||!/Klassengrösse|Maturitätsquote|Bildungsdirektion|tiefste/.test(x))},l),t+'Info');
  const z=await open('261');ok(z.sc.length===1&&z.txt.includes(W[l][4]),t+'Stadt Zürich '+z.txt);
  const leer=Object.keys(D.byBfs).find(k=>D.byBfs[k].m==null),q=await open(leer);ok(q.sc.length===1&&(W[l][3]?q.txt.includes(W[l][3]):!q.txt.includes('keine Angabe')),t+'Lücke '+q.txt);
  ok(!err.length,t+err[0]);await c.close()}
 // Kaputte oder fremde Werte: keine Stufe, kein HTML
 const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',serviceWorkers:'block'}),p=await c.newPage();await c.route('**/*',r=>r.request().url().includes('schools.json')?r.fulfill({json:{meta:{year:2025},byBfs:{151:{m:'<img src=x>',k:9}}}}):r.request().url().startsWith(URL)?r.continue():r.abort());
 await p.goto(URL+'#gemeinde/151');await p.waitForSelector('#schulen:not([hidden])');ok(await p.evaluate(()=>!document.querySelector('#schulen img,#schulen .sc')),'kaputte Werte');
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
