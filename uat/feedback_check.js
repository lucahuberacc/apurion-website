// Feedback-Modus (feedback.js): nur nach ?feedback=1, Stelle antippen, Notiz, kopieren, ausschalten; die Seite reagiert dabei nicht.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/feedback_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const c=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,locale:'de-CH',serviceWorkers:'block',hasTouch:true}),p=await c.newPage(),err=[],geladen=[];
 p.setDefaultTimeout(6000);await c.grantPermissions(['clipboard-read','clipboard-write']).catch(()=>{});p.on('pageerror',e=>err.push(e.message));p.on('request',r=>{if(r.url().includes('feedback.js'))geladen.push(1)});
 await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(()=>{if(!localStorage.getItem('apurion.lang'))localStorage.setItem('apurion.lang','en')});
 const H='#apurion-feedback',btn=t=>p.locator(H+' button',{hasText:t}).first(),da=()=>p.locator(H).count();
 await p.goto(URL);await p.waitForSelector('#intro .kin');ok(!await da()&&!geladen.length,'Besucher: nichts sichtbar, Datei nicht geladen');
 await p.goto(URL+'?feedback=1#gemeinde/261');await p.waitForSelector('#view h1,#view h2');await p.waitForSelector(H,{state:'attached'});ok(!p.url().includes('feedback=')&&p.url().endsWith('#gemeinde/261'),'Adresse sauber '+p.url());
 await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',dn:'Geheimweg 1',da:'Geheimweg 1'});window.__k=0;document.addEventListener('click',()=>window.__k++)});
 const ziel=p.locator('#view h1,#view h2').first();await ziel.scrollIntoViewIfNeeded();await btn('Feedback').click();
 const bx=await ziel.boundingBox(),pan=await p.locator(H+' .pan').boundingBox();if(bx.y<pan.y+pan.height)await p.evaluate(()=>scrollTo(0,0));
 const tief=await p.evaluate(()=>{for(let y=200;y<700;y+=20){const e=document.elementsFromPoint(150,y).find(x=>x.id!=='apurion-feedback');if(e&&e.closest('#view')&&e.innerText&&e.innerText.trim().length>2&&e.innerText.length<80)return{y,t:e.innerText.replace(/\s+/g,' ').trim()}}});
 const h0=p.url();await p.mouse.click(150,tief.y);ok(p.url()===h0&&await p.evaluate(()=>window.__k)===0,'Seite reagiert nicht auf das Antippen');
 if(process.env.OUT)await p.screenshot({path:process.env.OUT+'/notiz.png'});
 await p.locator(H+' textarea').fill('<b>Bigger</b> please');await btn('larger area').click().catch(()=>{});await btn('Save').click().catch(()=>{});
 ok(await p.locator(H+' li').count()===1&&!await p.locator(H+' li b').count(),'Notiz in der Liste, kein HTML daraus');
 await btn('Copy all').click();await p.waitForFunction(()=>/Copied/.test(document.querySelector('#apurion-feedback').shadowRoot.textContent));const x=await p.evaluate(()=>navigator.clipboard.readText());
 ok(x.includes('#gemeinde/261')&&x.includes('<b>Bigger</b> please')&&x.includes('Element: ')&&x.includes('"path":"live"')&&/View: en, (light|dark), 390×844/.test(x),'Text vollständig: '+x);ok(!x.includes('Geheimweg'),'Adresse fehlt im Text');
 if(process.env.OUT){console.log(x);await p.screenshot({path:process.env.OUT+'/liste.png'})}
 await p.reload();await p.waitForSelector(H,{state:'attached'});ok(/\(1\)/.test(await btn('Feedback').innerText()),'Notiz bleibt nach dem Neuladen');
 await btn('Feedback').click();await btn('Delete all').click();await btn('Add a spot').click();await p.mouse.click(150,tief.y);await btn('Save').click();await btn('Delete').click();await btn('Close').click();
 await btn('Feedback').click();await btn('Cancel').click();ok(await p.evaluate(()=>{const e=document.elementFromPoint(150,300);return e.id!=='apurion-feedback'}),'nach Abbrechen ist die Seite frei');
 await p.setViewportSize({width:320,height:568});await btn('Feedback').click();await p.mouse.click(150,400);ok(await p.evaluate(()=>{const r=document.querySelector('#apurion-feedback').shadowRoot.querySelector('.pan');return r.scrollWidth<=r.clientWidth&&r.getBoundingClientRect().right<=320}),'passt auf 320 px');await btn('Cancel').click();
 await p.goto(URL+'?feedback=0');await p.waitForSelector('#intro .kin');ok(!await da(),'mit ?feedback=0 aus');
 const fuss=await p.evaluate(()=>{const d=document.createElement('span');d.textContent='x';document.querySelector('#foot').append(d);let t=0;return new Promise(r=>{const i=setInterval(()=>{d.click();if(++t===7){clearInterval(i);setTimeout(()=>r(1),400)}},50)})});ok(fuss&&await da()===1,'sieben Mal auf den Fuss schaltet ein');
 ok(!err.length,String(err[0]));await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.message);process.exit(1)});
