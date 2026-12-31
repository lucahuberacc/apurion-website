// Vom Baugesuch zur Wohnung (Wunsch Luca 31.12.2026): geprüfter Projektlink, sonst Neubauten der Gemeinde; abgelaufene, unsichere und fremde Werte erscheinen nicht.
// URL=http://localhost:8765/ node uat/index_neubau_link_check.js   (optional PW=<playwright module>, CHROME=<chrome path>, OUT=<Ordner für Bilder>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[],ok=(c,m)=>res.push((c?'OK   ':'FAIL ')+m),errs=[],URL_=process.env.URL||'http://localhost:8765/';
const id=n=>'0000000'+n+'-0000-4000-8000-000000000000',day=n=>new Date(Date.now()-n*864e5).toISOString().slice(0,10);
const it=(n,k,h)=>({id:id(n),r:1,h,d:day(n+20),k,t:'Neubau MFH '+n,s:'Seestrasse',z:'W3',f:'2026-01-24'}),mfh={a:'new',b:[[1,'mfh']]};
const N={updated:day(0),src:'Test',srcUrl:'https://opendata.swiss/',mapUrl:'https://daten.statistik.zh.ch/',names:{14:'Wettswil',115:'Bertschikon (Gossau ZH)'},canton:[14,115,14,115,14].map((b,i)=>Object.assign(it(i+1,'wohnbau',mfh),{b:String(b),d:day(i+1),id:'0000009'+i+'-0000-4000-8000-000000000000'})),total30:0,m:{
 14:{n90:5,n365:5,w90:5,w365:5,r365:5,items:[it(1,'wohnbau',mfh),it(2,'wohnbau',mfh),it(3,'wohnbau',mfh),it(4,'wohnbau',mfh),it(5,'umbau',{a:'renovate'})]},115:{n90:1,n365:1,w90:1,w365:1,r365:1,items:[it(6,'wohnbau',mfh)]}}};
const L={p:{[id(1)]:{u:"https://example.org/x' onmouseover='window.__x=1",d:day(1)},[id(2)]:{u:'https://example.org/alt',d:day(100)},[id(3)]:{u:'javascript:alert(1)',d:day(1)}}};
const G='https://www.neubauprojekte.ch/kaufen?cities=Wettswil&type=all&radius=0';
for(const [w,links,lang] of [[390,true,'de'],[320,false,'fr']]){const c=await b.newContext({viewport:{width:w,height:844}});await c.addInitScript(l=>localStorage.setItem('apurion.lang',l),lang);const p=await c.newPage();p.on('pageerror',e=>errs.push(e.message));
 await p.route(u=>!/localhost/.test(u.href),r=>r.abort());await p.route(/data\/news\.json/,r=>r.fulfill({contentType:'application/json',body:JSON.stringify(N)}));
 await p.route(/data\/project_links\.json/,r=>links?r.fulfill({contentType:'application/json',body:JSON.stringify(L)}):r.fulfill({status:404,body:''}));
 const get=async m=>{await p.goto(URL_+'index.html#gemeinde/'+m);await p.waitForSelector('#mnews #nlist',{state:'attached',timeout:30000});return p.evaluate(()=>{const e=document.getElementById('nmm');if(e)e.click();document.querySelectorAll('#nlist .ndb').forEach(x=>x.click());
  return{l:[...document.querySelectorAll('#nlist li')].map(li=>{const a=li.querySelector('.nproj');return a?[a.getAttribute('href'),a.textContent]:null}),on:document.querySelectorAll('#mnews [onmouseover]').length,wide:document.documentElement.scrollWidth-innerWidth}})};
 let r=await get(14);ok(r.wide<=0&&r.on===0,w+': keine Überbreite, kein fremdes Attribut');ok(r.l.length===5&&r.l[4]===null,w+': kein Link bei Umbau');
 if(links){ok(r.l[0][0]===L.p[id(1)].u&&r.l[0][1]==='Wohnungen in diesem Projekt ↗','geprüfter Projektlink');ok(r.l[1][0]===G,'nach 90 Tagen Link zur Gemeinde');ok(r.l[2][0]===G,'javascript: verworfen');ok(r.l[3][0]===G&&r.l[3][1]==='Neubauten in Wettswil zum Kauf ↗','ohne Projektlink: Gemeinde')}
 else ok(r.l.slice(0,4).every(x=>x[0]===G)&&/^Constructions neuves/.test(r.l[0][1]),'ohne Linkdatei: Gemeinde, übersetzt');
 r=await get(115);ok(r.l[0][0].includes('cities=Gossau%20ZH&'),w+': Gemeinde statt Ortsteil'); /* Seite Markt: Gemeinde und Link derselben Meldung gehören zusammen, auch nach «Weitere anzeigen» (Befund 31.12.2026: map-Index als Gemeinde) */
 await p.goto(URL_+'index.html#markt');await p.waitForSelector('#nlc li',{state:'attached',timeout:30000});
 const mk=()=>p.evaluate(()=>[...document.querySelectorAll('#nlc li')].map(li=>[(li.querySelector('.nm').getAttribute('href').match(/\d+$/)||[])[0],new URL(li.querySelector('.nproj').href).searchParams.get('cities')]));
 const want={14:'Wettswil',115:'Gossau ZH'},m1=await mk();await p.evaluate(()=>document.getElementById('nmore').click());const m2=await mk();
 ok(m1.length===3&&m2.length===5&&[...m1,...m2].every(([g,o])=>want[g]===o),w+': Markt: Link passt zur Gemeinde '+JSON.stringify(m2));await c.close()}
ok(!errs.length,'keine Seitenfehler '+errs.slice(0,2).join(' | '));
console.log(res.join('\n'));console.log(res.filter(x=>x.startsWith('OK')).length+'/'+res.length);await b.close();process.exit(res.some(x=>x.startsWith('FAIL'))?1:0)})();
