// «Gute Offerte»: Richtsatz der SNB, mit der Bundesobligation auf heute nachgeführt, minus 0.5 Punkte (Methode bei offer() in index.html). Als Schätzung von apurion erkennbar, nur 10 und 5 Jahre, nie SARON oder Variabel;
// bei fehlenden, alten oder springenden Daten steht nur der Richtsatz (Luca 30.12.2026). Feste Eingaben, weil der Daten-Bot die echten laufend erneuert.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_offerte_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Gute Offerte','Schätzung von apurion'],en:['Good offer','apurion’s estimate'],fr:['Bonne offre','estimation d’apurion'],it:['Buona offerta','stima di apurion'],es:['Buena oferta','estimación de apurion']};
const REF=['2026-10-26','2026-10-27','2026-10-28','2026-10-29','2026-10-30'],JETZT=['2026-12-21','2026-12-22','2026-12-23','2026-12-28','2026-12-29'];
const bund=(a,b,J=JETZT,F=REF)=>({now:{date:J[J.length-1],y:b},daily:Object.fromEntries([...F.map(d=>[d,a]),['2026-11-16',(a+b)/2],...J.map(d=>[d,b])])}),R0={fix10:{month:'2026-10',rate:2.09},fix5:{month:'2026-10',rate:1.9},variable:{month:'2026-10',rate:2.75}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const open=async(l,w,B,h='markt',sel='.rtk')=>{const c=await b.newContext({viewport:{width:w,height:1500},deviceScaleFactor:OUT?2:1,locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',colorScheme:w===390?'dark':'light'}),p=await c.newPage();p.err=[];p.on('pageerror',e=>p.err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  for(const [k,v] of [['rates',R0],['bund',B]])await c.route('**/data/'+k+'.json*',r=>v?r.fulfill({contentType:'application/json',body:JSON.stringify(v)}):r.abort());await p.clock.setFixedTime(new Date('2026-12-30T12:00:00Z'));await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL+'#'+h);await p.waitForSelector(sel);return p};
 const read=p=>p.evaluate(()=>({G:[...document.querySelectorAll('.rgo')].map(x=>[x.closest('.rch').querySelector('b').textContent,x.textContent]),s:document.querySelector('.rtk .rsrc').textContent,vis:[...document.querySelectorAll('.rgo'),document.querySelector('.rtk .rsrc')].every(x=>x.offsetHeight>0),wide:document.documentElement.scrollWidth>innerWidth+1,cut:[...document.querySelectorAll('.rch,.rch *')].some(x=>x.scrollWidth>x.clientWidth+1&&x.clientWidth)}));
 const z=s=>s.match(/\d+[.,]\d\d/)[0].replace(',','.');
 for(const l of Object.keys(W))for(const w of [320,390,1280]){const p=await open(l,w,bund(.51,.61)),t=l+' '+w+' ',r=await read(p);
  // von Hand: 2.09 + 0.10 − 0.5 = 1.69 → 1.70; 1.90 + 0.10 − 0.5 = 1.50
  ok(r.G.length===2&&z(r.G[0][0])==='2.09'&&z(r.G[0][1])==='1.70'&&z(r.G[1][0])==='1.90'&&z(r.G[1][1])==='1.50'&&r.G.every(x=>x[1].startsWith(W[l][0])&&x[1].includes('≈')),t+'nur 10 und 5 Jahre '+JSON.stringify(r.G));
  ok(r.s.includes(W[l][1])&&/0[.,]5/.test(r.s)&&/HypoPlus.*Comparis/.test(r.s)&&(l==='de'||!/Abzug/.test(r.s))&&/20\d\d/.test(r.s)&&r.vis&&(l==='de'||!/Schätzung|nachgeführt/.test(r.s)),t+'als Schätzung mit Datum sichtbar '+r.s);ok(!r.wide&&!r.cut&&!p.err.length,t+'Darstellung '+p.err);
  if(OUT)await(await p.$('.rtk')).screenshot({path:`${OUT}/offerte-${l}-${w}.png`});await p.context().close()}
 // Rechnung und Schutzregeln, Sollwerte von Hand
 {const p=await open('de',390,bund(.51,.61)),r=(rate,B,month='2026-10')=>p.evaluate(([o,B])=>offer(o,{bund:B}),[{month,rate},B]),alt=['2026-12-08','2026-12-09','2026-12-10','2026-12-11','2026-12-14'];
  for(const [t,ist,soll] of [
   ['Zins steigt',await r(1.55,bund(.05,.85)),1.85],['Zins fällt',await r(2.09,bund(.8,.3)),1.1],['hohe Zinsen',await r(4.5,bund(3,3.4)),4.4],
   ['negative Rendite zählt als 0',await r(1.24,bund(-.5,-.2)),.75],['über null zählt nur der Teil ab 0',await r(1.5,bund(-.4,.3)),1.3],['nie unter Bundesobligation + 0.5',await r(1.3,bund(.6,.6)),1.1],['Untergrenze über dem Richtsatz',await r(1,bund(.6,.6)),null],['Untergrenze gleich dem Richtsatz',await r(1.1,bund(.6,.6)),null],
   ['Sprung über 1 Punkt',await r(2,bund(.2,1.3)),null],['Rendite 16 Tage alt',await r(2,bund(.5,.5,alt)),null],['ohne Rendite',await r(2,null),null],['Monatsende fehlt',await r(2,bund(.5,.5,JETZT,REF.map(d=>d.replace('-10-2','-10-0').replace('-30','-10')))),null],
   ['nur 4 Tage',await r(2,bund(.5,.5,JETZT,REF.slice(1))),null],['Richtsatz 5 Monate alt',await r(2,bund(.5,.5,JETZT,REF.map(d=>d.replace('-10-','-07-'))),'2026-07'),null],['Richtsatz kein Zins',await r('<img src=x>',bund(.5,.5)),null],['Monat ungültig',await r(2,bund(.5,.5),'2026-10<b>'),null],['Rendite Text',await r(2,bund('x','x')),null],
  ])ok(ist===soll||(soll!==null&&Math.abs(ist-soll)<1e-9),t+': '+ist+' statt '+soll);
  // nur 5 Jahre geschätzt: Erklärung bleibt sichtbar
  const e=await p.evaluate(B=>{const x=document.createElement('div');x.innerHTML=rateTicker({fix10:{month:'2026-07',rate:2.09},fix5:{month:'2026-10',rate:1.9},bund:B});return [x.querySelectorAll('.rgo').length,x.querySelector('.rsrc').textContent]},bund(.51,.61));ok(e[0]===1&&/Schätzung von apurion/.test(e[1]),'nur 5 Jahre mit Erklärung '+e);
  await p.clock.setFixedTime(new Date('2028-01-01T12:00:00Z'));ok(await r(2,bund(.5,.5,['2027-12-27','2027-12-28','2027-12-29','2027-12-30','2027-12-31'],REF.map(d=>d.replace('2026','2027'))),'2027-10')===null,'nach Ablauf des Abzugs keine Schätzung');
  await p.clock.setFixedTime(new Date('2027-12-31T12:00:00Z'));ok(await r(2,bund(.5,.5,['2027-12-27','2027-12-28','2027-12-29','2027-12-30','2027-12-31'],REF.map(d=>d.replace('2026','2027'))),'2027-10')===1.5,'am letzten Tag noch');await p.context().close()}
 // ohne Bundesobligation bleibt der Richtsatz, auf beiden Seiten
 {const p=await open('de',390,null),r=await read(p);ok(!r.G.length&&!/Offerte/.test(r.s)&&!p.err.length,'Markt ohne Schätzung '+JSON.stringify(r));await p.context().close()}
 for(const [B,v,t] of [[bund(.51,.61),'1.70',/Gute Offerte.*SNB-Satz 2\.09.*nachgeführt/],[null,'2.09',/Richtsatz 2\.09.*SNB/]]){const p=await open('de',390,B,'hypothek','#hyo .g3');await p.waitForFunction(()=>/SNB/.test(document.querySelector('#hyn-f').textContent));const s=await p.innerText('#hyn-f'),x=await p.inputValue('#hy-f');ok(x===v&&t.test(s)&&!p.err.length,'Hypothekenvergleich '+x+' '+s);if(OUT&&B)await p.screenshot({path:`${OUT}/hyp.png`,clip:{x:0,y:0,width:390,height:950}});await p.context().close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
