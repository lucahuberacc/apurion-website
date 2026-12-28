// Höchstpreis unabhängig nachgerechnet (Luca 28.12.2026): Selbst wohnen mit Säule 3a und Pensionskasse, Vermieten mit bestehender Hypothek; überall derselbe Preis.
// URL=http://localhost:8765/ node uat/kaufen_rechnung_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
/* Höchster tragbarer Preis: von oben in 1000er-Schritten jede Regel einzeln prüfen */
const kosten=(P,geld)=>{const h=P>geld?P-geld:0;return h*5/100+P/100+(h>P*2/3?(h-P*2/3)/15:0)};
const suche=(oben,geht)=>{for(let P=Math.floor(oben/1000)*1000;P>0;P-=1000)if(geht(P))return P;return 0};
const eigen=(sp,a3,pk,ink)=>suche((sp+a3+pk)*5+1000,P=>(sp+a3+pk)*100>=P*20-1e-6&&(sp+a3)*100>=P*10-1e-6&&kosten(P,sp+a3+pk)*3<=ink+1e-6);
const anlage=(sp,ink,hyp,y)=>suche(sp*4+1000,P=>sp*100>=P*25-1e-6&&kosten(P,sp)<=ink/3-hyp*5/100+P*y*80/100+1e-6);
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});const c=await b.newContext({viewport:{width:390,height:844},locale:'de-CH',reducedMotion:'reduce'});
await c.addInitScript(()=>{try{localStorage.setItem('apurion.lang','de')}catch(e){}});await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
const p=await c.newPage(),er=[];p.setDefaultTimeout(6000);p.on('pageerror',e=>er.push(e.message));
try{await p.goto(URL+'#filter');await p.waitForSelector('#show');
 const E=[];for(const sp of [50000,100000,200000,450000])for(const a3 of [0,35000])for(const pk of [0,60000,150000,400000])for(const ink of [90000,150000,260000,600000])E.push([sp,a3,pk,ink]);
 const g=await p.evaluate(E=>E.map(([a,b,c,d])=>ownP({eq:a,v3:b,pk:c,inc:d})),E);E.forEach((x,i)=>ok(g[i]===eigen(...x),'selbst wohnen '+x+': '+g[i]+' / '+eigen(...x)));
 ok(eigen(100000,0,400000,600000)===1000000&&eigen(100000,0,0,600000)===500000,'Pensionskasse zählt, aber 10 % bleiben Pflicht');
 const A=[];for(const sp of [100000,200000,600000])for(const ink of [60000,120000,200000,400000])for(const hyp of [0,300000,500000,900000,2000000])for(const y of [0,.02,.035,.05])A.push([sp,ink,hyp,y]);
 const h=await p.evaluate(A=>A.map(([a,b,c,y])=>maxPriceInv(a,b,y,c)),A);A.forEach((x,i)=>ok(h[i]===anlage(...x),'vermieten '+x+': '+h[i]+' / '+anlage(...x)));
 ok(A.some(([s,i,m,y])=>m&&anlage(s,i,m,y)>0&&anlage(s,i,m,y)<anlage(s,i,0,y)),'bestehende Hypothek senkt den Höchstpreis');
 /* dieselben Angaben über die Oberfläche: Filter, Resultate, Gemeinde, Favoriten */
 const fill=(k,v)=>p.fill(`.ksl[data-g=${k}] label input`,String(v)),num=s=>+s.replace(/\D/g,''),k=v=>p.evaluate(v=>kchf(v),v);
 await p.click('.kvo[data-k=vo] summary');await fill('eq',150000);await fill('v3',40000);await fill('pk',120000);await fill('inc',240000);const S1=eigen(150000,40000,120000,240000);
 ok(num(await p.innerText('#sbar p b'))===S1,'Filter zeigt '+S1+': '+await p.innerText('#sbar p b'));ok(await p.$$eval('#kmx .kmix div',e=>e.map(x=>+x.textContent.replace(/\D/g,'')).reduce((a,b)=>a+b))===S1,'Eigenkapital + Hypothek = Preis');await p.click('#show');await p.waitForSelector('#lres .kg');
 ok(num(await p.innerText('.kzf'))===S1,'Resultate nennen denselben Preis');const alle=()=>p.evaluate(()=>Object.entries(DATA.m).map(([b,m])=>{const x=latest(m,'etw'),d=yMap()[b];return x&&(S.q.path!=='inv'||d)?[b,x.v,d&&d.y>0?d.y/100:0]:null}).filter(Boolean)),da=()=>p.$$eval('.kgo',e=>e.map(x=>x.dataset.b).sort().join());
 let L=await alle();ok(await da()===L.filter(x=>x[1]<=S1).map(x=>x[0]).sort().join(),'genau die tragbaren Gemeinden');
 const seite=async(b,P,v,t)=>{await p.evaluate(b=>{location.hash='gemeinde/'+b},b);await p.waitForSelector('.gbud',{state:'attached'});const s=await p.$eval('.gbud',e=>e.textContent);ok(s.includes(await k(Math.abs(P-v)))&&/✓/.test(s)===(v<=P),t+' '+s)};
 for(const x of [L.find(x=>x[1]<=S1),L.find(x=>x[1]>S1)])await seite(x[0],S1,x[1],'Gemeindeseite selbst wohnen');
 const fav=async(P,t)=>{await p.evaluate(b=>{S.saved=b;save();location.hash='favoriten'},P.map(x=>x[0]));await p.waitForSelector('.cmpx');const r=await p.$$eval('.cmpx tbody tr:first-child td',e=>e.map(x=>x.textContent.includes('✓')));ok(r.join()===P.map(x=>x[1]<=x[2]).join(),t+' '+r)};
 await fav([L.find(x=>x[1]<=S1),L.find(x=>x[1]>S1)].map(x=>[x[0],x[1],S1]),'Favoriten selbst wohnen');
 await p.evaluate(()=>{location.hash='filter'});await p.waitForSelector('#kst');await p.click('[data-do="use:inv"]');await p.click('.kvo[data-k=hy] summary');await fill('eq',300000);await fill('inc',200000);const ohne=num(await p.innerText('#show'));await fill('hyp',500000);const mit=num(await p.innerText('#show'));ok(mit>0&&mit<ohne,'Hypothek schränkt ein '+mit+' von '+ohne);
 await p.click('#show');await p.waitForSelector('#lres .kg');L=(await alle()).map(([b,v,y])=>[b,v,y,anlage(300000,200000,500000,y)]);ok(await da()===L.filter(x=>x[1]<=x[3]).map(x=>x[0]).sort().join(),'Vermieten: genau die tragbaren Gemeinden');ok(await p.evaluate(()=>S.q.v3===40000&&S.q.pk===120000),'Vorsorge bleibt gespeichert, zählt aber nicht');
 const J=[L.find(x=>x[1]<=x[3]),L.find(x=>x[1]>x[3]&&x[3]>0)];for(const x of J)await seite(x[0],x[3],x[1],'Gemeindeseite vermieten');await fav(J.map(x=>[x[0],x[1],x[3]]),'Favoriten vermieten');
 await p.evaluate(b=>{location.hash='kaufen/3/'+b},J[0][0]);await p.waitForSelector('.kwe');await p.click('[data-to="kaufen/brief/bank"]');await p.click('[data-do="tog:geld"]');const t=await p.inputValue('#kta');ok(/zur Vermietung/.test(t)&&t.includes("bis CHF "+String(J[0][3]).replace(/\B(?=(\d{3})+$)/g,"'"))&&/Bestehende Hypothek: CHF 500'000/.test(t)&&!/Säule|Pensionskasse/.test(t),'Bankanfrage zum Anlageobjekt '+t.slice(0,300));
 ok(!er.length,'keine Seitenfehler '+er)}catch(e){ok(false,'Abbruch '+e.message.slice(0,300))}
console.log(n-bad+'/'+n);await b.close();process.exit(bad?1:0)})();
