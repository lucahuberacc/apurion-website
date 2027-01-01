// Verlauf des Steuerfusses (Wunsch Luca 1.1.2027): Kachel «Steuerfuss» öffnet ein Blatt mit Stufenlinie, Median und Veränderung in Worten.
// Aargau vergleicht ab 2018 (Abtausch von 3 Punkten zwischen Kanton und Gemeinden), fusionierte Gemeinden behalten ihre Lücke.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_steuerverlauf_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const SAY={de:['Seit 2018: 4 Punkte tiefer','Seit 2012: 4 Punkte tiefer','Steuersenkung'],en:['Since 2018: 4 points lower','Since 2012: 4 points lower','tax cut'],fr:['Depuis 2018 : 4 points de moins','Depuis 2012 : 4 points de moins','baisse d’impôt'],
 it:['Dal 2018: 4 punti in meno','Dal 2012: 4 punti in meno','riduzione delle imposte'],es:['Desde 2018: 4 puntos menos','Desde 2012: 4 puntos menos','bajada de impuestos']};
const ZU={de:['2020 kam Schinznach-Bad dazu, 2026 Villnachern.','2019 kam Attelwil dazu.','damalige Gebiet'],en:['Schinznach-Bad joined in 2020, Villnachern in 2026.','Attelwil joined in 2019.','area at that time'],fr:['Schinznach-Bad a rejoint la commune en 2020, Villnachern en 2026.','Attelwil a rejoint la commune en 2019.','territoire de l’époque'],
 it:['Schinznach-Bad si è aggiunto nel 2020, Villnachern nel 2026.','Attelwil si è aggiunto nel 2019.','territorio di allora'],es:['Schinznach-Bad se incorporó en 2020, Villnachern en 2026.','Attelwil se incorporó en 2019.','territorio de entonces']};
