// «Neu in {Gemeinde}» (Auftrag Luca 2.1.2027): Steuerfuss nur bei Änderung, Medianpreis, Ablauf alter Angaben, Aargau, Mieter. Gegen die Rohdaten gerechnet.
// Aufruf: URL=http://localhost:8765/ node uat/index_neu_gemeinde_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),J=async x=>(await fetch(URL+x)).json();
 const Z=await J('data/demo.json'),A=await J('data/demo_ag.json'),SZ=await J('data/steuer_zh.json'),SA=await J('data/steuer_ag.json'),py=Z.meta.priceYears[1];
 const open=async(l,w,ohne)=>{const c=await b.newContext({viewport:{width:w,height:844},serviceWorkers:'block'});await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);const p=await c.newPage();p.setDefaultTimeout(15000);p.err=[];p.on('pageerror',e=>p.err.push(e.message));
  await p.route(u=>!u.href.startsWith(URL),r=>r.abort());if(ohne)await p.route(ohne,r=>r.abort());await p.goto(URL);await p.waitForSelector('.kin');return p};
 const p=await open('de',390);
 /* Alle Gemeinden beider Kantone, direkt nach dem Steuerjahr und nach Ablauf */
 for(const [kt,D,T] of [['zh',Z,SZ],['ag',A,SA]]){const ty=D.meta.taxYear,i=ty-T.meta.y0;
  const R=await p.evaluate(async([kt,ty,py])=>{await agLoad();S.q=Object.assign({},DEF,{path:'live',focus:'afford',type:'etw'});const V=await stLoad(kt),o={};withK(kt,()=>{for(const b of Object.keys(DATA.m)){const g=d=>{const e=document.createElement('ul');e.innerHTML=neuFacts(b,V,d);return Object.fromEntries([...e.children].map(l=>[l.dataset.neu,l.innerText||l.textContent]))};
    S.q.focus='afford';const r=[g(new Date(ty+1,2,31)),g(new Date(ty+1,3,1)),g(new Date(py+2,3,1))];S.q.focus='rent';r.push(g(new Date(ty,6,1)));o[b]=r}});return o},[kt,ty,py]);
  ok(Object.keys(R).length===Object.keys(D.m).length,kt+' alle Gemeinden');
  for(const[g,[x,spaet,alt,miete]]of Object.entries(R)){const l=T.m[g]||[],ch=l[i]!=null&&l[i-1]!=null&&l[i]!==l[i-1],s=(x.steuer||'').replace(/\u00a0/g,' ');
   ok(!!x.steuer===ch,g+' Steuerfuss nur bei Änderung');if(ch)ok(s.startsWith(`Steuerfuss ${ty}: ${l[i].toLocaleString('de-CH')} % statt ${l[i-1].toLocaleString('de-CH')} %`)&&s.includes(l[i]<l[i-1]?'tiefer':'höher'),g+' '+s);
   ok(l[i]==null||l[i]===D.m[g].tax,g+' gleich wie Kachel');ok(!!x.kanton===(kt==='ag'&&T.meta.canton[i]!==T.meta.canton[i-1]),g+' Kanton');ok(!spaet.steuer&&!spaet.kanton&&!alt.preis,g+' abgelaufen');
   ok(!!miete.steuer===ch&&!miete.preis,g+' Mieter ohne Kaufpreis');ok(!!x.preis===(kt==='zh'&&!!(D.m[g].etw||{})[py]),g+' Preis')}}
 /* Quellen: je gezeigte Zeile genau ihre Seite (Befund ChatGPT 2.1.2027: Medianpreis verlinkte auf die Steuerfüsse) */
 await p.evaluate(()=>{S.q=null});for(const[g,will]of[['141',['preis']],['155',['steuer','preis']],['4021',null]]){await p.evaluate(g=>{location.hash='gemeinde/'+g},g);await p.waitForFunction(n=>{const e=document.querySelector('#mnews .sinf');return e&&document.querySelector('.gnm h2').textContent===n},(Z.m[g]||A.m[g]).n);
  const q=await p.evaluate(()=>[...document.querySelectorAll('#mnews .sinf a[href*="zh.ch/"],#mnews .sinf a[href*="ag.ch/"]')].filter(a=>!/daten\.statistik/.test(a.href)).map(a=>[a.dataset.q||'',a.getAttribute('href')])),U={steuer:'https://www.zh.ch/steuerfuesse',preis:'https://www.zh.ch/de/planen-bauen/raumplanung/immobilienmarkt/immobilienpreise.html'};
  ok(JSON.stringify(q)===JSON.stringify(will?will.map(k=>[k,U[k]]):[['',A.meta.src.taxUrl]]),g+' Quellen '+JSON.stringify(q))}
 const g0=Object.keys(SZ.m).find(g=>SZ.m[g].at(-1)!==SZ.m[g].at(-2));await p.context().close();
 /* Seite selbst: kein Überlauf, Verlauf öffnet, übersetzt; Aargau ohne RSS-Knopf; Bauprojekte nicht ladbar */
 await Promise.all([['de',390],['fr',320],['it',320],['en',390],['es',320]].map(async([l,w])=>{const p=await open(l,w,l==='de'&&/data\/news\.json/);
  for(const g of [g0,'4021']){await p.evaluate(g=>{location.hash='gemeinde/'+g},g);await p.waitForFunction(n=>{const e=document.querySelector('#mnews .sinf');return e&&document.querySelector('.gnm h2').textContent===n},(Z.m[g]||A.m[g]).n);
   const r=await p.evaluate(()=>{const e=document.querySelector('#mnews');e.querySelector('.sinf').open=true;return{t:e.innerText,rss:!!e.querySelector('[data-rss]'),w:document.documentElement.scrollWidth-innerWidth}}),u=l+g+' ';
   ok(r.w<=0&&!/undefined|NaN|null|\{\d\}/.test(r.t),u+r.w+r.t);ok(r.rss===(g!=='4021'),u+'RSS');if(l!=='de')ok(!/Steuerfuss|statt|tiefer|Medianpreis|Baugesuche zeigen|gilt im/.test(r.t.replace(/Original:.*/g,'')),u+'deutsch '+r.t);else if(g!=='4021')ok(/nicht geladen/.test(r.t)&&/Steuerfuss/.test(r.t),'Bauprojekte nicht ladbar, Rest bleibt');
   const v=p.locator('#nfact [data-stv]');if(await v.count()){await v.click();await p.waitForSelector('#lsheet.sts svg');await p.keyboard.press('Escape')}}
  ok(!p.err.length,l+' '+p.err);await p.context().close()}));
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
