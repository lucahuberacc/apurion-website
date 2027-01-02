// Prüfung der echten Seite nach dem Live-Schalten: richtige Fassung, alle drei Sichten, echte Ortssuche, Bilder, Links. Schreibt nichts, sendet nichts.
// Name bewusst ohne «_check»: pr-checks startet alle uat/*_check.js gegen den lokalen Stand, dieser Test braucht die echte Seite mit Netz.
// URL=https://apurion.com/ node uat/live_site.js   (optional REF=<Ordner mit Soll-Dateien>, OUT, PRINT=1 Bilder ins Protokoll, PW, CHROME, ONLY=chromium)
const pw=require(process.env.PW||'playwright'),fs=require('fs');
const URL=process.env.URL||'https://apurion.com/',REF=process.env.REF,OUT=process.env.OUT||'live-out';fs.mkdirSync(OUT,{recursive:true});
let n=0,bad=0;const gh=(l,m)=>console.log(process.env.GITHUB_ACTIONS?`::${l}::${m.replace(/\r?\n/g,' ')}`:`${l} ${m}`);
const ok=(c,m)=>{n++;if(c)console.log('OK   '+m);else{bad++;gh('error','FEHLER '+m)}return c},wait=ms=>new Promise(r=>setTimeout(r,ms));
async function version(){if(!REF)return;const F=fs.readdirSync(REF);let off=F;
  for(let i=0;i<26&&off.length;i++){if(i)await wait(30000);const next=[];for(const f of off){try{const r=await fetch(URL+f+'?live='+Date.now(),{cache:'no-store'});if(!r.ok||(await r.text())!==fs.readFileSync(REF+'/'+f,'utf8'))next.push(f)}catch(e){next.push(f)}}off=next}
  ok(!off.length,'Live-Seite entspricht dem Stand von main'+(off.length?', abweichend: '+off:''));
  try{gh('notice','Fassung '+(await (await fetch(URL+'sw.js?live='+Date.now())).text()).match(/apurion-v\d+/)[0])}catch(e){}}
