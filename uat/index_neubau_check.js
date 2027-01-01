// Link zu Neubauprojekte.ch (Luca 1.1.2027): amtlicher Postort je Gemeinde, sonst der ganze Kanton; im Blatt «Inserate» und auf der Kaufseite, fünf Sprachen.
// Aufruf: PW=… CHROME=… URL=http://localhost:8773/ [OUT=/tmp/bilder] node uat/index_neubau_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8773/',OUT=process.env.OUT;
const fs=require('fs'),path=require('path'),J=f=>JSON.parse(fs.readFileSync(path.join(__dirname,'../data',f)));
const PZ=J('plz.json').r,ZH=Object.keys(J('demo.json').m),AG=Object.keys(J('demo_ag.json').m);
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const open=async(l,w,no)=>{const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));p.setDefaultTimeout(8000);
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await c.route('**/*',r=>r.request().url().startsWith(URL)&&!(no&&/plz\.json/.test(r.request().url()))?r.continue():r.abort());
  await p.goto(URL);await p.waitForSelector('#intro .kin');return p};
 {const p=await open('de',390),L=await p.evaluate(async ids=>{const vor=neubauLink('261',false);await plzLoad();return{vor,all:ids.map(i=>[i,postOrt(i),neubauLink(i,false),neubauLink(i,true)])}},[...ZH,...AG]);
  ok(L.vor.includes('states=Z%C3%BCrich')&&!L.vor.includes('cities='),'ohne Postorte der Kanton: '+L.vor);ok(L.all.length===356,'356 Gemeinden');
  for(const[i,o,k,m]of L.all){ok(PZ.some(r=>String(r[2])===i&&r[1]===o),i+' Postort gehört zur Gemeinde: '+o);
   ok(k==='https://www.neubauprojekte.ch/kaufen/?cities='+encodeURIComponent(o)+'&radius=5&offerType=sale&type=all'&&m==='https://www.neubauprojekte.ch/mieten/?cities='+encodeURIComponent(o)+'&radius=5&offerType=rent&type=all',i+' Adresse '+k)}
  const O=Object.fromEntries(L.all.map(x=>[x[0],x[1]]));for(const[i,o]of[['261','Zürich'],['131','Adliswil'],['192','Egg b. Zürich'],['2','Affoltern am Albis'],['4095','Brugg AG'],['4239','Sins'],['4038','Nussbaumen AG'],['4185','Bözen'],['4184','Mettau'],['4324','Bad Zurzach']])ok(O[i]===o,i+' '+O[i]+' statt '+o);
  await p.context().close()}
 for(const[l,w]of[['de',320],['en',390],['fr',320],['it',320],['es',360]])for(const rent of[false,true]){const t=l+' '+w+(rent?' Miete':' Kauf'),p=await open(l,w);
  await p.evaluate(r=>{S.q=Object.assign({},DEF,r?{path:'live',focus:'rent',rmax:2800}:{path:'live',focus:'afford',eq:400000,inc:250000});save();location.hash='gemeinde/131'},rent);
  await p.waitForSelector('.gbar [data-ins]');await p.click('.gbar [data-ins]');await p.waitForFunction(()=>/cities=Adliswil/.test((document.querySelector('.gps a:last-child')||{}).href||''));
  const A=await p.$$eval('.gps a',a=>a.map(x=>({h:x.href,w:x.scrollWidth-x.clientWidth,r:x.rel,t:x.target})));ok(A.length===4&&A[3].h.includes(rent?'/mieten/':'/kaufen/')&&A[3].r==='noopener'&&A[3].t==='_blank'&&A.every(x=>x.w<=1),t+' Blatt '+JSON.stringify(A[3]));
  await p.click('.lsheet .sinf summary');const s=await p.textContent('.lsheet .sinf');ok(/5 km/.test(s)&&(l==='de'||!/Umkreis/.test(s)),t+' Info übersetzt');
  if(OUT&&w<400)await p.screenshot({path:OUT+'/neubau_'+l+(rent?'_miete':'')+'.png'});
  if(!rent){await p.evaluate(()=>{location.hash='kaufen/3/131'});await p.waitForSelector('.ko2 a');await p.waitForFunction(()=>/cities=Adliswil/.test(document.querySelector('.ko2 a:last-child').href));
   const K=await p.$$eval('.ko2 a',a=>a.map(x=>[x.scrollWidth-x.clientWidth,x.getBoundingClientRect().height]));ok(K.length===4&&K.every(x=>x[0]<=1&&x[1]>=44),t+' Kaufseite '+JSON.stringify(K));ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),t+' kein Querscrollen');
   if(OUT){await p.$eval('.ko2',e=>e.scrollIntoView({block:'center'}));await p.screenshot({path:OUT+'/neubau_kauf_'+l+'.png'})}}
  ok(!p.errs.length,t+' Fehler '+p.errs);await p.context().close()}
 {const p=await open('de',390,true);/* Datei fehlt: kein Absturz, Link auf den Kanton */await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:400000,inc:250000});save();location.hash='gemeinde/131'});await p.waitForSelector('.gbar [data-ins]');await p.click('.gbar [data-ins]');await p.waitForTimeout(500);
  ok(/states=Z%C3%BCrich/.test(await p.$eval('.gps a:last-child',a=>a.href))&&!p.errs.length,'ohne plz.json '+p.errs);await p.context().close()}
 await b.close();console.log((n-f)+'/'+n+' ok');process.exit(f?1:0)})();
