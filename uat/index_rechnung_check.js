// Antippen einer Kennzahl (Luca 01.01.2027): Blatt mit Rechenweg und Vergleich der Kantone. Gegen die Rohdaten gerechnet, jede Kachel, beide Kantone, fünf Sprachen, 320 und 390 px, Ausfall der Daten.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_rechnung_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}},num=s=>+String(s).replace(/\D/g,''),med=a=>{a=a.slice().sort((x,y)=>x-y);const i=(a.length-1)/2;return(a[Math.floor(i)]+a[Math.ceil(i)])/2};
const DE=/(?<![\p{L}])(und|der|die|das|für|Preis|Miete|Mieten|Kanton|Gemeinde|Wohnung|Schweiz|Genf|geschätzt|Spanne|Durchschnitt|Unterhalt|Vergleich|Verkäufe|Jahr)(?![\p{L}])/u;
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),J=async x=>(await fetch(URL+x)).json(),Z=await J('data/demo.json'),A=await J('data/demo_ag.json'),RC=await J('data/rents_canton.json'),KC=await J('data/cantons.json'),I=Z.meta.impi;
 const neu=r=>Math.round(r*I.rent.now/I.rent.dec[2023]*1.2/10)*10,price=(m,t)=>{const s=m[t]||{},y=Math.max(...Object.keys(s).map(Number).filter(y=>y>=2023));if(!s[y])return null;const k=t==='efh'?'efh':'egw',ix=m.it&&!m.pe?I.now[k][m.it]/I.yr[y][k][m.it]:1;return Math.round(s[y]*ix/1000)*1000},
  mid=(D,t)=>med(Object.values(D.m).map(m=>price(m,t)).filter(Boolean)),short=v=>v>=1e6?String(+(v/1e6).toFixed(2)):Math.round(v/1000)+'k';
 const open=async(l,w,block)=>{const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',deviceScaleFactor:OUT?2:1}),p=await c.newPage();p.err=[];p.setDefaultTimeout(8000);p.on('pageerror',e=>p.err.push(e.message));
  await c.route('**/*',r=>{const u=r.request().url();return !u.startsWith(URL)||block&&block.test(u)?r.abort():r.continue()});await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);await p.goto(URL);await p.waitForSelector('.kin');
  p.to=async(g,q)=>{await p.evaluate(async([g,q])=>{S.q=Object.assign({},DEF,q);if(isAgB(g))await agLoad();location.hash='x';location.hash='gemeinde/'+g},[g,q]);await p.waitForSelector('.gd .rgt');await p.waitForTimeout(350)};
  p.tap=async(k,i=0)=>{await p.locator(`[data-rg="${k}"]`).nth(i).click();await p.waitForFunction(()=>document.querySelector('#lsheet.rgs')&&!document.querySelector('#rgc .spin'));return p.evaluate(()=>{const s=document.querySelector('#lsheet'),r=s.getBoundingClientRect();return{t:s.innerText.replace(/[\u00a0\u202f]/g,' '),big:s.querySelector('.stn b').textContent,
   rows:[...s.querySelectorAll('tbody tr')].map(r=>r.cells[1].textContent.replace(/\u00a0/g,' ')),cmp:[...s.querySelectorAll('#rgc li')].map(l=>[l.querySelector('span').textContent,l.querySelector('b').textContent.replace(/\u00a0/g,' ')]),wide:document.documentElement.scrollWidth-innerWidth,sw:s.scrollWidth-s.clientWidth,top:r.top,
   cut:[...s.querySelectorAll('td,th,li span,li b')].filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth&&getComputedStyle(e).display!=='inline').map(e=>e.textContent)}})};
  p.shut=()=>p.keyboard.press('Escape');return p};
 const own={path:'live',focus:'afford'},rent={path:'live',focus:'rent'},inv={path:'inv',focus:'ret',eq:400000,inc:200000};
 const zahlen=async()=>{const p=await open('de',390);
  for(const g of ['230','261','198']){await p.to(g,own);const m=Z.m[g];
   let r=await p.tap('rent');ok(num(r.rows[0])===m.rent.r4&&num(r.rows[2])===neu(m.rent.r4)&&num(r.big)===neu(m.rent.r4),g+' Miete '+r.rows);
   ok(JSON.stringify(r.cmp.slice(1).map(x=>num(x[1])))===JSON.stringify(['zh','ag','bl','ge','tg','ch'].map(k=>neu(RC.cantons[2023][k]))),g+' Mieten der Kantone '+JSON.stringify(r.cmp));ok(!/Keine vergleichbaren/.test(r.t),g+' alle Kantone mit Miete');await p.shut();
   for(const k of ['buy','stress']){r=await p.tap(k);const v=r.rows.map(num);ok(v[2]+v[3]+v[4]===v[5]&&v[5]===num(r.big),g+' '+k+' geht auf '+r.rows);ok(r.cmp.length===3&&/Aargau ist geschätzt/.test(r.t)&&/Keine vergleichbaren Werte: Basel-Landschaft, Genf, Thurgau/.test(r.t),g+' '+k+' Kantone '+r.cmp);await p.shut()}
   r=await p.tap('price');ok(r.cmp[0][1].replace(/\s/g,' ')===r.big.replace(/\s/g,' ')&&r.cmp[1][1].includes(short(mid(Z,'etw')))&&r.cmp[2][1].includes(short(mid(A,'etw'))),g+' Preis '+JSON.stringify(r.cmp));await p.shut()}
  await p.to('230',{...own,type:'efh'});let r=await p.tap('price');const G=KC.c.ge,y=G.years[1],s={};for(const[b,v]of Object.entries(G.efh))if(v[y])s[G.efh_grp[b]&&G.efh_grp[b][y]||b]=v[y];
  ok(r.cmp.length===4&&r.cmp[3][1].includes(short(med(Object.values(s))))&&r.t.includes('Genf: Preise '+y)&&/Keine vergleichbaren Werte: Basel-Landschaft, Thurgau/.test(r.t),'Häuser mit Genf '+JSON.stringify(r.cmp));await p.shut();
  /* Nach dem Vergleich zeigt die Seite weiter ihren eigenen Kanton */
  ok(await p.evaluate(()=>DATA===DATZ),'Kanton Zürich bleibt');await p.to('4003',own);r=await p.tap('rent');ok(r.cmp[1][0]==='Kanton Aargau'&&/Preisniveau geschätzt/.test(r.t),'Buchs: geschätzte Miete, eigener Kanton zuerst');ok(await p.evaluate(()=>DATA===DATG),'Kanton Aargau bleibt');await p.shut();
  /* Tastatur: öffnen, im Blatt bleiben, schliessen, Fokus zurück; Zurück-Taste schliesst */
  await p.focus('[data-rg="rent"]');await p.keyboard.press('Enter');await p.waitForSelector('#lsheet.rgs');for(let i=0;i<4;i++)await p.keyboard.press('Tab');ok(await p.evaluate(()=>!!document.activeElement.closest('#lsheet')),'Fokus im Blatt');await p.shut();ok(await p.evaluate(()=>!document.getElementById('lsheet')&&document.activeElement.dataset.rg==='rent'),'Fokus zurück');
  await p.tap('rent');await p.goBack();await p.waitForFunction(()=>!document.getElementById('lsheet'));ok(!p.err.length,'Fehler '+p.err);await p.context().close()};
 const ausfall=async()=>{const p=await open('de',390,/rents_canton|demo_ag/);await p.to('230',own);let r=await p.tap('rent');ok(/Gerade nicht verfügbar: Zürich/.test(r.t)&&r.rows.length===3&&r.cmp.length===1,'Mieten nicht ladbar '+r.t);await p.shut();r=await p.tap('price');ok(/Gerade nicht verfügbar: Aargau/.test(r.t)&&!/Aargau ist/.test(r.t)&&r.cmp.length===2,'Aargau nicht ladbar '+r.t);ok(!p.err.length,'Ausfall '+p.err);await p.context().close()};
 /* Alle Gemeinden: Aus den sichtbaren Zahlen nachgerechnet. Gehen sie nicht auf, muss der Satz dastehen, sonst nicht (Prüfung ChatGPT und Claude Luca 01.01.2027) */
 const runden=async()=>{const p=await open('de',390),R=await p.evaluate(async()=>{const R=await rateData(),F=await fcLoad(),o=[];await agLoad();for(const kt of ['zh','ag'])withK(kt,()=>{for(const[b,m]of Object.entries(DATA.m))for(const t of ['etw','efh'])for(const k of t==='etw'?['price','rent','buy','stress','m2','m100','ry','total','mw']:['price','mw']){const x={b,m,t,q:DEF,R,w:worth(F,b,t)},h=(k==='buy'||k==='stress')&&!rentCHF(m)?null:Rechn.how(k,x);if(h&&h.s.length)o.push([kt,b,k+t,!!h.off,h.s.map(r=>[r[0],r[1]])])}});return o});
  const val=s=>{const t=s.replace(/[\u00a0\u202f]/g,' ').replace('−','-'),v=parseFloat((t.match(/[+-]?\d[\d'’.]*/)||['NaN'])[0].replace(/['’]/g,''));return/Mio/.test(t)?Math.round(v*1e6):/\dk/.test(t)?v*1e3:v},proz=s=>val(s.match(/[+−-]?[\d.]+\s%/)[0]),zeig=v=>v>=1e6?Math.round(v/1e4)*1e4:Math.round(v/1e3)*1e3,nah=(a,b,t)=>Math.abs(a-b)<=t+1e-6,z={},mit={};
  for(const[kt,b,kind,off,s]of R){const v=s.map(r=>val(r[1])),k=kind.slice(0,-3);let auf=true;
   if(k==='price')auf=kt==='ag'||s.length<2||zeig(v[0]*(1+proz(s[1][0])/100))===v[1];
   else if(k==='rent')auf=nah(v[0]*(1+proz(s[1][0])/100),v[1],1)&&nah(v[1]*1.2,v[2],5);
   else if(k==='buy'||k==='stress'){auf=zeig(.8*v[0])===v[1]&&nah(v[1]*R_(s[2][0])/1200,v[2],5)&&nah(v[0]/1200,v[3],5)&&nah((v[1]-v[0]*2/3)/180,v[4],5);ok(v[2]+v[3]+v[4]===v[5],kt+b+k+' Summe '+v)}
   else if(k==='m2'){const J=s.filter(r=>/÷/.test(r[0]));auf=J.every(r=>{const[a,g]=r[0].replace(/^\d{4}: /,'').split('÷');return nah(val(a)/val(g),val(r[1]),5)});if(kt==='ag')ok(J.every(r=>r[1].startsWith('≈')),b+' Aargau m² mit ≈')}
   else if(k==='m100')auf=zeig(v[0]*100)===v[1];
   else if(k==='ry')auf=nah(v[0]*12,v[1],0)&&Math.round(v[1]/v[2]*1000)/10===v[3];
   else if(k==='total')auf=nah(v[0]+v[1],v[2],.01);
   else if(k==='mw')auf=Math.round((v[0]/v[1]-1)*100)===v[2]||Math.round((v[0]/v[1]-1)*100)===0&&v[2]===0;
   ok(auf!==off,[kt,b,kind,'aufgehen',auf,'Satz',off,JSON.stringify(s)].join(' '));z[kt+k]=(z[kt+k]||0)+1;if(off)mit[kt+k]=(mit[kt+k]||0)+1}
  console.log('Rundungssatz '+JSON.stringify(mit)+' von '+JSON.stringify(z));ok(z.zhry>50&&z.agry>190&&mit.agm2>100&&mit.zhtotal>0,'genug geprüft');
  await p.to('4196',own);ok(/Mit ungerundeten Werten gerechnet\./.test((await p.tap('m2')).t),'Fahrwangen Satz im Blatt');ok(!p.err.length,'Runden '+p.err);await p.context().close()},R_=s=>parseFloat(s.match(/([\d.]+)\s*%/)[1]);
 const layout=async(l,w)=>{const p=await open(l,w);for(const [g,q] of [['230',own],['261',own],['230',inv],['230',{...own,type:'efh',d2:{dest:'zug',dn:'',da:''}}],['4003',inv],['4001',own],['4003',rent]]){await p.to(g,q);const t=[l,w,g,q.focus,q.type||''].join(' ')+' ';
   const k=await p.evaluate(()=>{const B=[...document.querySelectorAll('.gd .rgt button')];return{k:B.map(b=>b.dataset.rg),bad:B.filter(b=>{const r=b.getBoundingClientRect();return r.width<44||r.height<44||b.tagName!=='BUTTON'||b.getAttribute('aria-haspopup')!=='dialog'}).length,size:[...document.querySelectorAll('.gd .g3')].every(g=>new Set([...g.children].map(e=>e.offsetWidth+'x'+e.offsetHeight)).size===1)}});
   ok(k.k.length>=2&&!k.bad&&k.size,t+'Kacheln '+JSON.stringify(k));const seen={};
   for(const a of k.k){const i=seen[a]=(seen[a]??-1)+1;if(i)continue;const r=await p.tap(a),u=t+a+' ';ok(r.wide<=0&&r.sw<=0&&r.top>=0&&!r.cut.length,u+'Layout '+JSON.stringify([r.wide,r.sw,r.top,r.cut]));ok(r.t.length>40&&!/NaN|undefined|null|\{\d\}/.test(r.t),u+r.t);if(l!=='de'){const x=r.t.split('\n').filter(s=>DE.test(s));ok(!x.length,u+'deutsch: '+x[0])}
    if(OUT&&w===390&&l!=='it')await p.screenshot({path:`${OUT}/${l}-${g}-${q.focus}-${a}.png`});await p.shut()}}
  ok(!p.err.length,l+w+' '+p.err);await p.context().close()};
 await Promise.all([zahlen(),ausfall(),runden(),...['de','en','fr','it','es'].flatMap(l=>[320,390].map(w=>layout(l,w)))]);
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