/* Abbrüche der Verbindung kommen vor (ECONNRESET am 02.01.2027): drei Versuche, danach bleibt die Prüfung rot */
async function text(u){let e;for(let i=0;i<3;i++){if(i)await wait(3000*i);try{const r=await fetch(u,{signal:AbortSignal.timeout(20000)});if(!r.ok)throw Error('Status '+r.status);return await r.text()}catch(x){e=x}}throw e}
async function links(){let s;try{s=await text(URL+'kaufen.js')}catch(e){return ok(false,'Linkprüfung nicht möglich: kaufen.js nicht ladbar ('+(e.cause&&e.cause.code||e.message)+')')}
  const L=[...new Set([...s.matchAll(/"(https:\/\/[^"]+)"/g)].map(m=>m[1]))];
  for(const u of L){let st=0;for(let i=0;i<2&&!(st>=200&&st<400);i++){try{const r=await fetch(u,{redirect:'follow',signal:AbortSignal.timeout(20000),headers:{'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','accept-language':'de-CH,de'}});st=r.status}catch(e){st=0}}
    if(st===404||st===410)ok(false,'Link tot '+u);else if(st>=200&&st<400)ok(true,'Link '+u);else gh('warning','Link nicht prüfbar ('+(st||'keine Antwort')+') '+u)}}
async function walk(kind,lang,w,h){const tag=`${kind} ${lang} ${w}: `,b=await pw[kind].launch(process.env.CHROME&&kind==='chromium'?{executablePath:process.env.CHROME}:{});
  const c=await b.newContext(Object.assign({viewport:{width:w,height:h},locale:'de-CH',deviceScaleFactor:w<500?2:1},w<500?{isMobile:true,hasTouch:true}:{}));
  await c.addInitScript(l=>{try{if(!localStorage.getItem('apurion.lang'))localStorage.setItem('apurion.lang',l)}catch(e){}},lang);
  await c.route(/goatcounter|gc\.zgo\.at/,r=>r.abort());/* Prüfung zählt nicht als Besuch */
  const p=await c.newPage();p.setDefaultTimeout(20000);const err=[],miss=[];p.on('pageerror',e=>err.push(e.message));p.on('response',r=>{if(r.status()>=400&&r.url().startsWith(URL))miss.push(r.status()+' '+r.url())});
  const shot=async k=>{await wait(500);const f=`${OUT}/${kind}-${lang}-${w}-${k}.png`;await p.screenshot({path:f});if(process.env.PRINT&&w<500&&lang==='de'){const j=await p.screenshot({type:'jpeg',quality:45,scale:'css'});console.log(`IMG ${kind}-${k} ${j.toString('base64')}`)}
    const o=await p.evaluate(w=>[Math.max(document.documentElement.scrollWidth,innerWidth)-w,[...document.querySelectorAll('#view *,#tabbar *')].filter(e=>e.getBoundingClientRect().right>w+1&&!e.closest('svg')&&getComputedStyle(e).position!=='absolute').slice(0,4).map(e=>e.className||e.tagName)],w);ok(o[0]<=1,tag+k+' passt in die Breite'+(o[0]>1?' (+'+o[0]+' px: '+o[1]+')':''));const t=await p.innerText('#view');ok(!/undefined|NaN|\{\d\}/.test(t),tag+k+' ohne fehlerhaften Text')};
  const to=async(x,s)=>{await p.evaluate(v=>{location.hash=v},x);await p.waitForSelector(s);await wait(250)};
  try{const t0=Date.now();await p.goto(URL);await p.waitForSelector('.kin');console.log(tag+'geladen in '+(Date.now()-t0)+' ms');ok((await p.$$('.kin')).length===2,tag+'zwei Einstiege');await shot('1-start');
    await p.click('[data-do="tile:buy"]');await p.waitForSelector('#show');
    const r=await (await p.$('.ksl[data-g=eq] input[type=range]')).boundingBox();await p.mouse.move(r.x+r.width*.36,r.y+r.height/2);await p.mouse.down();await p.mouse.move(r.x+r.width*.6,r.y+r.height/2,{steps:8});await p.mouse.up();
    const eq=await p.$eval('.ksl[data-g=eq]',e=>+e.dataset.v);ok(eq>200000&&eq%50000===0,tag+'Regler lässt sich ziehen: '+eq);await shot('2-filter');
    ok(/[1-9]/.test(await p.innerText('#show')),tag+'Gemeinden: '+await p.innerText('#show'));
    await p.click('[data-dq]');await p.fill('[data-dq]','Seestrasse 10 Thalwil');let found=true;await p.waitForSelector('.kds [data-ll]').catch(()=>{found=false});
    if(ok(found,tag+'amtliche Strassensuche antwortet')){await p.click('.kds [data-ll]');const got=await p.waitForFunction(()=>/Thalwil/.test((document.querySelector('.kdn')||{}).textContent||'')).then(()=>1,()=>0);ok(got,tag+'Strasse wird der Gemeinde zugeordnet: '+await p.innerText('.kdz'))}
    await wait(400);ok(/[1-9]/.test(await p.innerText('#show')),tag+'Gemeinden zur Strasse: '+await p.innerText('#show'));await shot('4-strasse');await p.click('#show');await p.waitForSelector('#lres .kg');
    await wait(1500);ok(await p.$$eval('#lres .kph',e=>e.some(x=>getComputedStyle(x).backgroundImage!=='none')),tag+'Fotos geladen');await shot('5-gemeinden');
    const fav=await p.$eval('.kh',e=>{e.click();return 1});await wait(200);ok(fav&&await p.evaluate(()=>S.saved.length>0),tag+'Favorit gemerkt');
    await to('gemeinde/141','#gbar');ok((await p.$$('#gbar .g2>*')).length===2,tag+'nächster Schritt zur Gemeinde');await to('kaufen/3/141','.kwe');ok((await p.$$('.kwe li')).length===4,tag+'Kauf auf einer Seite');ok(await p.$$eval('.kauf .ko a',a=>a.length===4&&a.every(x=>x.href.startsWith('https://'))),tag+'vier Portale');await shot('6-kauf');
    await to('kaufen/brief/bank','#kta');ok((await p.inputValue('#kta')).includes('Guten Tag'),tag+'Bankanfrage');await shot('7-bank');
    await to('kaufen/steuer','.kbars');await shot('8-steuer');
    await p.reload();await p.waitForSelector('.kauf');ok(await p.evaluate(()=>S.saved.length>0),tag+'Favorit bleibt nach Neuladen');
    /* vor Miete und Anlage: die Zeile gibt es nur beim Kauf zum Selbstwohnen */
    await to('gemeinde/4021','#frc a');await p.click('#frc a');await p.waitForSelector('#frf');ok(await p.inputValue('#fro')==='Baden',tag+'Frage zum Kauf: Gemeinde im Aargau übernommen');await shot('15-frage');
    await to('','.kin');await p.click('[data-do="tile:rent"]');await p.waitForSelector('#show');await shot('9-mieten');await p.click('#show');await p.waitForSelector('#lres .kg');ok((await p.$$('#lres .kg')).length>0,tag+'Mietliste');
    await to('','.kin');await p.click('[data-do="tile:buy"]');await p.click('[data-do="use:inv"]');await p.click('#show');await p.waitForSelector('#lres .kg');await shot('10-anlage');
    await to('markt','#msec');await wait(2500);ok(/\d[.,]\d+\s?%/.test(await p.innerText('#view')),tag+'Zinsen angezeigt');await shot('11-markt');
    await to('karte','#view svg path');await shot('12-karte');await to('favoriten','#view .cmp,#view .empty');await shot('13-favoriten');await to('wohnung','#view input');
    await to('gemeinde/261','#mnews');await wait(2500);const nw=await p.innerText('#mnews');ok(nw.length>30,tag+'Bauprojekte Zürich');ok(!/organänderung|gartengestaltung|klimaanlage/i.test(nw),tag+'nur relevante Bauprojekte');await p.$eval('#mnews',e=>e.scrollIntoView());await shot('14-bauprojekte');
  }catch(e){ok(false,tag+'Abbruch '+e.message.slice(0,250));await p.screenshot({path:`${OUT}/${kind}-${lang}-${w}-abbruch.png`}).catch(()=>{});if(process.env.PRINT)console.log(`IMG ${kind}-abbruch `+(await p.screenshot({type:'jpeg',quality:45,scale:'css'}).catch(()=>Buffer.from(''))).toString('base64'))}
  ok(!err.length,tag+'keine Seitenfehler '+err.slice(0,3).join(' | '));ok(!miss.length,tag+'keine fehlenden Dateien '+miss.slice(0,4));await b.close()}
(async()=>{await version();const O=process.env.ONLY;
  for(const [k,l,w,h] of [['webkit','de',390,844],['chromium','de',390,844],['webkit','en',390,844],['chromium','en',1280,860]])if(!O||O===k)await walk(k,l,w,h);
  if(!process.env.NOLINKS)await links();gh(bad?'error':'notice',`Live-Prüfung: ${n-bad} von ${n} in Ordnung`);process.exit(bad?1:0)})();
