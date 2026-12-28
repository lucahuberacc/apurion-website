// Kantone und Themen zum Wischen (Luca 28.12.2026): heutige Anzahl unverändert, mit mehr Einträgen wischbar, angeschnitten, einrastend, Ticken nur beim Wischen mit dem Finger.
// Die zusätzlichen Einträge gibt es nur in diesem Test. Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=ordner] node uat/index_wischen_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const open=async(w,mehr,o={})=>{const c=await b.newContext({viewport:{width:w,height:844},locale:'de-CH',hasTouch:w<900,isMobile:w<900,deviceScaleFactor:OUT?2:1,...o}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.addInitScript(()=>{window.V=[];Object.defineProperty(navigator,'vibrate',{configurable:true,value:x=>{V.push(x);return true}})});
  await c.route('**/*',async r=>{const u=r.request().url();if(!u.startsWith(URL))return r.abort();if(!mehr||r.request().resourceType()!=='document')return r.continue();const a=await r.fetch();let t=await a.text();const vor=t;
   t=t.replace('const KT=["zh","ag","bl","ge","tg"],KTN={','const KT=["zh","ag","bl","ge","tg","be","lu","sg","vd"],KTN={be:"Bern",lu:"Luzern",sg:"St. Gallen",vd:"Waadt",').replace('["n",7,"News"]];','["n",7,"News"],["x1",3,"Wohnungen"],["x2",0,"Bauen"],["x3",5,"Lage"]];');
   if(t===vor)throw Error('Testeinträge nicht eingesetzt');await r.fulfill({response:a,body:t})});
  await c.route('**/icons/kantone/{be,lu,sg,vd}.svg',r=>r.fulfill({contentType:'image/svg+xml',body:"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1 1'><path fill='#999' d='M0 0h1v1H0z'/></svg>"}));
  await p.goto(URL);await p.waitForSelector('#ent button');await p.waitForSelector('.erate');await p.waitForTimeout(300);return{c,p,err}};
 const mass=(p,q)=>p.evaluate(q=>{const e=document.querySelector(q),R=e.getBoundingClientRect(),r=[...e.querySelectorAll('button')].map(x=>x.getBoundingClientRect());return{scroll:e.scrollWidth-e.clientWidth,x:e.scrollLeft,h:R.height,w:r.map(x=>x.width),tap:r.every(x=>x.width>=44&&x.height>=44),reihe:r.every(x=>Math.abs(x.top-r[0].top)<1),halb:r.some(x=>x.left<R.right-10&&x.right>R.right+8),l:e.classList.contains('swl'),r:e.classList.contains('swr'),links:Math.min(...r.map(x=>Math.abs(x.left-R.left))),seite:document.documentElement.scrollWidth-innerWidth,cut:[...e.querySelectorAll('button')].some(x=>x.scrollWidth>x.clientWidth+1)}},q);
 // echte Fingerbewegung über das DevTools-Protokoll
 const wisch=async(p,q,dx)=>{const k=await p.evaluate(q=>{const R=document.querySelector(q).getBoundingClientRect();return{x:R.left+R.width/2,y:R.top+R.height/2}},q),s=await p.context().newCDPSession(p),t=(type,x)=>s.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y:k.y}]});
  for(let z=0;z<Math.ceil(-dx/200);z++){const d=Math.min(200,-dx);await t('touchStart',k.x+d/2);for(let i=1;i<=10;i++){await t('touchMove',k.x+d/2-i*d/10);await p.waitForTimeout(16)}await t('touchEnd');await p.waitForTimeout(400)}await s.detach()};
 for(const w of [390,1280]){const {c,p,err}=await open(w,false);for(const q of ['#ent','.pv0 .kpick']){const m=await mass(p,q);ok(m.scroll<=1&&!m.l&&!m.r&&m.w.every(x=>Math.abs(x-m.w[0])<1)&&m.w.length===(q==='#ent'?6:5),w+' heute unverändert '+q+JSON.stringify(m))}
  if(OUT&&w===390)await p.screenshot({path:OUT+'/heute.png'});ok(!err.length,w+' Fehler '+err[0]);await c.close()}
 for(const w of [320,390,430]){const {c,p,err}=await open(w,true);await p.touchscreen.tap(w/2,8);/* Vibration braucht eine Berührung vorher */
  for(const q of ['#ent','.pv0 .kpick']){const t=w+' '+q+' ',m=await mass(p,q);ok(m.scroll>40&&m.reihe&&m.tap&&m.halb&&m.r&&!m.l&&m.seite<=0&&!m.cut&&m.h<56,t+'wischbar, angeschnitten '+JSON.stringify(m));
   if(OUT&&w===390&&q==='#ent')await p.screenshot({path:OUT+'/mehr-anfang.png'});
   await p.evaluate(()=>{V.length=0});await wisch(p,q,-150);const a=await mass(p,q),v=await p.evaluate(()=>V.slice());ok(a.x>60&&a.l&&(a.links<1.5||a.scroll-a.x<1.5),t+'rastet ein '+JSON.stringify(a));const s=a.x/((m.w[0])+(q==='#ent'?0:8));ok(v.length>=1&&v.length<=Math.ceil(s)+2&&v.every(x=>x===10),t+'tickt '+v+' bei '+s.toFixed(2));
   await wisch(p,q,-900);const z=await mass(p,q);ok(z.scroll-z.x<2&&z.l&&!z.r,t+'Ende '+JSON.stringify(z))}
  if(OUT&&w===390)await p.screenshot({path:OUT+'/mehr-ende.png'});
  // gewählter Kanton bleibt sichtbar: Thurgau beim Laden auf Start, Karte und Filterseite, danach der hinterste; ohne Finger kein Ticken
  await p.evaluate(()=>{KI=4;kKeep()});await p.reload();for(const [h,q] of [['','.pv0 .kpick'],['#karte/tg','.ktabs.mkt'],['#kaufen','.ksw .kpick']]){await p.evaluate(h=>{if(h==='#kaufen')Kaufen.filter();else location.hash=h},h);await p.waitForSelector(q);await p.waitForTimeout(150);
   const les=()=>p.evaluate(q=>{const e=document.querySelector(q),a=e.querySelector('[aria-pressed=true],[aria-selected=true]'),A=a.getBoundingClientRect(),R=e.getBoundingClientRect();return{t:a.textContent,da:A.left>=R.left-1&&A.right<=R.right+1,wisch:e.scrollWidth>e.clientWidth+40,v:V.length}},q);
   const s=await les();ok(s.t==='TG'&&s.da&&s.wisch&&!s.v,w+' gewählt sichtbar '+q+JSON.stringify(s));
   await p.evaluate(q=>{const B=[...document.querySelectorAll(q+' button')],k=B[4].hasAttribute('aria-pressed')?'aria-pressed':'aria-selected';B.forEach((x,i)=>x.setAttribute(k,i===8));swSync()},q);await p.waitForTimeout(700);const z=await les();ok(z.t==='VD'&&z.da&&!z.v,w+' hinterster sichtbar '+q+JSON.stringify(z))}
  ok(!err.length,w+' mehr: Fehler '+err[0]);await c.close()}
 // weniger Bewegung: wischbar, aber kein Ticken. Ohne vibrate (iPhone): kein Fehler
 for(const wie of ['reduce','ohne']){const {c,p,err}=await open(390,true,wie==='reduce'?{reducedMotion:'reduce'}:{});await p.touchscreen.tap(195,8);if(wie==='ohne')await p.evaluate(()=>Object.defineProperty(navigator,'vibrate',{value:undefined}));await wisch(p,'#ent',-150);const m=await mass(p,'#ent');ok(m.x>60&&!(await p.evaluate(()=>V.length))&&!err.length,wie+' '+JSON.stringify(m)+err[0]);await c.close()}
 {const {c,p,err}=await open(1280,true);for(const q of ['#ent','.pv0 .kpick']){const m=await mass(p,q);ok(m.seite<=0&&m.reihe&&m.tap,'Desktop '+q+JSON.stringify(m))}if(OUT)await p.screenshot({path:OUT+'/desktop.png'});ok(!err.length,'Desktop '+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
