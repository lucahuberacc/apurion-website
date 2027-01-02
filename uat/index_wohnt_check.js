// Wer hier wohnt (Entwurf, Luca 2.1.2027): Karte auf der Gemeindeseite stimmt mit data/residents.json, zu kleine Gruppen fehlen, Staatsangehörigkeit ohne Vergleich,
// zählt nicht in Suche und Rangliste, alle Sprachen ohne Deutsch, nichts abgeschnitten, kaputte Daten zeigen nichts.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_wohnt_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Wer hier wohnt','83 % mit Schweizer Pass, 17 % ohne.'],en:['Who lives here','83 % with a Swiss passport, 17 % without.'],fr:['Qui habite ici','83 % avec un passeport suisse, 17 % sans.'],it:['Chi abita qui','83 % con passaporto svizzero, 17 % senza.'],es:['Quién vive aquí','83 % con pasaporte suizo, 17 % sin él.']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const [w,dark] of [[320,0],[390,1]]){const c=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:OUT?2:1,locale:l+'-CH',reducedMotion:'reduce',colorScheme:dark?'dark':'light'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);
  const D=(await (await c.request.get(URL+'data/residents.json')).json()).byBfs,
   open=async x=>{await p.goto(URL+'?x='+x+'#gemeinde/'+x);await p.waitForSelector('#wohnt:not([hidden])');return p.evaluate(()=>{const e=document.querySelector('#wohnt');return{txt:e.innerText.replace(/\u00a0/g,' '),all:e.textContent.replace(/\u00a0/g,' '),t:[...e.querySelectorAll('.g3 b')].map(x=>x.textContent.replace(/\u00a0/g,' ')),a:[...e.querySelectorAll('.wal b')].map(x=>parseInt(x.textContent)),w:[...e.querySelectorAll('.wab i')].map(x=>x.offsetWidth),
     cut:document.documentElement.scrollWidth>innerWidth+1||[...e.querySelectorAll('.g3>div,.g3 b,.g3 small,.wal li,.wal span')].some(x=>x.scrollWidth>x.clientWidth+1&&getComputedStyle(x).display!=='inline')}})};
  const check=(e,x,k)=>{const d=D[x];ok(e.t.length===3&&e.t[0].replace(/\D/g,'')===String(d.p)&&e.t[1].replace(/[^\d−]/g,'')===String(Math.round(d.g)).replace('-','−')&&/^CHF /.test(e.t[2])&&e.t[2].replace(/\D/g,'')===String(Math.round(d.i/1000)*1000),t+k+' Kacheln '+e.t);
   ok(e.a.every((v,i)=>v===Math.round(d.a[i]))&&e.a.length===3&&e.w.every((v,i)=>Math.abs(v/e.w.reduce((a,z)=>a+z)*100-d.a[i])<1.5),t+k+' Alter '+e.a+' '+e.w);ok(!e.cut,t+k+' abgeschnitten');ok(!/undefined|NaN|\{\d\}|null/.test(e.all)&&(l==='de'||!/Bevölkerung|Steuerbares|Jahre|Kinder|Schweizer|Gezählt|Sonderfälle|Stand vor|seit der|üblich|geschätzt/i.test(e.all)),t+k+' Text '+e.all)};
  const e=await open('14');check(e,'14','Wettswil');ok(e.txt.includes(W[l][0])&&e.txt.includes(W[l][1]),t+'Pass '+e.txt);
  // Pass: nur dieser eine Satz, kein Vergleichswert daneben
  ok((e.txt.match(/17 %/g)||[]).length===1,t+'Pass mehrfach');
  if(OUT)await p.locator('#wohnt').screenshot({path:`${OUT}/wohnt-${l}-${w}.png`});
  await p.click('#wohnt summary');ok(await p.evaluate(()=>{const a=document.querySelector('#wohnt details a');return a&&a.href.startsWith('https://www.pxweb.bfs.admin.ch/')&&document.documentElement.scrollWidth<=innerWidth+1}),t+'Quelle');
  check(await open('261'),'261','Zürich');
  const br=await open('4095');check(br,'4095','Brugg');ok(D['4095'].z===2026&&/2026/.test(br.all)&&!/2026/.test(e.all)&&br.all.includes('Villnachern')&&!e.all.includes('Villnachern'),t+'Hinweis Fusion');
  check(await open('4311').catch(()=>open('4001')),await p.evaluate(()=>location.hash.split('/')[1]),'Aargau');
  // Einkommen nur in dieser Karte, nicht nochmals unter «Alle Zahlen und Quellen» (Aargau, Befund Apurion 2.1.2027)
  const dop=await p.evaluate(()=>[T('Medianes steuerbares Einkommen'),T('Steuerbares Einkommen')].map(x=>document.querySelector('#view').textContent.split(x).length-1));ok(dop[0]===0,t+'Einkommen doppelt '+dop);
  const wi=await open('4288');check(wi,'4288','Wiliberg');ok(D['4288'].f==null&&D['4288'].k==null&&!/Pass|passport|passeport|passaporto|pasaporte/.test(wi.txt),t+'kleine Gruppe '+wi.txt);
  // zählt nirgends mit
  ok(await p.evaluate(()=>{const s=x=>JSON.stringify(x),v=s(DATA.m);return Promise.resolve(resLoad()).then(d=>s(DATA.m)===v&&!Object.values(DATA.m).some(m=>'foreign' in m)&&!/RES\b|resLoad|residents/.test(String(compute)+String(listResults)))}),t+'Suche');
  ok(!err.length,t+err[0]);await c.close()}
 // kaputte oder fehlende Datei: keine Karte, Seite geht
 for(const body of ['{}','{"meta":{"year":2025,"from":2015,"incYear":2023},"byBfs":{"14":{"p":"<img src=x>","a":["<b>",1,2]}}}',null]){const c=await b.newContext({viewport:{width:390,height:844}}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  await c.route('**/data/residents.json',r=>body==null?r.fulfill({status:500}):r.fulfill({contentType:'application/json',body}));await p.goto(URL+'#gemeinde/14');await p.waitForSelector('#schulen:not([hidden])');ok(await p.evaluate(()=>document.querySelector('#wohnt').hidden)&&!err.length,'kaputt '+body+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})();
