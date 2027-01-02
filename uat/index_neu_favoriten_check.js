// «Neu seit …» bei den Favoriten (Luca 2.1.2027): Vergleich mit dem letzten Blick, nur im Browser; Marke an der Leiste, danach gesehen.
// Aufruf: URL=http://localhost:8765/ node uat/index_neu_favoriten_check.js   (optional PW=<playwright module>, CHROME=<chrome path>, SHOT=<Ordner>)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{}),N=await(await fetch(URL+'data/news.json')).json();
 const g=Object.keys(N.m).find(k=>k!=='69'&&N.m[k].items.some(i=>i.r!==0&&i.id)),it=N.m[g].items.find(i=>i.r!==0&&i.id);
 const open=async(l,w,saved,alt,o={})=>{const c=await b.newContext({viewport:{width:w,height:844},serviceWorkers:'block',deviceScaleFactor:process.env.SHOT?2:1});
  await c.addInitScript(([l,s,a])=>{localStorage.setItem('apurion.lang',l);if(!localStorage.getItem('apurion.saved')){localStorage.setItem('apurion.saved',JSON.stringify(s));if(a)localStorage.setItem('apurion.neu',typeof a==='string'?a:JSON.stringify(a))}},[l,saved,alt]);
  const p=await c.newPage();p.setDefaultTimeout(15000);p.err=[];p.req=[];p.on('pageerror',e=>p.err.push(e.message));p.on('request',r=>{if(r.method()!=='GET')p.req.push(r.url())});
  await p.route(u=>!u.href.startsWith(URL),r=>r.abort());if(o.ohne)await p.route(o.ohne,r=>r.abort());await p.goto(URL);await p.waitForSelector('.kin');await p.waitForFunction(()=>FN.base||!S.saved.length);return p};
 const marke=p=>p.locator('#tabbar [data-h=favoriten] b').innerText(),fav=async p=>{await p.evaluate(()=>{location.hash='favoriten'});await p.waitForSelector('#fneu',{state:'attached'});return p.evaluate(()=>({h:document.querySelector('#fneu').hidden,t:document.querySelector('#fneu').innerText.replace(/\u00a0/g,' '),w:document.documentElement.scrollWidth-innerWidth}))};
 /* Erster Besuch: nichts Neues, Stand wird still gemerkt */
 let p=await open('de',390,['69',g],null);ok(await marke(p)==='2','erster Besuch ohne Marke');ok((await fav(p)).h,'erster Besuch ohne Karte');
 const st=await p.evaluate(()=>JSON.parse(localStorage.getItem('apurion.neu')));ok(st['69'].e>0&&st['69'].x>0&&st[g].a.includes(it.id),'Stand gemerkt');
 /* neuer Favorit meldet sich nicht selbst, entfernter verschwindet */
 await p.evaluate(()=>toggleSave('230'));await p.waitForFunction(()=>JSON.parse(localStorage.getItem('apurion.neu'))['230']);ok(await marke(p)==='3','neuer Favorit still');
 await p.evaluate(()=>toggleSave('230'));await p.waitForFunction(()=>!JSON.parse(localStorage.getItem('apurion.neu'))['230']);await p.context().close();
 const vor=it.d.slice(0,8)+'01',alt={69:{...st['69'],e:Math.round(st['69'].e*.95),h:st['69'].h&&Math.round(st['69'].h*.95),x:st['69'].x+2,d:vor},[g]:{...st[g],e:st[g].e&&st[g].e*1.004,a:st[g].a.filter(x=>x!==it.id),d:vor}};
 /* Änderungen in allen Sprachen */
 for(const[l,w]of[['de',390],['fr',320],['it',320],['en',390],['es',320]]){p=await open(l,w,['69',g],alt);ok(await marke(p)!=='2',l+' Marke');const r=await fav(p);ok(!r.h&&r.w<=0&&!/undefined|NaN|null|\{\d\}/.test(r.t),l+r.w+r.t);
  ok(await p.locator('#fneu [data-fn=e]').count()===1,l+' nur der geänderte Preis, 0,4 % zählt nicht');ok(await p.locator('#fneu [data-fn=x]').count()===1,l+' Steuerfuss');ok(await p.locator('#fneu .ndb').count()===1,l+' ein neues Baugesuch');
  if(l==='de')ok(r.t.includes('Wallisellen: '+st['69'].x+' % statt '+(st['69'].x+2)+' %'),r.t);else ok(!/Neu seit|statt|Schätzung|Steuerfuss/.test(r.t),l+' deutsch '+r.t);
  ok(await marke(p)==='2',l+' nach dem Ansehen wieder die Anzahl');if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+'/neu-'+l+'.png'});
  await p.reload();await p.waitForFunction(()=>window.FN===undefined&&FN.base);ok(!(await fav(p)).h&&await marke(p)==='2',l+' Karte bleibt in dieser Sitzung');
  await p.evaluate(()=>sessionStorage.clear());await p.reload();await p.waitForFunction(()=>FN.base);ok((await fav(p)).h,l+' beim nächsten Besuch gesehen');ok(!p.err.length&&!p.req.length,l+' Fehler oder Versand '+p.err+p.req);await p.context().close()}
 /* Mieter: kein Kaufpreis. Beide Kantone. Kaputter Speicher. Baugesuche nicht ladbar: Stand bleibt */
 p=await open('de',390,['69','4021'],{...alt,4021:{d:vor,e:100000,h:null,r:null,x:1,a:null}});let r=await fav(p);ok(/Baden/.test(r.t)&&/Wallisellen/.test(r.t),'beide Kantone '+r.t);
 ok(await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'rent',type:'etw'});return fnAll(FN.base,FN.N).every(c=>!['e','h'].includes(c.k))}),'Mieter ohne Kaufpreis');ok(!p.err.length,'AG '+p.err);await p.context().close();
 for(const k of['kaputt{','[1]','{"69":{"d":"<b>","e":"x"}}','{"69":{"d":"2026-99-99"}}']){p=await open('de',390,['69'],k);ok((await fav(p)).h&&!p.err.length,'Speicher '+k+p.err);await p.context().close()}
 p=await open('de',390,['69',g],alt,{ohne:/data\/news\.json/});r=await fav(p);ok(!r.h&&await p.evaluate(([g,i])=>!JSON.parse(localStorage.getItem('apurion.neu'))[g].a.includes(i),[g,it.id]),'ohne Baugesuche');ok(!p.err.length,'ohne '+p.err);await p.context().close();
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
