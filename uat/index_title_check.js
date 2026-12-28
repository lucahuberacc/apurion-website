// Seitentitel je Ansicht und Sprache, auch bei Sprachwechsel und Zurück/Vorwärts (28.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_title_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const X={de:['Filter','Wohnung mieten','Eigenheim kaufen','Anlageobjekt kaufen','Karte','Favoriten','Markt','Kauf starten','Meine Wohnung','Rangliste Ertrag','Über apurion'],en:['Filters','Rent a flat','Buy a home','Buy to let','Map','Favourites','Market','Start buying','My home','Return ranking','About apurion'],
 fr:['Filtres','Louer un appartement','Acheter un logement','Acheter pour louer','Carte','Favoris','Marché','Lancer l’achat','Mon logement','Classement rendement','À propos d’apurion'],it:['Filtri','Affittare un appartamento','Comprare casa','Comprare per affittare','Mappa','Preferiti','Mercato','Avviare l’acquisto','Il mio appartamento','Classifica rendimento','Informazioni su apurion'],es:['Filtros','Alquilar piso','Comprar vivienda','Comprar para alquilar','Mapa','Favoritos','Mercado','Iniciar la compra','Mi vivienda','Clasificación por rentabilidad','Acerca de apurion']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),starts=new Set();
 for(const l of Object.keys(X)){const c=await b.newContext({viewport:{width:390,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  await c.addInitScript(x=>{if(!localStorage.getItem('apurion.lang'))localStorage.setItem('apurion.lang',x)},l);await p.goto(URL);await p.waitForSelector('#intro .kin');const st=await p.title();ok(/^apurion – ./.test(st),l+' Start '+st);starts.add(st);
  const ist=async(s,t)=>{const soll=s===st?st:s+' – apurion';await p.waitForFunction(x=>document.title===x,soll,{timeout:4000}).catch(()=>{});const i=await p.title();ok(i===soll,`${l} ${t}: ${i} statt ${soll}`)};
  const to=(h,q)=>p.evaluate(([h,q])=>{if(q){S.q=Object.assign({},DEF,q);S.sort=qSort(S.q);save()}location.hash=h},[h,q]);const x=X[l];
  await to('filter',{path:'live',focus:'afford'});await ist(x[0],'Filter');
  await to('liste',{path:'live',focus:'rent'});await ist(x[1],'Mieten');await to('');await ist(st,'Start');await to('liste',{path:'live',focus:'afford'});await ist(x[2],'Kaufen');await to('');await to('liste',{path:'inv',focus:'ret'});await ist(x[3],'Anlage');
  for(const [h,i] of [['karte',4],['karte/ag',4],['favoriten',5],['markt',6],['kaufen/3/141',7],['kaufen/steuer',7],['wohnung',8],['rendite',9],['ueber',10]]){await to(h);await ist(x[i],h)}
  await to('gemeinde/141');await ist('Thalwil','Gemeinde');await to('gemeinde/4001');await ist('Aarau','Gemeinde Aargau');
  await p.goBack();await ist('Thalwil','Zurück');await p.goBack();await ist(x[10],'Zurück');await p.goForward();await ist('Thalwil','Vorwärts');
  // Bedienung: Kachel, Filter, Resultate, dann Sprache wechseln
  await to('');await p.waitForSelector('[data-do="tile:rent"]');await p.click('.kpick [data-ki="0"]');await p.click('[data-do="tile:rent"]');await ist(x[0],'Kachel Mieten');await p.waitForSelector('#show');await p.click('#show');await ist(x[1],'Resultate Mieten');
  const k=l==='fr'?'it':'fr';await p.evaluate(k=>{localStorage.setItem('apurion.lang',k);setLang(k,true)},k);{const s=X[k][1]+' – apurion',i=await p.title();ok(i===s,`${l}→${k} Sprachwechsel ${i}`)}await p.goBack();{const s=X[k][0]+' – apurion';await p.waitForFunction(s=>document.title===s,s,{timeout:4000}).catch(()=>{});ok(await p.title()===s,`${l}→${k} zurück zum Filter`)}
  // Name aus den Daten bleibt Text
  await p.evaluate(()=>{DATA.m['141'].n='<b>A&B</b>';location.hash='gemeinde/141'});await p.waitForFunction(()=>/^<b>A&B<\/b> – apurion$/.test(document.title),null,{timeout:4000}).catch(()=>{});ok(await p.title()==='<b>A&B</b> – apurion',l+' Name als Text');
  ok(!err.length,l+' Fehler '+err[0]);await c.close()}
 ok(starts.size===5,'Starttitel in fünf Sprachen');
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
