// «Passt am besten»: jede Karte zeigt Prozentzahl, Platz und Rechenweg, und alles geht auf (Luca 29.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_passt_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:'passt zu dir',en:'match for you',fr:'te correspond',it:'adatto a te',es:'encaja contigo'};
const Q={wohnen:{path:'live',focus:'afford',eq:3000000,inc:2000000,com:true,max:60,pri:['price','tax','time','growth','mat'],w:{price:2,tax:1,time:3,growth:2,mat:1}},
 haus:{path:'live',focus:'afford',type:'efh',eq:3000000,inc:2000000,pri:['price','time','growth'],w:{price:1,time:1,growth:1}},
 zweiOrte:{path:'live',focus:'afford',eq:3000000,inc:2000000,com:true,max:90,d2:{dest:'win'},pri:['price','time'],w:{price:1,time:3}},
 mieten:{path:'live',focus:'rent',rmax:9000,pri:['price','tax','time'],w:{price:3,tax:2,time:2}},
 vermieten:{path:'inv',focus:'ret',eq:3000000,inc:2000000,pri:['growth','ry','price'],w:{growth:2,ry:3,price:1}}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const w of [320,390]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',deviceScaleFactor:OUT?2:1}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');await p.waitForFunction(()=>typeof SCHOK==='undefined'||SCHOK);
  for(const k of Object.keys(Q)){const t=`${l} ${w} ${k}: `;
   await p.evaluate(q=>{S.q=Object.assign({},DEF,q);S.sort='mix';save();if(location.hash==='#liste')route();else location.hash='liste'},Q[k]);await p.waitForSelector('#lres .kft');
   const r=await p.evaluate(()=>{document.querySelectorAll('.kft').forEach(d=>d.open=true);const N=s=>parseInt(s,10),q=S.q;
    const C=[...document.querySelectorAll('#lres .kg')].map(li=>{const d=li.querySelector('.kft'),b=li.querySelector('.kgo').dataset.b;if(!d)return{b,no:!!li.querySelector('.kfn')};
     const R=[...d.querySelectorAll('tbody tr')].map(tr=>[...tr.querySelectorAll('td')].map(x=>N(x.textContent)));return{b,p:N(d.querySelector('summary b').textContent),pl:d.querySelector('summary small').textContent.match(/\d+/g).map(Number),R,tot:N(d.querySelector('tfoot td:last-child').textContent),leer:[...d.querySelectorAll('tbody small')].some(x=>!x.textContent.trim()||x.textContent==='–')}});
    const M=new Map(Netz.fit(C.map(x=>x.b),q.type,1).R.map(r=>[r.b,r.s]));
    return{C:C.map(x=>Object.assign(x,{s:M.get(x.b)})),nw:q.pri.length,txt:document.querySelector('.kft summary span').textContent,
     ov:document.documentElement.scrollWidth<=innerWidth+1&&[...document.querySelectorAll('.kft,.kft table')].every(e=>e.scrollWidth<=e.clientWidth+1&&e.getBoundingClientRect().right<=innerWidth)}});
   const F=r.C.filter(x=>!x.no);ok(F.length>5,t+'Karten '+F.length);ok(r.txt===W[l],t+r.txt);ok(r.ov,t+'zu breit');
   ok(r.C.every(x=>x.no?x.s==null:x.p===Math.round(x.s)&&x.tot===x.p&&!x.leer),t+'Prozentzahl gleich Netz.fit, Werte vorhanden');
   ok(F.every(x=>x.R.length===r.nw&&x.R.reduce((s,z)=>s+z[1],0)===100&&x.R.reduce((s,z)=>s+z[2],0)===x.p),t+'Summen gehen auf');
   ok(F.every(x=>x.R.every((z,i)=>!i||x.R[i-1][2]>=z[2])),t+'grösster Beitrag zuerst');
   ok(F.every(x=>x.R.every(z=>Math.abs(z[0]*z[1]/100-z[2])<=2)),t+'Punkte × Gewicht = Beitrag');
   ok(F.every((x,i)=>x.pl[1]===F.length&&x.pl[0]===1+F.filter(y=>y.p>x.p).length&&(!i||F[i-1].p>=x.p)),t+'Platz und Reihenfolge');
   if(OUT){await p.evaluate(()=>document.querySelectorAll('.kft').forEach((d,i)=>d.open=!i));await(await p.$('#lres .kg')).screenshot({path:`${OUT}/passt-${k}-${l}-${w}.png`})}
  }
  // andere Sortierung: keine Prozentzahl; Taste führt zu den Gewichten
  await p.evaluate(()=>{document.querySelector('.kft').open=true;document.querySelector('.kft button').click()});await p.waitForSelector('.kgw');ok(await p.evaluate(()=>document.activeElement&&!!document.activeElement.closest('.kgw')),`${l} ${w} Gewichte ändern`);
  await p.evaluate(()=>{S.sort='price';save();location.hash='liste'});await p.waitForSelector('#lres .kg');ok(!await p.$('.kft,.kfn'),`${l} ${w} nur bei «Passt am besten»`);
  ok(!err.length,`${l} ${w} ${err[0]}`);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
