// Link zum Wikipedia-Artikel auf der Gemeindeseite (Luca 01.01.2027): richtige Gemeinde, Sprache der Seite, sonst Deutsch; ohne Datei kein Link.
// URL=http://localhost:8765/ node uat/index_wiki_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),W=(await (await fetch(URL+'data/wiki.json')).json()).byBfs;
const open=async(l,w,body)=>{const c=await b.newContext({viewport:{width:w,height:844},serviceWorkers:'block'}),p=await c.newPage();p.setDefaultTimeout(8000);p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);
  await c.route('**/*',r=>{const u=r.request().url();if(!u.startsWith(URL))return r.abort();if(body!==undefined&&u.includes('data/wiki.json'))return body===null?r.abort():r.fulfill({contentType:'application/json',body:JSON.stringify(body)});return r.continue()});await p.goto(URL);await p.waitForSelector('.kin');return p};
const geh=async(p,g)=>{await p.evaluate(g=>{location.hash='gemeinde/'+g},g);await p.waitForFunction(g=>{const e=document.querySelector('.gnm h2');return e&&location.hash.endsWith('/'+g)&&document.querySelector('#lpos')},g);await p.waitForTimeout(250)};
const soll=(g,l)=>{const t=W[g],s=t[l]?l:'de';return`https://${s}.wikipedia.org/wiki/${encodeURIComponent(t[s].replace(/ /g,'_'))}`};
try{const ohneEs=Object.keys(W).find(g=>!W[g].es);
 for(const [l,w] of [['de',390],['en',320],['fr',320],['it',390],['es',1280]]){const p=await open(l,w);for(const g of ['14','261','4003',ohneEs]){await geh(p,g);const a=await p.$$eval('#wiki a',e=>e.map(x=>({h:x.getAttribute('href'),t:x.target,r:x.rel,x:x.innerText.trim(),o:x.offsetHeight})));
   ok(a.length===1&&a[0].h===soll(g,l),`${l} ${g} Link `+JSON.stringify(a));ok(a[0]&&a[0].t==='_blank'&&/noopener/.test(a[0].r)&&a[0].o>=44&&/Wikip[eé]dia/.test(a[0].x)&&(l==='de')===/^Mehr über/.test(a[0].x),`${l} ${g} Taste und Sprache`);ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${l} ${g} passt in die Breite`)}
  ok(!p.errs.length,l+' Fehler '+p.errs);await p.context().close()}
 /* keine Datei, kein Eintrag oder fremder Inhalt: kein kaputter Link */
 for(const [k,v] of [['Ausfall',null],['leer',{}],['ohne Gemeinde',{byBfs:{}}],['falscher Typ',{byBfs:{14:{de:7}}}],['Zeichen',{byBfs:{14:{de:'"><img src=x onerror="window.X=1">'}}}]]){const p=await open('de',390,v);await geh(p,'14');const a=await p.$('#wiki a');
   ok(k==='Zeichen'?!(await p.evaluate(()=>window.X))&&!(await p.$('#wiki img')):!a,k);ok(!p.errs.length,k+' Fehler '+p.errs);await p.context().close()}
}catch(e){ok(false,'Abbruch '+e.stack.slice(0,400))}
console.log(n-bad+'/'+n);await b.close();process.exit(bad?1:0)})();
