// Karte über den Resultaten (Luca 02.01.2027): Farben, Nadeln, Zeile und Legende zeigen dieselben Zahlen wie die Liste; Lage auf der Gemeindeseite steht weit oben.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_resultatkarte_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Passt am besten','Passt am wenigsten','Nicht in deinen Resultaten'],en:['Best fit','Weakest fit','Not in your results'],fr:['Correspond le mieux','Correspond le moins','Pas dans tes résultats'],it:['Più adatto','Meno adatto','Non nei tuoi risultati'],es:['Encaja mejor','Encaja menos','No está en tus resultados']};
const buy={path:'live',focus:'afford',eq:3000000,inc:2000000,com:true,max:45,pri:['price','tax','time'],w:{price:2,tax:2,time:3}};
const Q={kauf:buy,matura:{...buy,pri:['price','mat'],w:{price:1,mat:3}},mieten:{path:'live',focus:'rent',rmax:9000,pri:['price','tax'],w:{price:3,tax:2}},vermieten:{path:'inv',focus:'ret',eq:3000000,inc:2000000,pri:['growth','ry'],w:{growth:2,ry:3}},aargau:{...buy,ag:1}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const w of [320,390,1200]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block'}),p=await c.newPage(),err=[];p.setDefaultTimeout(8000);p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');await p.waitForFunction(()=>typeof SCHOK==='undefined'||SCHOK);
  for(const k of Object.keys(Q)){const t=`${l} ${w} ${k}: `;
   await p.evaluate(q=>{KI=q.ag?1:0;kKeep();S.q=Object.assign({},DEF,q);S.sort='mix';save();if(location.hash==='#liste')route();else location.hash='liste'},Q[k]);await p.waitForSelector('#lres .kft');
   const r=await p.evaluate(()=>{const L=[...document.querySelectorAll('#lres .kg')].map(x=>{const s=x.querySelector('.kft summary');return{b:x.querySelector('.kgo').dataset.b,p:s?parseInt(s.textContent,10):null,t:s?s.querySelector('small').textContent:''}}),
      F=Object.fromEntries([...document.querySelectorAll('.lmap path[data-b]')].map(e=>[e.dataset.b,e.style.fill])),lum=s=>{const[a,b,c]=s.match(/[\d.]+/g).map(Number);return .2126*a+.7152*b+.0722*c},box=s=>document.querySelector(s).getBoundingClientRect(),H=[...document.querySelectorAll('.lpn circle')].map(e=>e.getBoundingClientRect()),sv=box('.lmap svg');
     return{L,F,lu:L.filter(x=>x.p!=null).map(x=>[x.p,lum(F[x.b])]),pin:[...document.querySelectorAll('.lpn')].map(e=>e.dataset.b),frei:H.every((a,i)=>a.left>=sv.left-2&&a.right<=sv.right+2&&a.top>=sv.top-2&&H.every((b,j)=>j<=i||Math.hypot(a.x-b.x,a.y-b.y)>=a.width*.9)),inf:document.querySelector('#linf').textContent,leg:document.querySelector('#mleg').innerText,nm:DATA.m[L[0].b].n,
      hoch:box('#lmapd').bottom<=box('#lres .kg').top,breit:document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('#lmapd *')].every(e=>e.getBoundingClientRect().right<=innerWidth)}});
   const P=r.lu.map(x=>x[0]),ids=new Set(r.L.map(x=>x.b));
   ok(r.L.length>5&&P.length>5,t+'Resultate '+r.L.length);ok(r.lu.every((x,i)=>!i||x[1]>=r.lu[i-1][1]-.5)&&r.lu[0][1]<r.lu[r.lu.length-1][1],t+'je tiefer der Prozentwert, desto heller');
   ok(Object.entries(r.F).every(([b,c])=>ids.has(b)?c!=='var(--na)':c==='var(--na)'),t+'nur Resultate farbig');ok(r.L.every(x=>(x.p==null)===(r.F[x.b]==='var(--sky)')),t+'ohne Prozentzahl eigene Farbe');
   ok(r.pin.join()===r.L.slice(0,3).map(x=>x.b).join()&&r.frei,t+'Nadeln 1 bis 3 wie die Liste, getrennt '+r.pin);
   ok(r.inf.includes(r.nm)&&r.inf.includes(P[0]+' %')&&r.inf.includes(r.L[0].t),t+'Zeile '+r.inf);
   ok(W[l].every(x=>r.leg.includes(x))&&r.leg.includes(Math.max(...P)+' %')&&r.leg.includes(Math.min(...P)+' %'),t+'Legende '+r.leg);ok(r.breit&&(w>=900||r.hoch),t+'Karte zuerst, nichts ragt heraus');
   // Antippen: Name und Wert, erst der Link öffnet die Gemeinde
   const z=await p.evaluate(()=>{const g=b=>document.querySelector(".lmap path[data-b='"+b+"']").dispatchEvent(new MouseEvent('click',{bubbles:true})),I=document.querySelector('#linf'),L=LMAP.ids,a=L[L.length-1],o=Object.keys(DATA.shapes).find(b=>DATA.m[b]&&!L.includes(b)),r={};g(a);r.a=I.textContent.includes(DATA.m[a].n)&&I.querySelector('a').getAttribute('href')==='#gemeinde/'+a;if(o){g(o);r.o=I.textContent}r.h=location.hash;return r});
   ok(z.a&&z.h==='#liste'&&(!z.o||z.o.includes(W[l][2])),t+'Antippen '+JSON.stringify(z))}
  // Gemeindeseite: Lage vor Preisverlauf und Preis pro m²
  await p.evaluate(()=>{KI=0;kKeep();S.q=Object.assign({},DEF,{path:'live',focus:'afford'});save();location.hash='gemeinde/230'});await p.waitForSelector('.loc .ring');
  ok(await p.evaluate(()=>{const y=s=>document.querySelector(s).getBoundingClientRect().top;return y('.g3')<y('.loc')&&y('.loc')<y('.pchart')}),`${l} ${w} Lage weit oben`);
  ok(!err.length,`${l} ${w} ${err[0]}`);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