const DE=/(?<![\p{L}])(und|der|die|das|für|ohne|Gemeinde|Gemeinden|Punkte|tiefer|Kanton|Steuerfuss|Verlauf|Quellen|Jahr)(?![\p{L}])/u,low=s=>s.replace(/[\u00a0\u202f]/g,' ');
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const open=async(l,w,o={})=>{const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',deviceScaleFactor:OUT?2:1}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));p.setDefaultTimeout(10000);
  await c.route('**/*',r=>{const u=r.request().url();return !u.startsWith(URL)||o.weg&&/data\/steuer_/.test(u)?(o.weg===404?r.fulfill({status:404,body:'x'}):r.abort()):r.continue()});
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');
  const to=async(g,q)=>{await p.evaluate(async([g,q])=>{S.q=Object.assign({},DEF,q);S.q.canton=isAgB(g)?'ag':'zh';if(isAgB(g))await agLoad();save();if(location.hash==='#gemeinde/'+g)route();else location.hash='gemeinde/'+g},[g,q||{path:'live',focus:'afford',eq:300000,inc:150000}]);
    await p.waitForFunction(g=>document.querySelector('.gd .stl[data-stv="'+g+'"]'),g)};
  const tap=async()=>{await p.click('.g3 [data-stv]');await p.waitForSelector('.stc,#stb p');await p.waitForFunction(()=>Math.abs(document.getElementById('lsheet').getBoundingClientRect().bottom-innerHeight)<1)};
  return{c,p,err,to,tap}};
 const see=p=>p.evaluate(()=>{const s=document.getElementById('lsheet'),R=s.getBoundingClientRect(),v=s.querySelector('svg.stc');return{t:s.innerText,all:s.textContent,aria:v&&v.getAttribute('aria-label'),wide:document.documentElement.scrollWidth-innerWidth,sw:s.scrollWidth-s.clientWidth,top:R.top,bot:R.bottom-innerHeight,
   svg:v?[...v.querySelectorAll('text')].every(e=>{const a=e.getBBox(),W=v.viewBox.baseVal;return a.x>=-.5&&a.x+a.width<=W.width+.5&&a.y>=-.5&&a.y+a.height<=W.height+.5}):null,
   rows:Object.fromEntries([...s.querySelectorAll('tbody tr')].map(r=>[r.cells[0].textContent,[r.cells[1].textContent,r.cells[2].textContent].map(x=>x.replace(/\u00a0/g,' '))])),paths:[...s.querySelectorAll('path')].map(e=>e.getAttribute('d')),
   small:[...s.querySelectorAll('button,summary')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().height<43.5).length,links:[...s.querySelectorAll('a')].every(a=>a.href.startsWith('https://')&&a.rel==='noopener')}});
 await Promise.all(Object.keys(SAY).map(async l=>{for(const w of [320,390,1280]){const t=l+' '+w+' ',{c,p,err,to,tap}=await open(l,w);
  await to('4239');
  const k=await p.evaluate(()=>{const e=document.querySelector('.g3 [data-stv]'),r=e.getBoundingClientRect(),g=document.querySelector('.g3');return{h:r.height,w:r.width,tag:e.tagName,pop:e.getAttribute('aria-haspopup'),txt:e.textContent,hint:e.querySelector('em').getClientRects().length,cut:[...g.querySelectorAll('*')].filter(x=>x.clientWidth&&x.scrollWidth>x.clientWidth+1&&!x.closest('svg')).map(x=>x.textContent),same:new Set([...g.children].map(x=>Math.round(x.getBoundingClientRect().height))).size}});
  ok(k.h>=44&&k.w>=44&&k.tag==='BUTTON'&&k.pop==='dialog'&&k.hint&&/98/.test(k.txt),t+'Kachel '+JSON.stringify(k));ok(!k.cut.length&&k.same===1,t+'Kachel abgeschnitten oder ungleich '+k.cut);
  await tap();let r=await see(p);
  ok(low(r.t).includes(SAY[l][0])&&low(r.t).includes('98 %'),t+'Sins '+r.t.slice(0,200));ok(low(r.t).includes(SAY[l][2])&&/109.%/.test(r.t)&&/112.%/.test(r.t),t+'Abtausch 2018 erklärt');ok(low(r.aria).includes(SAY[l][0]),t+'Screenreader '+r.aria);
  ok(r.rows['2017'][0]==='105 %'&&r.rows['2018'][0]==='102 %'&&r.rows['2023'][0]==='98 %'&&r.rows['2026'][1]==='108 %',t+'Werte Sins '+JSON.stringify(r.rows));ok(/111.%/.test(r.all)&&/103.%/.test(r.all),t+'Kantonssteuerfuss 2025 und 2026');
  ok(r.svg&&r.wide<=0&&r.sw<=0&&r.top>=0&&Math.abs(r.bot)<1&&!r.small,t+'Layout '+JSON.stringify([r.svg,r.wide,r.sw,r.top,r.bot,r.small]));ok(r.links,t+'Links');
  await p.click('#lsheet summary');await p.waitForTimeout(60);r=await see(p);ok(r.top>=0&&r.sw<=0&&r.wide<=0,t+'Info offen passt nicht');if(l!=='de'){const x=r.t.split('\n').filter(z=>DE.test(z));ok(!x.length,t+'deutsch: '+x.slice(0,3))}
  if(OUT&&w===390)await p.screenshot({path:`${OUT}/sins-info-${l}.png`});
  await p.keyboard.press('Escape');ok(await p.evaluate(()=>!document.getElementById('lsheet')&&!document.getElementById('lback')&&!!document.activeElement.dataset.stv),t+'Escape schliesst, Fokus zurück');
  await p.keyboard.press('Enter');await p.waitForSelector('.stc');for(let i=0;i<9;i++)await p.keyboard.press('Tab');ok(await p.evaluate(()=>!!document.activeElement.closest('#lsheet')),t+'Tastatur bleibt im Blatt');await p.click('#lx2');
  if(OUT&&w!==320){await p.screenshot({path:`${OUT}/kachel-${w}-${l}.png`});await tap();await p.waitForTimeout(400);await p.screenshot({path:`${OUT}/sins-${w}-${l}.png`});await p.click('#lx2')}
  /* Zurzach: seit 2022, davor Lücke in Linie und Tabelle */
  await to('4324');await tap();r=await see(p);ok(r.rows['2021'][0]==='–'&&r.rows['2022'][0]==='115 %'&&/2022/.test(r.t)&&!low(r.t).includes(SAY[l][2]),t+'Zurzach '+r.t.slice(0,260));ok((r.paths[1].match(/H/g)||[]).length===5&&(r.paths[0].match(/H/g)||[]).length===17,t+'Zurzach Linie '+r.paths[1]);
  if(OUT&&w===390)await p.screenshot({path:`${OUT}/zurzach-${l}.png`});
  /* Zurück schliesst das Blatt */
  await p.goBack();await p.waitForFunction(()=>!document.getElementById('lsheet'));
  /* Eingemeindung: Linie läuft durch, Hinweis direkt beim Trendsatz (über der Grafik), Ring im Jahr; 2014 steht er unter der Grafik */
  for(const [g,say,ringe,oben] of [['4095',ZU[l][0],2,1],['4281',ZU[l][1],1,1],['4063','2014',1,0]]){await to(g);await tap();r=await see(p);
   const z=await p.evaluate(()=>{const e=document.querySelector('.stz'),s=document.querySelector('.stc');return{n:document.querySelectorAll('.stz').length,t:e&&e.textContent,top:e&&e.getBoundingClientRect().bottom<=s.getBoundingClientRect().top+1,r:s.querySelectorAll('.stj').length,info:!!(e&&e.closest('details'))}});
   ok(z.n===1&&z.t.includes(say)&&z.t.includes(ZU[l][2])&&z.r===ringe&&z.top===!!oben&&!z.info,t+g+' Eingemeindung '+JSON.stringify(z));ok(r.aria.includes(say)&&(r.paths[1].match(/M/g)||[]).length===1&&!Object.values(r.rows).some(x=>x[0]==='–'),t+g+' Linie oder Screenreader '+r.aria);
   ok(r.svg&&r.wide<=0&&r.sw<=0&&r.top>=0,t+g+' Layout');if(OUT&&w===390)await p.screenshot({path:`${OUT}/eingemeindet-${g}-${l}.png`});await p.click('#lx2')}
  await to('131');await tap();r=await see(p);ok(!await p.$('.stz,.stj'),t+'Adliswil ohne Hinweis');ok(low(r.t).includes(SAY[l][1])&&!low(r.t).includes(SAY[l][2])&&r.rows['2012'][0]==='108 %'&&r.rows['2026'][0]==='104 %',t+'Adliswil '+r.t.slice(0,200));ok(r.svg&&r.wide<=0&&r.sw<=0&&r.links,t+'Adliswil Layout');
  /* Jahr antippen */
  const q=await p.evaluate(()=>{const r=document.querySelector('.stc').getBoundingClientRect();return[r.left+r.width*.1,r.top+r.height/2]});await p.mouse.move(...q);ok(await p.evaluate(()=>document.getElementById('sty').textContent==='2012'&&/108/.test(document.getElementById('stv1').textContent)),t+'Jahr überfahren');await p.mouse.move(5,5);
  if(OUT&&w===390)for(const d of [0,1]){await p.evaluate(d=>document.documentElement.classList.toggle('dark',!!d),d);await p.waitForTimeout(400);await p.screenshot({path:`${OUT}/adliswil-${d?'dunkel':'hell'}-${l}.png`})}
  await p.click('#lx2');
  /* Vermieten hat keine Kachel «Steuerfuss»: Taste unter «Alle Zahlen» */
  if(l==='de'){await to('131',{path:'inv',focus:'ret',eq:900000,inc:300000});await p.waitForTimeout(200);await p.evaluate(()=>{document.querySelector('.stl').closest('details').open=true});ok(await p.evaluate(()=>document.querySelector('.stl').getBoundingClientRect().height>=44),t+'Taste unter Alle Zahlen');await p.click('.stl');await p.waitForSelector('.stc');ok(true,t);await p.keyboard.press('Escape')}
  ok(!err.length,t+err[0]);await c.close()}}));
 /* alle Gemeinden: Verlauf vorhanden, letzter Wert = angezeigter Steuerfuss, Worte passen zu den Zahlen */
 {const {c,p,err}=await open('de',390);const r=await p.evaluate(async()=>{await agLoad();const bad=[];let n=0;for(const[k,D0]of[['zh',DATZ],['ag',DATG]]){const D=await stLoad(k);for(const[b,m]of Object.entries(D0.m)){n++;const l=D&&D.of(b);if(!l||l[l.length-1]!==m.tax||D.y1!==D0.meta.taxYear){bad.push(b);continue}
    const i=l.findIndex(v=>v!=null),f=Math.max(i,k==='ag'?2018-D.y0:0),d=l[l.length-1]-l[f],s=stSay(l,D.y0,k==='ag');if(!s.includes(D.y0+f)||(d<0)!==/tiefer/.test(s)||(d>0)!==/höher/.test(s)||d&&!s.includes(' '+Math.abs(d)+' ')||l.slice(i).includes(null))bad.push(b+' '+s)}}return{n,bad}});
  ok(r.n===356&&!r.bad.length,'alle Gemeinden '+r.n+' '+r.bad.slice(0,5));ok(!err.length,'alle '+err[0]);await c.close()}
 /* Datei fehlt oder kein Netz: kurzer Satz, kein Absturz, heutiger Wert bleibt */
 for(const weg of [404,1]){const {c,p,err,to,tap}=await open('de',390,{weg});await to('131');await tap();const r=await see(p);ok(/gerade nicht verfügbar/.test(r.t)&&/104/.test(r.t)&&!r.aria&&!err.length,'Datei fehlt '+r.t+err);await p.keyboard.press('Escape');ok(await p.evaluate(()=>!document.getElementById('lsheet')),'Datei fehlt, Escape');await c.close()}
 await b.close();console.log(`${n-f}/${n} ok`);process.exit(f?1:0)})().catch(e=>{console.error(e);process.exit(1)});
