// Schieberegler (Luca 02.01.2027): selbst gezeichnet statt Browser-Griff (sass auf dem iPhone neben der Linie), Griff auf der Linie, Füllung und Resultat folgen dem Wert.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/regler_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce',serviceWorkers:'block',deviceScaleFactor:OUT?2:1});
 await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
 const look=(p,sel)=>p.$$eval(sel,x=>x.map(r=>{const a=+r.min||0,b=r.max===''?100:+r.max,s=getComputedStyle(r);return{id:r.id,app:s.appearance,h:r.getBoundingClientRect().height,rp:s.getPropertyValue('--rp').trim(),soll:'calc(14px + (100% - 28px)*'+((r.value-a)/(b-a)).toFixed(4)+')'}}));
 const pruef=async(p,sel,t)=>{const x=await look(p,sel);ok(x.length>0,t+': Regler da');for(const r of x){ok(r.app==='none',t+' '+r.id+' selbst gezeichnet');ok(!r.h||r.h>=36,t+' '+r.id+' Höhe '+r.h);ok(r.rp.replace(/\s/g,'')===r.soll.replace(/\s/g,''),t+' '+r.id+' Füllung '+r.rp+' statt '+r.soll)}};
 const auf=async(h,sel)=>{const p=await c.newPage();p.err=[];p.on('pageerror',e=>p.err.push(e.message));await p.goto(URL+h);await p.waitForSelector(sel,{state:'attached'});await p.waitForTimeout(400);return p};
 const R='input[type=range]';
 // SARON oder fest: echtes Ziehen bis an beide Enden, Resultat folgt
 {const p=await auf('#hypothek','#hysr');await pruef(p,R,'hypothek');const el=await p.$('#hysr');await el.evaluate(e=>e.scrollIntoView({block:'center'}));
  const mitte=async v=>{await el.evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},v);await p.waitForTimeout(50);
   // Bildpunkte: weisser Griff auf heller Karte ist nur am Schatten erkennbar, darum Karte für die Messung schwarz
   await p.addStyleTag({content:'#hyin{background:#000!important}'});const u='data:image/png;base64,'+(await el.screenshot()).toString('base64');
   return p.evaluate(async u=>{const i=new Image();i.src=u;await i.decode();const k=document.createElement('canvas');k.width=i.width;k.height=i.height;const g=k.getContext('2d');g.drawImage(i,0,0);const d=g.getImageData(0,0,i.width,i.height).data;
    const box=t=>{let x0=1e9,x1=-1,y0=1e9,y1=-1;for(let y=0;y<i.height;y++)for(let x=0;x<i.width;x++){const q=4*(y*i.width+x);if(t(d[q],d[q+1],d[q+2])){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}}return{x0,x1,cy:(y0+y1)/2}},s=i.width/document.querySelector('#hysr').getBoundingClientRect().width;
    const knob=box((r,g,b)=>r>250&&g>250&&b>250),line=box((r,g,b)=>v2(r,g,b));function v2(r,g,b){return(r<30&&g>80&&g<125&&b>180)||(r>222&&r<235&&g>222&&g<235&&b>225&&b<240)}return{dy:Math.abs(knob.cy-line.cy)/s,l:knob.x0/s,r:(i.width-1-knob.x1)/s}},u)};
  for(const v of [0,50,100]){const m=await mitte(v);ok(m.dy<=1,v+' %: Griff sitzt auf der Linie, Abstand '+m.dy);if(v===0)ok(m.l<=1.5,'0 %: Griff ganz links '+m.l);if(v===100)ok(m.r<=1.5,'100 %: Griff ganz rechts '+m.r);await pruef(p,'#hysr',v+' %')}
  const g3=()=>p.$$eval('#hyo .g3 b',x=>x.map(e=>e.textContent.replace(/[^\d]/g,'')));
  const bb=await el.boundingBox(),y=bb.y+bb.height/2;await p.mouse.move(bb.x+bb.width-14,y);await p.mouse.down();await p.mouse.move(bb.x+bb.width/2,y,{steps:5});await p.mouse.up();ok(await el.inputValue()==='50','Ziehen auf die Mitte '+await el.inputValue());const h=await g3();ok(h[1]!==h[0]&&h[1]!==h[2],'50 %: gemischt dazwischen '+h);
  await p.mouse.move(bb.x+bb.width/2,y);await p.mouse.down();await p.mouse.move(bb.x+bb.width-2,y,{steps:5});await p.mouse.up();const t=await g3();ok(await el.inputValue()==='100'&&t[1]===t[2],'100 %: gemischt = nur fest '+t);ok(/100/.test(await p.textContent('#hyo .g3')),'Resultat nennt 100 %');
  await p.mouse.move(bb.x+bb.width-14,y);await p.mouse.down();await p.mouse.move(bb.x+2,y,{steps:5});await p.mouse.up();const o=await g3();ok(await el.inputValue()==='0'&&o[1]===o[0],'0 %: gemischt = nur SARON '+o);
  ok(!p.err.length,'Fehler '+p.err);await p.close()}
 // Kosten pro Ort, Karte (Skript setzt Wert und Minimum), Prognose, Vollversion
 {const p=await auf('#kosten','.kor');await pruef(p,'.kor','kosten');if(OUT)await(await p.$('.kor')).screenshot({path:OUT+'/kosten.png'});await p.close()}
 {const p=await auf('#karte','#myr');await pruef(p,'#myr','karte');await p.$eval('#myr',e=>{e.value=e.min;e.dispatchEvent(new Event('input',{bubbles:true}))});await p.waitForTimeout(100);await pruef(p,'#myr','karte Anfang');await p.close()}
 {const p=await auf('prognose.html','#gc');await pruef(p,R,'prognose');await p.$eval('#gc',e=>{e.value=8;e.dispatchEvent(new Event('input',{bubbles:true}))});await pruef(p,'#gc','prognose 8 %');
  await p.click('.seg button:not(.on)');await p.waitForTimeout(100);ok(await p.inputValue('#gc')!=='8','Prognose zurückgesetzt');await pruef(p,'#gc','prognose nach Wechsel');await p.close()}
 {const p=await auf('app.html',R);await pruef(p,R,'Vollversion');await p.close()}
 // Regler der Suche behalten ihr eigenes Aussehen
 {const p=await auf('#suche/3','body');const x=await p.$$eval('.krg input',e=>e.map(r=>r.style.getPropertyValue('--rp')));ok(x.every(v=>!v),'Suche unberührt');await p.close()}
 console.log(n-f+'/'+n+' ok');await b.close();process.exit(f?1:0)})();
