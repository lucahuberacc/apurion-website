// Baugesuche: nur Relevantes, höchstens drei, kurze Titel; ohne Neues (auch kein neuer Steuerfuss oder Preis) keine Karte (Entscheid Luca 27.12.2026).
// URL=http://localhost:8765/ node uat/index_news_relevance_check.js   (optional PW=<playwright module>, CHROME=<chrome path>, OUT=<Ordner für Bilder>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[],ok=(c,m)=>res.push((c?'OK   ':'FAIL ')+m),errs=[],URL_=process.env.URL||'http://localhost:8765/';
const it=(n,t,h)=>({id:'0000000'+n+'-0000-4000-8000-000000000000',r:1,h,d:'2026-12-0'+n,k:'wohnbau',t,s:'Seestrasse',z:'W3',f:'2026-12-24',p:[47.26,8.6]});
const N={updated:'2026-12-27',src:'Test',srcUrl:'https://opendata.swiss/',mapUrl:'https://daten.statistik.zh.ch/',names:{},canton:[],total30:0,m:{
 295:{n90:4,n365:9,w90:4,w365:4,r365:4,items:[it(1,'BG Nr. 1: Neubau Mehrfamilienhaus mit 6 Wohnungen und 2 Studios',{a:'new',b:[[1,'mfh']],w:6}),it(2,'Neubau MFH',{a:'new',b:[[1,'mfh']]}),it(3,'Neubau MFH 3',{a:'new',b:[[1,'mfh']]}),it(4,'Neubau MFH 4',{a:'new',b:[[1,'mfh']]})]},
 102:{n90:3,n365:3,w90:0,w365:0,r365:0,items:[]}}};
for(const w of [320,390]){const p=await (await b.newContext({viewport:{width:w,height:844},locale:'de-CH'})).newPage();p.on('pageerror',e=>errs.push(e.message));
 await p.route(u=>!/localhost/.test(u.href),r=>r.abort());await p.route(/data\/news\.json/,r=>r.fulfill({contentType:'application/json',body:JSON.stringify(N)}));
 await p.goto(URL_+'index.html#gemeinde/295');await p.waitForSelector('#nlist',{state:'attached',timeout:30000});
 let r=await p.evaluate(()=>({n:document.querySelectorAll('#nlist li').length,t:document.querySelector('#nlist .nhl').textContent,det:document.querySelector('#nlist .ndt').hidden,more:!!document.getElementById('nmm'),wide:document.documentElement.scrollWidth-innerWidth}));
 ok(r.n===3&&r.more,w+': drei Vorhaben, Rest auf Wunsch');ok(r.t==='Neubau: Mehrfamilienhaus, 6 Wohnungen',w+': kurzer Titel ('+r.t+')');ok(r.wide<=0,w+': keine Überbreite');
 r=await p.evaluate(()=>{document.querySelector('#nlist .ndb').click();const a=document.querySelector('#nlist .ndt').hidden;document.getElementById('nmm').click();return{a,n:document.querySelectorAll('#nlist li').length}});ok(r.a===false&&r.n===4,w+': Details und Weitere anzeigen');
 await p.goto(URL_+'index.html#gemeinde/102');await p.waitForFunction(()=>{const e=document.getElementById('mnews');return e&&e.hidden},{timeout:15000}).then(()=>ok(true,w+': ohne relevante Vorhaben keine Karte')).catch(()=>ok(false,w+': Karte müsste fehlen'));
 ok(await p.evaluate(()=>{const e=document.getElementById('mnews');return !e.offsetHeight}),w+': Karte wirklich unsichtbar')}
ok(!errs.length,'keine Seitenfehler '+errs.slice(0,2).join(' | '));
console.log(res.join('\n'));console.log(res.filter(x=>x.startsWith('OK')).length+'/'+res.length);await b.close();process.exit(res.some(x=>x.startsWith('FAIL'))?1:0)})();
