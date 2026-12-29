// Ein Wort je Sache (Luca 28.12.2026; Steuerfuss EN «Tax multiplier», ES «Multiplicador fiscal» seit 29.12.2026): alte Begriffe tauchen auf den Hauptseiten in keiner Sprache mehr auf. Lange Erklärungen unter «Info» und Rechenwege sind ausgenommen,
// ebenso die Quellenangabe der Autozeiten («OpenStreetMap-Routing (FOSSGIS), Fahrzeit …», steht so in data/demo.json).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_begriffe_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const ALT={de:/Wertentwicklung|Preisanstieg|Preisveränderung|Preisentwicklung|Wertzuwachs|Wertsteigerung|Arbeitsweg|(?<!FOSSGIS\), )Fahrzeit|kurzer Weg|Steuersatz|Eigenmittel|Merkliste|Mietangebote|gesparte Miete|Gesamtrendite/i,
 en:/price (rise|growth|increase|change)|price trend (\S+ )?since|change in value|value (growth|trend)|rise in value|\bcommut|short trip|^tax rate\b|\btax rate \d|^municipal tax rate \d|\bequity\b|from saved|\brentals\b/i,
 fr:/hausse|évolution d(es prix|e la valeur)|plus-value|variation des prix|(?<!temps de )\btrajet|coeff\.|coefficient d’impôt|voir les locations/i,
 it:/aumento de[il]|aumento prezzi|aumento di valore|(evoluzione|andamento) del valore|andamento dei prezzi|variazione dei prezzi|tragitto|capitale proprio|fondi propri|rendimento da affitto|vedi gli affitti/i,
 es:/\bsubida|evolución del (valor|precio)|aumento de valor|revalorización|variación del precio|trayecto|coef(\.|iciente)|^tipo impositivo municipal \d|capital propio|ver alquileres|^tipo impositivo|tipo impositivo \d/i};
const NEU={de:['Wachstum','Mietrendite','Bruttorendite','Reisezeit','Steuerfuss','Favoriten','Inserate ansehen'],en:['Growth','Rental yield','Gross return','Travel time','Tax multiplier','Favourites','View listings'],
 fr:['Croissance','Rendement locatif','Rendement brut','Temps de trajet','Coefficient fiscal','Favoris','Voir les annonces'],it:['Crescita','Rendimento locativo','Rendimento lordo','Tempo di viaggio','Moltiplicatore','Preferiti','Vedi gli annunci'],
 es:['Crecimiento','Rentabilidad del alquiler','Rentabilidad bruta','Tiempo de viaje','Multiplicador fiscal','Favoritos','Ver anuncios']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(ALT)){const c=await b.newContext({viewport:{width:320,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');const all=[];
  // Text der ganzen Seite samt zugeklappten Bereichen, Auswahllisten und Beschriftungen; ohne Info und Rechenwege
  const look=async t=>{await p.waitForTimeout(150);const r=await p.evaluate(()=>{const x=[];for(const root of document.querySelectorAll('#top,#view,#tabbar,.toast,[role=dialog]')){const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
     while(w.nextNode()){const e=w.currentNode.parentElement;if(!e.closest('script,style,.sinf>:not(summary),.ki>:not(summary),.calc>:not(summary),.frm>:not(summary)'))x.push(w.currentNode.textContent.trim())}
     for(const e of root.querySelectorAll('[aria-label],[title]'))x.push(e.getAttribute('aria-label')||'',e.getAttribute('title')||'')}
    // nichts abgeschnitten: Seite nicht breiter als 320 px, kein Text ragt aus Taste, Zeile oder Titel
    const cut=[...document.querySelectorAll('#view button,#view .ifx small,#view .kgw b,#view .cmpx th,#view .glance small,#view h2,#view h3,#favbar span,.toast')].filter(e=>e.getClientRects().length&&getComputedStyle(e).position!=='absolute'&&e.clientWidth&&e.scrollWidth>e.clientWidth+1).map(e=>e.className+': '+e.textContent.slice(0,40));
    return{x:x.filter(Boolean),ov:document.documentElement.scrollWidth<=innerWidth+1,cut}});
   const bad=[...new Set(r.x.filter(s=>ALT[l].test(s)))];ok(r.x.length>5&&!bad.length,`${l} ${t}: ${bad.slice(0,4).join(' | ').slice(0,300)}`);ok(r.ov&&!r.cut.length,`${l} ${t} abgeschnitten: ${r.ov} ${r.cut.slice(0,4).join(' | ')}`);all.push(...r.x);
   if(OUT)await p.screenshot({path:`${OUT}/${l}-${t.replace(/\W+/g,'-')}.png`,fullPage:true})};
  await look('Start');for(let i=0;i<6;i++){await p.evaluate(i=>{const e=document.getElementById('dt'+i);if(e)e.click()},i);await look('Start Rubrik '+i)}
  for(const [who,q] of [['ohne Suche',null],['mieten',{path:'live',focus:'rent'}],['wohnen',{path:'live',focus:'afford',eq:3000000,inc:2000000}],['vermieten',{path:'inv',focus:'ret',eq:3000000,inc:2000000}]]){
   const go=async(h,s)=>{await p.evaluate(([q,h])=>{S.q=q&&Object.assign({},DEF,q);S.saved=['198','230','118'];if(q)S.sort=qSort(S.q);save();if(location.hash==='#'+h)route();else location.hash=h},[q,h]);await p.waitForSelector(s,{state:'attached'})};
   if(q){await go('liste','#lres .kg');await look(who+' Liste');await go('filter','#kst');await look(who+' Filter')}
   await go('favoriten','.cmpx');await look(who+' Favoriten');await go('gemeinde/198','.glance');await look(who+' Gemeinde');
   const ins=await p.$('[data-ins]');if(ins){await p.evaluate(()=>document.querySelector('[data-ins]').click());await look(who+' Inserate');await p.evaluate(()=>closeSheet())}
   await p.evaluate(()=>toggleSave('198'));await look(who+' Meldung')}
  await p.evaluate(()=>{location.hash='rendite'});await p.waitForSelector('.yb');await look('Rangliste');await p.evaluate(()=>{location.hash='markt'});await look('Markt');await p.evaluate(()=>{location.hash='karte'});await p.waitForSelector('svg path',{state:'attached'});
  for(const k of await p.evaluate(()=>mLay().map(x=>x[0]))){await p.evaluate(k=>{MS.l=k;vMap()},k);await look('Karte '+k)}
  for(const w of NEU[l])ok(all.some(s=>s.toLowerCase().includes(w.toLowerCase())),`${l} neuer Begriff fehlt: ${w}`);ok(!err.length,`${l} Fehler: ${err[0]}`);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
