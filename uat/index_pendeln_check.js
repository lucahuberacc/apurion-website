// Rangliste Pendeln (Luca 02.01.2027): kürzeste Reisezeit oder meiste Verbindungen pro Stunde. Werte, Reihenfolge und Lücken stimmen mit data/demo*.json, alle Sprachen, Zürich und Aargau.
// Aufruf: URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_pendeln_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','en','fr','it','es'])for(const w of l==='de'?[320,390,1280]:[320]){const c=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:OUT?2:1,locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#db7 .dtop b');
  for(const k of ['zh','ag']){const t=`${l} ${w} ${k}: `,M=(await (await c.request.get(URL+'data/demo'+(k==='ag'?'_ag':'')+'.json')).json()).m;
   if(k==='ag'){await p.click('.kpick [data-ki="1"]');await p.waitForFunction(()=>DATG&&dCanton.i===1&&document.querySelector('#db7 .dtop button')?.dataset.b.startsWith('4'));await p.click('#db7 [data-dp=time]')}
   // selbst das Ziel: nicht in der Rangliste; ohne Wert: ebenfalls nicht, aber gezählt
   const ziel=k==='zh'?['261']:['4001','4021'],W=m=>k==='zh'?m.pt&&[m.pt.min,m.pt.ph]:m.nc&&[m.nc[1],m.nc[2]],E=Object.keys(M).filter(x=>!ziel.includes(x)&&W(M[x]));
   if(await p.$eval('#db7',e=>e.classList.contains('col')))await p.click('#db7 .dlmb');
   for(const m of ['time','ph']){await p.click(`#db7 [data-dp=${m}]`);const i=m==='time'?0:1,R=await p.$$eval('#dr7 .ybr',e=>e.map(x=>({b:x.dataset.b,v:x.querySelector('b').textContent,w:parseFloat(x.querySelector('i').style.width)})));
    const key=x=>{const [a,h]=W(M[x]);return i?-h*1e4+a:a*1e4-h},mx=Math.max(...E.map(x=>W(M[x])[i]));
    ok(R.length===E.length&&!R.some(x=>ziel.includes(x.b))&&R.every((x,j)=>{const v=W(M[x.b])[i];return(i?x.v===(v>=16?'16+':String(v)):parseInt(x.v)===v)&&Math.abs(x.w-v/mx*100)<.1&&(!j||key(R[j-1].b)<=key(x.b))}),t+m+' Werte '+JSON.stringify(R.slice(0,3)));
    const s=await p.evaluate(()=>{const e=document.querySelector('#db7');return{x:e.innerText,top:[...e.querySelectorAll('.dtop button')].map(b=>b.dataset.b).join(),an:[...e.querySelectorAll('[data-dp]')].filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.dataset.dp).join(),breit:document.documentElement.scrollWidth<=innerWidth+1&&[...e.querySelectorAll('button')].every(b=>b.scrollWidth<=b.clientWidth+1||b.className.includes('ybr'))}});
    ok(s.an===m&&s.breit&&s.top===R.slice(0,3).map(x=>x.b).join()&&!/undefined|NaN|\{\d\}|nach die/.test(s.x),t+m+' Anzeige '+JSON.stringify(s).slice(0,400));
    ok(s.x.includes(ziel.map(z=>M[z].n).join(', '))&&s.x.includes(String(Object.keys(M).length-ziel.length-E.length)+' '),t+m+' Ziel und Lücken');
    if(l!=='de')ok(!/Reisezeit|Verbindung|Stunde|Ziel|wählen|nächste|Bei gleich|Dienstag|Abfahrt/.test(s.x),t+m+' übersetzt '+s.x);
    if(OUT){await p.addStyleTag({content:'#top,#tabbar,#lnav{visibility:hidden!important}'});await p.locator('#db7').screenshot({path:`${OUT}/${k}-${m}-${l}-${w}.png`})}}
   await p.click('#db7 .dmore');ok(await p.$$eval('#dr7 .ybr.off',e=>e.length)===0,t+'alle zeigen');await p.click('#db7 .dlmb');
   if(OUT)await p.locator('#db7').screenshot({path:`${OUT}/${k}-zu-${l}-${w}.png`})}
  await p.click('#db7 .dlmb');await p.click('#db7 [data-dpf]');await p.waitForSelector('#kweg');ok(await p.evaluate(()=>location.hash==='#filter/weg'),l+' anderes Ziel');ok(!err.length,l+' '+err[0]);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
