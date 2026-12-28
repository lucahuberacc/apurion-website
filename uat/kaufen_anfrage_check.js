// Anfragen (Makler, Objekt, Bank, Notariat): drei Schritte, Rückweg und nächste Stelle sichtbar, gewählte Gemeinde im Text (Luca 28.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/kaufen_anfrage_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:'Übersicht',en:'Overview',fr:'Aperçu',it:'Panoramica',es:'Resumen'},K=['makler','unter','bank','notar'];
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const w of [320,390]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');
  const H=()=>p.evaluate(()=>location.hash);
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:300000,inc:200000});save();location.hash='kaufen/3/96'});await p.waitForSelector('.kwe');await p.click("[data-to='kaufen/brief/makler']");
  for(const [i,k] of K.entries()){await p.waitForSelector(`#kta[data-k='${k}']`);const a=t+k+' ';ok(await H()==='#kaufen/brief/'+k&&await p.evaluate(()=>scrollY)===0,a+'Seite beginnt oben '+await H());
   const r=await p.evaluate(()=>{const y=q=>document.querySelector(q).getBoundingClientRect().top;return{s:[...document.querySelectorAll('.kbs i')].map(x=>x.textContent).join(''),o:y("a.kb[target='_blank']")<y('#kta')&&y('#kta')<y("[data-do='mail']")&&y("[data-do='mail']")<y('.kbn'),bk:document.getElementById('bk').textContent,x:document.documentElement.scrollWidth<=innerWidth+1,cut:[...document.querySelectorAll('.kbn button,.kbs,.kb')].some(e=>e.scrollWidth>e.clientWidth+1),n:[...document.querySelectorAll('.kbn button')].map(e=>e.textContent),v:document.getElementById('kta').value}});
   ok(r.s==='123'&&r.o,a+'Reihenfolge '+r.s);ok(r.bk==='‹ '+W[l]&&r.n[0]==='‹ '+W[l],a+'Rückweg '+r.bk+' '+r.n);ok(r.x&&!r.cut,a+'abgeschnitten');ok(r.n.length===(i<3?2:1),a+'nächste Stelle '+r.n);
   if(k==='notar')ok(/Objekt: \[Adresse\], Regensdorf/.test(r.v),a+'Gemeinde im Text');if(OUT)await p.screenshot({path:`${OUT}/anfrage-${k}-${l}-${w}.png`,fullPage:true});
   if(i<3)await p.click('.kbn button:last-child')}
  await p.click('.kbn button');await p.waitForSelector('.kwe');ok(await H()==='#kaufen/3/96',t+'Übersicht mit gleicher Gemeinde '+await H());
  await p.click("[data-to='kaufen/brief/bank']");await p.waitForSelector('#kta');await p.click('#bk');await p.waitForSelector('.kwe');ok(await H()==='#kaufen/3/96',t+'oben zurück '+await H());
  await p.goBack();await p.waitForSelector('#kta');ok(await H()==='#kaufen/brief/bank',t+'Zurück im Browser');
  await p.reload();await p.waitForSelector('#kta');await p.click('#bk');await p.waitForSelector('.kwe');ok(/^#kaufen\/3/.test(await H()),t+'nach Neuladen zurück');
  // Startseite: zwei gleiche Tasten, keine vorgewählt, auch nicht mit gespeicherter Suche (Luca 28.12.2026); jede führt zum passenden Filter
  for(const q of ['afford','rent',null]){await p.evaluate(q=>{S.q=q?Object.assign({},DEF,{path:'live',focus:q}):null;save();location.hash='';route()},q);await p.waitForSelector('.kgl .kin');await p.mouse.move(0,0);ok(await p.$$eval('.kgl .kin',x=>{const s=x.map(y=>{const c=getComputedStyle(y);return[c.backgroundColor,c.color,c.boxShadow,c.borderColor,y.hasAttribute('aria-pressed')].join()});return s.length===2&&s[0]===s[1]&&s[0].endsWith('false')&&x.every(y=>y.innerText.includes('›'))}),t+'keine Vorwahl '+q);
   for(const g of ['buy','rent']){await p.click(`[data-do="tile:${g}"]`);await p.waitForSelector('.kgs');ok(await H()==='#filter'&&await p.getAttribute('.kgs','data-do')==='goal:'+(g==='buy'?'rent':'buy'),t+q+' Taste '+g);await p.evaluate(()=>{location.hash=''});await p.waitForSelector('.kgl .kin')}}
  await p.evaluate(()=>{location.hash='kaufen/brief/bau'});await p.waitForSelector("#kta[data-k='bau']");ok((await p.$$('.kbn button')).length===1,t+'Offerten: nur Übersicht');ok(!err.length,t+err[0]);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
