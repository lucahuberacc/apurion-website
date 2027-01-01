// Menü, «Über apurion» und Ratgeber (Luca 01.01.2027): fünf Sprachen, 320/390/1280 px, kein Querscrollen, Tippziele ab 44 px, Zurück, direkte und falsche Adressen, alle Links https, keine fremden Texte.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_ratgeber_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const IDS=['mieten','kaution','umzug','neubau'],HOST=/^(www\.ch\.ch|www\.fedlex\.admin\.ch|www\.admin\.ch|www\.edoeb\.admin\.ch|www\.bwo\.admin\.ch|www\.gerichte-zh\.ch|www\.notariate-zh\.ch|www\.swissbanking\.ch)$/;
const RG={de:'Ratgeber',en:'Guides',fr:'Guides',it:'Guide',es:'Guías'};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const open=async(l,w,h='',o={})=>{const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block',colorScheme:o.dark?'dark':'light'}),p=await c.newPage();p.err=[];p.on('pageerror',e=>p.err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),l);await p.goto(URL+h);await p.waitForSelector('#mn');await p.waitForTimeout(150);return p};
 const hash=p=>p.evaluate(()=>location.hash),to=async(p,h,s)=>{await p.evaluate(h=>{location.hash=h},h);await p.waitForSelector(s);await p.waitForTimeout(60)};
 // Breite, Kopfzeile, Tippziele, Links und offene Platzhalter
 const look=async(p,t,box)=>{const r=await p.evaluate(box=>{const vis=e=>e.getClientRects().length,R=e=>e.getBoundingClientRect(),h=[...document.querySelectorAll('#top .trow0>*')].filter(e=>e.offsetWidth&&!e.classList.contains('sp'));
   return{wide:document.documentElement.scrollWidth-innerWidth,over:h.some((e,i)=>i&&R(e).left<R(h[i-1]).right-1)||h.some(e=>R(e).right>innerWidth),cut:[...document.querySelectorAll('#top .back,'+box+' a,'+box+' h2,'+box+' h3,'+box+' b')].filter(e=>vis(e)&&getComputedStyle(e).display!=='inline'&&e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),
    tap:[...document.querySelectorAll('#mn,'+box+' a,'+box+' button')].filter(e=>vis(e)&&(R(e).height<43.5||R(e).width<43.5)).map(e=>e.textContent.slice(0,30)+R(e).height),
    bad:[...document.querySelectorAll(box+' a')].map(a=>a.getAttribute('href')).filter(h=>!/^(https:\/\/|#|mailto:info@apurion\.com$)/.test(h)),ext:[...document.querySelectorAll(box+' a[target]')].map(a=>[a.hostname,a.rel]),txt:document.querySelector(box).innerText}},box);
  ok(r.wide<=0,t+' Querscrollen '+r.wide);ok(!r.over,t+' Kopfzeile überlappt');ok(!r.cut.length,t+' abgeschnitten '+r.cut);ok(!r.tap.length,t+' Tippziele '+r.tap);ok(!r.bad.length,t+' Links '+r.bad);ok(r.ext.every(([h,x])=>HOST.test(h)&&/noopener/.test(x)),t+' nur amtliche Quellen '+r.ext);ok(!/undefined|NaN|\{\w\}|\|/.test(r.txt),t+' Platzhalter');return r.txt};
 const DEU={};
 for(const l of ['de','en','fr','it','es'])for(const w of [320,390,1280]){const p=await open(l,w),t=`${l} ${w} `,shot=async x=>{if(OUT)await p.screenshot({path:`${OUT}/${x}-${l}-${w}.png`,fullPage:x!=='menu'})};
  // Menü: vier Einträge, Escape und ✕ schliessen, Fokus kehrt zurück
  await p.click('#mn');await p.waitForTimeout(80);ok((await p.$$eval('#lsheet nav a',a=>a.map(x=>x.getAttribute('href')).join()))==='#ratgeber,#ueber,#daten,mailto:info@apurion.com',t+'Menü');await look(p,t+'Menü','#lsheet');await shot('menu');
  await p.keyboard.press('Escape');ok(!(await p.$('#lsheet'))&&await p.evaluate(()=>document.activeElement.id)==='mn',t+'Escape');await p.click('#mn');await p.click('#lx2');ok(!(await p.$('#lsheet')),t+'schliessen');
  await p.click('#mn');await p.click('#lsheet a[href="#ratgeber"]');await p.waitForSelector('.rga');ok(!(await p.$('#lsheet,#lback'))&&(await p.title()).startsWith(RG[l]+' '),t+'Ratgeber offen '+await p.title());ok((await p.$$('.rgl a')).length===IDS.length,t+'vier Artikel');await look(p,t+'Übersicht','#view');await shot('ratgeber');
  for(const id of IDS){await p.click(`.rgl a[href="#ratgeber/${id}"]`);await p.waitForSelector(`#rga[data-a=${id}]`);const x=await look(p,t+id,'#view');await shot(id);
   if(l==='de')DEU[id]=new Set(x.split('\n').filter(s=>s.length>25));else{const same=x.split('\n').filter(s=>DEU[id].has(s));ok(!same.length,t+id+' nicht übersetzt '+same)}
   ok(/2027/.test(x)&&(await p.$$('.rgq a')).length>=4,t+id+' Quellen und Stand');ok((await p.title()).endsWith(' – apurion')&&!(await p.title()).startsWith(RG[l]+' –'),t+id+' Titel');
   await p.click('#bk');await p.waitForSelector('.rga:not(#rga)');ok(await hash(p)==='#ratgeber',t+id+' zurück zur Übersicht')}
  await p.click('#mn');await p.click('#lsheet a[href="#ueber"]');await p.waitForSelector('.abt');const u=await look(p,t+'Über','#view');await shot('ueber');if(l==='de')DEU.ueber=new Set(u.split('\n').filter(s=>s.length>25));else{const same=u.split('\n').filter(s=>DEU.ueber.has(s)&&!/Assessing/.test(s));ok(!same.length,t+'Über nicht übersetzt '+same)}
  await p.click('#mn');await p.click('#lsheet a[href="#daten"]');await p.waitForSelector('#daten[open]');ok(!(await p.$('#lsheet')),t+'Daten offen');
  // gleicher Eintrag nochmals: Blatt schliesst, Seite bleibt
  await p.click('#mn');await p.click('#lsheet a[href="#daten"]');await p.waitForSelector('#daten[open]');ok(!(await p.$('#lsheet')),t+'gleiche Adresse');
  // Mietansicht und Kauf führen zum passenden Artikel und wieder zurück
  for(const [q,g,soll] of [[{path:'live',focus:'rent'},'230','mieten,kaution,umzug'],[{path:'live',focus:'afford'},'230','neubau'],[{path:'live',focus:'rent'},'4001','mieten,kaution,umzug'],[{path:'inv',focus:'ret'},'230','']]){
   await p.evaluate(q=>{S.q=Object.assign({},DEF,q);save();location.hash='x'},q);await to(p,'gemeinde/'+g,'.gd');const L=await p.$$eval('#rgc a',a=>a.map(x=>x.getAttribute('href').split('/')[1]).join());ok(L===soll,t+`Gemeinde ${g} ${q.focus}: ${L}`);
   if(soll){await look(p,t+'Gemeinde '+g,'#rgc');const z=soll.split(',')[0];await p.click(`#rgc a[href="#ratgeber/${z}"]`);await p.waitForSelector('#rga');await look(p,t+'von Gemeinde','#rga');await p.click('#bk');await p.waitForSelector('.gd');ok(await hash(p)==='#gemeinde/'+g,t+'zurück zur Gemeinde')}}
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford'});save()});await to(p,'kaufen/3/230','.khe');await p.click('[data-to="ratgeber/neubau"]');await p.waitForSelector('#rga');await p.click('#rga a[href="#leisten"]');await p.waitForSelector('#lsf');await p.goBack();await p.waitForSelector('#rga');await p.click('#bk');await p.waitForSelector('.khe');ok(await hash(p)==='#kaufen/3/230',t+'zurück zum Kauf');
  ok(!p.err.length,t+p.err);await p.context().close()}
 // direkter Aufruf, auch mit Schrägstrich; falsche Adressen landen harmlos auf der Übersicht
 for(const id of IDS)for(const s of ['#','#/']){const p=await open('de',390,s+'ratgeber/'+id);ok(!!(await p.$(`#rga[data-a=${id}]`)),s+id+' direkt');await p.click('#bk');await p.waitForSelector('.rga:not(#rga)');ok(!p.err.length,id+p.err);await p.context().close()}
 for(const x of ['gibtsnicht','constructor','__proto__','<img src=x onerror=window.X=1>','%E0%A4%A']){const p=await open('de',390,'#ratgeber/'+x);await p.waitForSelector('.rga:not(#rga)');ok(await hash(p)==='#ratgeber'&&!(await p.evaluate(()=>window.X))&&!(await p.$('#view img'))&&!p.err.length,'falsche Adresse '+x+' '+p.err);await p.context().close()}
 // nichts versprochen, was es nicht gibt; Sprachwechsel bleibt beim Artikel
 {const p=await open('de',390,'#ratgeber/kaution');ok(!/registrier|abonnier|testimonial|wir empfehlen/i.test(await p.textContent('#view')),'beschreibend');await p.click('#lb');await p.click('.lopt[data-l=fr]');await p.waitForFunction(()=>/Garantie de loyer/.test(document.querySelector('#rga').textContent));ok(await hash(p)==='#ratgeber/kaution','Sprachwechsel');ok(!p.err.length,'Sprache '+p.err);await p.context().close()}
 if(OUT){const p=await open('de',390,'#ratgeber/neubau',{dark:1});await p.screenshot({path:OUT+'/neubau-dunkel.png',fullPage:true});await p.context().close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})().catch(e=>{console.log('FAIL '+e.stack);process.exit(1)});
