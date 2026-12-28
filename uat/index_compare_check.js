// Favoriten-Vergleich (netz.js): Rangliste, Netz und Preis zur Modellschätzung, unabhängig nachgerechnet (Luca 28.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8772/ [OUT=/tmp/bilder] node uat/index_compare_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8772/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const near=(a,b,e=.06)=>Math.abs(a-b)<=e;
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const D=await (await fetch(URL+'data/demo.json')).json(),M=D.m,ids=Object.keys(M);
 const open=async(l,w,dark)=>{const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',colorScheme:dark?'dark':'light',deviceScaleFactor:2}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.addInitScript(([x])=>{localStorage.setItem('apurion.lang',x);Date.prototype.getHours=()=>12},[l]);await p.goto(URL);await p.waitForSelector('#intro .kin');return{c,p,err}};
 const fav=(p,q,s)=>p.evaluate(([q,s])=>{S.q=q&&Object.assign({},DEF,q);S.saved=s;save();if(location.hash==='#favoriten')vFav();else location.hash='favoriten'},[q,s]).then(()=>p.waitForSelector('.cmpx')).then(()=>p.waitForTimeout(120));
 // Eigene Rechnung: Anteil der Gemeinden, die schlechter sind (Gleichstand halb), aus den Rohdaten; nur Preise und Mieten kommen aus der Seite (Indexierung)
 const buy={path:'live',focus:'afford'},rent={path:'live',focus:'rent'},inv={path:'inv',focus:'ret'};
 const raw=(pr,t)=>({price:x=>pr.price[x],rent:x=>pr.rent[x],tax:x=>M[x].tax,pt:x=>x==='261'?0:M[x].pt&&M[x].pt.min,car:x=>x==='261'?0:M[x].car,ph:x=>M[x].pt&&M[x].pt.ph,growth:x=>M[x].g&&M[x].g[t]&&M[x].g[t].pa,ry:x=>pr.ry[x]});
 const HI=['ph','growth','ry'];
 const score=(F,k,x)=>{const v=F[k](x);if(v==null)return null;if((k==='pt'||k==='car')&&x==='261')return 100;const A=ids.filter(i=>!((k==='pt'||k==='car')&&i==='261')).map(F[k]).filter(z=>z!=null);let g=0;for(const z of A)g+=(HI.includes(k)?z<v:z>v)?1:z===v?.5:0;return 100*g/A.length};
 const AX={buy:['growth','price','tax','ph','pt','car'],rent:['rent','tax','pt','ph','car'],inv:['ry','growth','price','pt','car','tax']};
 const {c,p,err}=await open('de',390);
 const pr=await p.evaluate(()=>{const o={price:{},rent:{},ry:{}};for(const b in DATA.m){const x=latest(DATA.m[b],'etw');o.price[b]=x&&x.v;o.rent[b]=rentCHF(DATA.m[b]);const y=yMap()[b];o.ry[b]=y&&y.y}return o});const F=raw(pr,'etw');
 const noRent=ids.find(i=>pr.rent[i]==null&&M[i].pt),noPrice=ids.find(i=>pr.price[i]==null&&M[i].pt);
 const cases=[['buy',null,['198','230']],['buy',buy,['198','230','156','118']],['buy',{...buy,w:{price:3,tax:1,time:2},pri:['price','tax','time']},['198','230','156','118']],['buy',{...buy,mode:'car',w:{price:0,tax:0,time:3},pri:['time']},['198','230','156']],['buy',{...buy,w:{price:0,tax:0,time:0}},['198','230']],
  ['rent',rent,['198','230',noRent]],['inv',inv,['198','230','156','261']],['inv',{...inv,w:{growth:3,ry:1,price:0,tax:0,time:0}},['198','230','156']],['buy',buy,['261']],['buy',buy,[noPrice,'198']],['buy',buy,ids.slice(0,8)]];
 for(const [who,q,s] of cases){const t=who+' '+JSON.stringify(q&&q.w||null)+' '+s;await fav(p,q,s);
  const ks=AX[who].filter(k=>s.some(x=>score(F,k,x)!=null)),K={price:'price',rent:'price',tax:'tax',pt:'time',car:'time',ph:'ph',growth:'growth',ry:'ry'};
  let w=Object.fromEntries(ks.map(k=>[k,1])),frei=true;if(q&&q.w){const z=Object.fromEntries(ks.map(k=>[k,(k==='pt'&&q.mode==='car')||(k==='car'&&q.mode!=='car')?0:q.w[K[k]]||0]));if(ks.some(k=>z[k])){w=z;frei=false}}
  const E=s.map(x=>{let a=0,g=0;const v=ks.map(k=>score(F,k,x));ks.forEach((k,i)=>{if(v[i]!=null){a+=w[k]*v[i];g+=w[k]}});const no=v.filter(z=>z==null).length;return{x,v,s:g&&!(frei&&no)?a/g:null,no}}).sort(/* ohne Gewichte: fehlt eine gezeigte Achse, gibt es keine Prozentzahl (28.12.2026) */(a,b)=>(b.s??-1)-(a.s??-1));
  const R=await p.$$eval('.nzr li',L=>L.map(l=>({b:l.querySelector('button').dataset.nzgo,s:l.querySelector('strong').textContent,h:l.offsetHeight,best:l.classList.contains('best')?l.querySelector('em').textContent:'',em:(l.querySelector('em')||{}).textContent||'',no:(l.querySelector('.nzno')||{}).textContent||'',why:l.querySelector('small').textContent})));
  ok(R.length===s.length&&E.every(e=>{const r=R.find(z=>z.b===e.x);return r&&r.s===(e.s==null?'–':Math.round(e.s)+' %')}),t+' Prozent '+JSON.stringify(R.map(r=>[r.b,r.s]))+' soll '+JSON.stringify(E.map(e=>[e.x,e.s&&Math.round(e.s)])));
  ok(R.every((r,i)=>!i||parseInt(R[i-1].s)>=(parseInt(r.s)||0)||r.s==='–'),t+' Reihenfolge');ok(new Set(R.map(r=>r.h)).size===1,t+' Zeilen gleich hoch');
  ok(s.length===1||E[0].s==null?R.every(r=>!r.best):R[0].best==='Passt am besten'&&R.every(r=>!!r.best===(r.s===R[0].s)),t+' beste markiert');
  if(frei)ok(E.every(e=>(R.find(z=>z.b===e.x).em==='Daten unvollständig')===e.no>0),t+' Unvollständige gekennzeichnet');
  ok(E.every(e=>{const r=R.find(z=>z.b===e.x);return e.no?r.no.startsWith('Keine Daten: ')&&r.no.split(',').length===e.no:!r.no}),t+' fehlende Werte genannt');
  ok(E.every(e=>{const good=ks.map((k,i)=>w[k]&&e.v[i]>200/3?k:0).filter(Boolean),m=Math.min(2,new Set(good.map(k=>k==='car'?'pt':k)).size),y=R.find(z=>z.b===e.x).why;return m?y.split(' · ').length===m:y===''||y===(ks.every(k=>w[k])?'Keine Achse im besten Drittel':'Keine gewichtete Achse im besten Drittel')}),t+' Stärken');
  const G=await p.$$eval('.nz .nzs',g=>g.map(x=>({b:x.dataset.b,d:(x.querySelector('.nzl')||{getAttribute(){return''}}).getAttribute('d'),m:[...x.querySelectorAll('.nzm')].length,tt:[...x.querySelectorAll('title')].map(z=>z.textContent)})));
  ok(G.length===Math.min(3,s.length)&&G.every((g,i)=>g.b===R[i].b),t+' die Besten im Netz');
  for(const g of G){const e=E.find(z=>z.x===g.b),N=ks.length,P=e.v.map((v,i)=>v==null?null:[180+100*v/100*Math.sin(2*Math.PI*i/N),154-100*v/100*Math.cos(2*Math.PI*i/N)]),seg=[];
   if(P.every(Boolean))seg.push(...P);else P.forEach((a,i)=>{const z=P[(i+1)%N];if(a&&z)seg.push(a,z)});const nums=(g.d.match(/-?[\d.]+/g)||[]).map(Number);
   ok(nums.length===seg.length*2&&seg.flat().every((v,i)=>near(v,nums[i]))&&g.d.endsWith('Z')===(e.no===0),t+' Netzpunkte '+g.b);ok(g.m===P.filter(Boolean).length&&g.tt.length===g.m,t+' Punkte '+g.b)}
  const al=await p.getAttribute('.nz','aria-label');ok(await p.getAttribute('.nz','role')==='img'&&G.every(g=>al.includes(M[g.b].n))&&(al.match(/Keine Daten/g)||[]).length===G.reduce((a,g)=>a+E.find(z=>z.x===g.b).no,0),t+' aria-label')}
 // Ein- und ausschalten, höchstens fünf, Farbe bleibt, Tastatur-Fokus bleibt (acht Favoriten aus dem letzten Fall)
 const st=()=>p.evaluate(()=>({on:[...document.querySelectorAll('.nzc [aria-pressed=true]')].map(x=>x.dataset.nz),dis:document.querySelectorAll('.nzc :disabled').length,g:Object.fromEntries([...document.querySelectorAll('.nz .nzs')].map(x=>[x.dataset.b,x.getAttribute('class')])),all:document.querySelectorAll('.nzc button').length}));
 const s0=await st();ok(s0.on.length===3&&s0.all===8,'Start mit drei von acht');for(let i=0;i<2;i++)await p.click('.nzc [aria-pressed=false]');const s1=await st();ok(s1.on.length===5&&s1.dis===3&&new Set(Object.values(s1.g)).size===5,'höchstens fünf, fünf Linienarten');
 const x=s0.on[1];await p.click(`.nzc [data-nz='${x}']`);const s2=await st();ok(!s2.g[x]&&s2.dis===0&&Object.keys(s2.g).every(k=>s2.g[k]===s1.g[k]),'ausschalten, übrige behalten Farbe');ok(await p.evaluate(x=>document.activeElement.dataset.nz===x,x),'Fokus bleibt');
 await p.click(`.nzc [data-nz='${x}']`);ok((await st()).g[x]===s1.g[x],'wieder ein: gleiche Farbe');for(const k of (await st()).on)await p.click(`.nzc [data-nz='${k}']`);ok((await st()).on.length===0&&!!(await p.$('.nz')),'alle aus ohne Fehler');
 await p.click('.nzr li button');ok(/^#gemeinde\/\d+$/.test(await p.evaluate(()=>location.hash)),'Zeile öffnet Gemeinde');
 // Preis zur Modellschätzung: Tabelle und Gemeindeseite, deutlich tiefer, deutlich höher, nahe, ohne Modell
 const v=i=>M[i].v&&M[i].v.etw,A=ids.find(i=>v(i)&&v(i).s&&v(i).a<v(i).e),B=ids.find(i=>v(i)&&v(i).s&&v(i).a>v(i).e),N=ids.find(i=>v(i)&&!v(i).s),pc=i=>Math.round(100*Math.abs(v(i).a/v(i).e-1));
 for(const q of [null,buy,inv]){await fav(p,q,[A,B,N,'261']);const r=await p.$$eval('.nzmr td',t=>t.map(x=>[x.textContent,x.className]));ok(JSON.stringify(r)===JSON.stringify([[pc(A)+' % unter','t1'],[pc(B)+' % über','t3'],['nicht eindeutig',''],['–','']]),'Modellzeile '+JSON.stringify(r));
  for(const [i,s] of [[A,pc(A)+' % unter der Modellschätzung'],[B,pc(B)+' % über der Modellschätzung'],[N,'kein klarer Unterschied zur Modellschätzung'],['261',null]]){await p.evaluate(i=>{location.hash='gemeinde/'+i},i);await p.waitForFunction(n=>document.querySelector('#view h2')&&document.querySelector('#view h2').textContent===n,M[i].n);const g=await p.evaluate(()=>{const e=document.querySelector('.nzml');return e&&{s:e.querySelector('b').textContent,o:e.open,y:e.textContent.includes(DATA.meta.vm.etw.years)}});ok(s?g&&g.s===s&&!g.o&&g.y:!g,'Gemeindeseite Modell '+i+' '+JSON.stringify(g))}}
 await fav(p,rent,[A,B]);ok(!(await p.$('.nzmr')),'Miete ohne Modellzeile');await p.evaluate(i=>{location.hash='gemeinde/'+i},A);await p.waitForSelector('.glance',{state:'attached'});ok(!(await p.$('.nzml')),'Miete ohne Modell auf der Gemeindeseite');
 // eigenes Reiseziel: Winterthur wohnt am Ziel, Tabelle und Netz zeigen dasselbe
 await fav(p,{...buy,dest:'win'},['230','198']);ok(await p.evaluate(()=>Netz.val('230','pt','etw')===100&&Math.abs(Netz.val('198','pt','etw')-100*(1-pctl('time','198','etw','pt:win').p))<1e-9&&/vor Ort/.test(document.querySelector('.cmpx').textContent)),'Reiseziel Winterthur');
 // zwei Orte: Achse und Rangliste rechnen mit dem Mittel beider Zeiten
 await fav(p,{...buy,d2:{dest:'zug',dn:'',da:''},w:{price:0,tax:0,time:3},pri:['time']},['230','198','141']);{const mt=x=>{const a=x==='261'?0:M[x].pt&&M[x].pt.min,z=M[x].w&&M[x].w.zug&&M[x].w.zug[0];return a==null||z==null?null:(a+z)/2},L=ids.map(mt).filter(v=>v!=null),so=x=>{const v=mt(x);return 100*L.reduce((g,z)=>g+(z>v?1:z===v?.5:0),0)/L.length};
  for(const x of ['230','198','141'])ok(Math.abs(await p.evaluate(x=>Netz.val(x,'pt','etw'),x)-so(x))<1e-9&&await p.$eval(`.nzr [data-nzgo='${x}'] strong`,e=>e.textContent)===Math.round(so(x))+' %','Mittel zweier Orte '+x+' '+so(x));ok(/HB.*\+.*Zug/.test(await p.evaluate(()=>document.querySelector('#view details.sinf').textContent)),'Info nennt beide Orte')}
 // Namen aus den Daten werden maskiert
 await p.evaluate(()=>{DATA.m['198'].n="<img src=x onerror='window.BAD=1'>\"'&"});await fav(p,buy,['198','230']);ok(await p.evaluate(()=>!window.BAD&&!document.querySelector('.nzw img')&&document.querySelector('.nzr b').parentNode&&[...document.querySelectorAll('.nzr b')].some(x=>x.textContent.startsWith('<img'))&&document.querySelector('.nz').getAttribute('aria-label').includes('<img')),'Name maskiert');
 ok(!err.length,'Fehler: '+err[0]);await c.close();
 // Sprachen und Breiten
 const long=[...ids].filter(i=>pr.price[i]).sort((a,b)=>M[b].n.length-M[a].n.length).slice(0,3).concat('261');
 for(const l of ['de','en','fr','it','es'])for(const w of [320,390,1280]){const {c,p,err}=await open(l,w,w===390);
  for(const [who,q] of [['buy',buy],['rent',rent],['inv',inv]]){const t=[l,w,who].join(' ');await fav(p,q,long);
   const r=await p.evaluate(()=>{const s=document.querySelector('.nz'),R=s.getBoundingClientRect(),sz=q=>new Set([...document.querySelectorAll(q)].map(x=>Math.round(x.offsetWidth)+'x'+x.offsetHeight)).size,TX=[...s.querySelectorAll('.nzt')].map(x=>x.getBoundingClientRect()),W=document.createTreeWalker(document.querySelector('.nzw'),4),lg=[];while(W.nextNode()){const e=W.currentNode.parentElement,z=W.currentNode.textContent.trim();if(!e.closest('title')&&e.tagName!=='SMALL'&&!e.closest('b')&&z.split(/\s+/).length>6)lg.push(z)}
    return{ov:document.documentElement.scrollWidth<=innerWidth+1,cut:TX.every(z=>z.left>=R.left-.5&&z.right<=R.right+.5&&z.top>=R.top-.5&&z.bottom<=R.bottom+.5),lap:TX.some((a,i)=>TX.some((b,j)=>j>i&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)),fs:TX[0].height,ch:sz('.nzc button'),ro:sz('.nzr button'),clip:[...document.querySelectorAll('.nzc button,.nzr button')].some(x=>x.scrollWidth>x.clientWidth+1),lg,inf:!document.querySelector('#view details.sinf').open,txt:document.querySelector('.nzw').innerText}});
   ok(r.ov&&r.cut&&!r.lap&&r.ch===1&&r.ro===1&&!r.clip&&!r.lg.length&&r.inf&&r.fs>11,t+' Darstellung '+JSON.stringify({...r,txt:0}));
   if(l!=='de')ok(!/Passt|Aussen|Keine|Steuern|Miete|Modell/.test(r.txt),t+' übersetzt');
   if(l!=='de')ok(!/Preis zur|Passt zu|Modellsch|Netz:|Reisezeit nach/.test(await p.evaluate(()=>document.querySelector('#view').textContent)),t+' Info übersetzt');
   if(who==='rent')ok(!/Rendite|Wachstum|Preisanstieg|Kaufpreis|Modell|yield|growth|croissance|crescita|crecimiento|rendement|rendimento|rentabil/i.test(await p.evaluate(()=>document.querySelector('#view').textContent)),t+' ohne Preisangaben')}
  ok(!err.length,l+' '+w+' Fehler: '+err[0]);await c.close()}
 if(OUT)for(const dark of [0,1])for(const [k,q,s] of [['2',buy,['198','230']],['4',buy,['198','230','156','118']],['4-miete',rent,['198','230','156','261']],['4-anlage',inv,['198','230','156','118']]]){const {c,p}=await open('de',390,dark);await fav(p,q,s);if(k==='4')await p.click('.nzc [aria-pressed=false]');await p.screenshot({path:`${OUT}/fav${k}-${dark?'dunkel':'hell'}.png`,fullPage:true});if(k==='2'){await p.evaluate(()=>{location.hash='gemeinde/198'});await p.waitForSelector('.nzml');await p.waitForTimeout(400);await p.screenshot({path:`${OUT}/gemeinde-${dark?'dunkel':'hell'}.png`})}await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
