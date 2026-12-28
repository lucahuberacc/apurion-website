// Mietrendite auf der Gemeindeseite erklärt (28.12.2026): Rechnung mit den Werten aus yieldAt, geschätzte Mieten so genannt, Quelle der Miete vorhanden, alles zugeklappt.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_mietrendite_text_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','en','fr','it','es']){const c=await b.newContext({viewport:{width:320,height:800},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);await p.goto(URL);await p.waitForSelector('#dr5 .ybr',{state:'attached'});
  const set=(path,type)=>p.evaluate(([path,type])=>{S.q=Object.assign({},DEF,{path,type,focus:path==='inv'?'ryield':undefined,eq:5e6,inc:3e6});save()},[path,type]);await set('inv','etw');
  // alle Gemeinden: Miete, Preis und Jahre unabhängig aus den Daten nachgerechnet, die gezeigte Rechnung ergibt die gezeigte Rendite
  const A=await p.evaluate(()=>Object.values(yMap()).map(d=>{const m=DATA.m[d.b],ys=[2023,2024,2025].filter(y=>m.etw[y]),z=ys.reduce((a,y)=>a+m.etw[y],0)/ys.length,r=((m.rent&&m.rent.r4)||m.rentE.r4)*rentF(2025),e=!(m.rent&&m.rent.r4),x=document.createRange().createContextualFragment(yieldWhy(d));
    return{b:d.b,e,ys,t:x.querySelector('span').textContent,v:x.querySelector('b').textContent,est:!!x.querySelector('.est'),y:1200*r/z,rent:num0(Math.round(r/10)*10),price:kchf(z),src:rentSrc(d.b),own:1200*Math.round(r/10)*10/z}}));
  ok(A.length>=60&&A.some(x=>x.e)&&A.some(x=>!x.e),l+' Gemeinden '+A.length);const w=await p.evaluate(()=>["",T("Jahresmiete 12 × {0} (4 Zimmer, geschätzte Miete, {1})").split(',')[1].trim(),T("Jahresmiete 12 × {0} (4 Zimmer, bestehende Mieten, {1})").split(',')[1].trim()]);
  for(const x of A){ok(x.t.includes('CHF '+x.rent)&&x.t.includes(x.price)&&x.v.replace(',','.').includes(x.y.toFixed(1))&&Math.abs(x.own-x.y)<.05,l+' '+x.b+' Rechnung '+x.v+' '+x.t);
   ok(x.t.includes(x.ys.length===3?'2023–2025':x.ys.join()==='2023,2025'?'2023, 2025':x.ys.length===2?x.ys.join('–'):String(x.ys[0]))&&(x.ys.includes(2023)||!x.t.includes('2023')),l+' '+x.b+' Jahre '+x.ys+' '+x.t);
   ok(x.t.includes(w[x.e?1:2])&&!x.t.includes(w[x.e?2:1])&&x.est===x.e&&/^≈/.test(x.v)===x.e&&!/\{\d\}/.test(x.t+x.src)&&/31\.12\.2023/.test(x.src),l+' '+x.b+' Art der Miete '+x.v+' '+x.t)}
  // Seite: Dietikon (BFS), Zell (geschätzt): zugeklappt, Quelle, Satz bei den Jahresmieten
  const inv=await p.evaluate(()=>[T("Mit Preis und Miete von heute, darum nicht der Kehrwert der Mietrendite."),T("Kaufpreis in Jahresmieten"),rentSrc('243'),rentSrc('231')]);
  const page=async g=>{await p.evaluate(()=>{location.hash='karte'});await p.evaluate(g=>{location.hash='gemeinde/'+g},g);await p.waitForSelector('details.card.more:not(.galt)',{state:'attached'});await p.waitForFunction(g=>document.querySelector('.gnm h2')&&document.querySelector('.gnm h2').textContent===DATA.m[g].n,g);
   return p.evaluate(()=>{const m=document.querySelector('details.card.more:not(.galt)'),o=m.open;m.open=true;const r={o,t:m.textContent,out:document.querySelector('.gd').textContent.replace(m.textContent,''),w:document.documentElement.scrollWidth};m.open=o;return r})};
  const txt=h=>h.replace(/<[^>]+>/g,'').replace(/&#39;/g,"'").replace(/&amp;/g,'&');
  const D=await page('243'),Z=await page('231');
  ok(!D.o&&D.t.includes(inv[0])&&D.t.includes('12 ×')&&!D.out.includes('12 ×')&&D.t.includes(txt(inv[2])),l+' Dietikon Text und Quelle');ok(!Z.o&&Z.t.includes(w[1])&&!Z.t.includes(inv[0])&&Z.t.includes(txt(inv[3]))&&inv[3]!==inv[2],l+' Zell geschätzt');ok(D.w<=320&&Z.w<=320,l+' Breite '+D.w+' '+Z.w);
  if(l!=='de')ok(!/Miete|Jahres|Medianpreis/.test(D.t+Z.t),l+' unübersetzt');
  // nur Investieren und Wohnung
  for(const[a,t]of [['own','etw'],['inv','efh']]){await set(a,t);const X=await page('243');ok(!X.t.includes(txt(inv[2]))&&!X.t.includes('12 × ≈'),l+' '+a+' '+t+' ohne Mietrendite')}
  ok(!err.length,l+' Fehler '+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
