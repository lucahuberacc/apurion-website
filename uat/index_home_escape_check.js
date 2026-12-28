// Checks register values and stored home data in index.html ("Meine Wohnung") and photo URLs (ChatGPT 18.12.2026 08:02):
// 1) a stored home with unexpected values (quotes, tags) shows no injected HTML in the form and the report; unknown values become "–"
// 2) register attributes from the building lookup (simulated) are type-checked before they reach the flat list and the storage
// 3) photo URLs: only https:// or img/..., quotes and brackets percent-encoded; credit link only for https://
// Other hosts are blocked; nothing is sent anywhere.
// URL=http://localhost:8765/ node uat/index_home_escape_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const ctx=await b.newContext({viewport:{width:390,height:844}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(u=>!/localhost/.test(u.href),r=>r.abort());
const BAD={v:1,fid:'f',b:'261',adr:'Teststr. 1',plz:'8000',ort:'Zürich',by:'1990<img src=x id=p1>',gf:"3' autofocus onfocus='window.__x=1",heat:'7520"><img id=p6>',pos:null,house:false,
  w:{a:100,r:"4' autofocus onfocus='window.__x=1",f:3102,manual:false},x:{typ:'<img id=p7>',bad:'<img id=p2>',balk:"1' onfocus='window.__x=1",ori:['N','<img id=p8>']},buy:{p:'9e5<img id=p9>',y:2015},src:'2026'};
await p.addInitScript(h=>{if(!sessionStorage.getItem('seeded')){localStorage.setItem('apurion.home',JSON.stringify(h));sessionStorage.setItem('seeded','1')}},BAD);
await p.goto((process.env.URL||'http://localhost:8765/')+'index.html#wohnung/angaben');await p.waitForFunction(()=>typeof DATA!=='undefined'&&DATA&&DATA.m,{timeout:30000});await p.waitForTimeout(600);
const inj=()=>p.evaluate(()=>({img:document.querySelectorAll('img[id^=p]').length,x:window.__x||0,af:document.querySelectorAll('[autofocus],[onfocus]').length}));
// 1a) form
let r=await p.evaluate(()=>({er:document.getElementById('er')&&document.getElementById('er').value,eb:document.getElementById('eb')&&document.getElementById('eb').value,
  ebal:document.getElementById('ebal')&&document.getElementById('ebal').value,txt:document.getElementById('view').textContent}));
let j=await inj();
ok(j.img===0&&j.x===0&&j.af===0,'form: no injected element or attribute '+JSON.stringify(j));
ok(r.er===''&&r.eb===''&&r.ebal==='','form: invalid stored numbers are left empty '+JSON.stringify([r.er,r.eb,r.ebal]));
ok(r.txt.length>50&&!/Baujahr\s*\S*(img|<|\d)/.test(r.txt)&&!/p3>|<img/.test(r.txt),'form: invalid construction year is not shown (no data, no line) '+(r.txt.match(/Baujahr.{0,20}/)||[''])[0]);
// 1b) report
await p.evaluate(()=>go('wohnung'));await p.waitForTimeout(600);
j=await inj();r=await p.evaluate(()=>document.getElementById('view').textContent);
ok(j.img===0&&j.x===0&&j.af===0,'report: no injected element or attribute '+JSON.stringify(j));
ok(r.includes('Teststr. 1')&&!r.includes('<img'),'report renders, no raw tag text');
const st=await p.evaluate(()=>JSON.parse(localStorage.getItem('apurion.home')));
// 1c) a valid stored home keeps its values
await p.evaluate(()=>{localStorage.setItem('apurion.home',JSON.stringify({v:1,fid:'f',b:'261',adr:'Teststr. 2',plz:'8000',ort:'Zürich',by:1990,gf:4,heat:7520,pos:null,house:false,
  w:{a:95,r:3.5,f:3102,manual:false},x:{typ:'attika',bad:2,balk:12,gart:null,ren:2015,pin:1,pout:null,ori:['S','W']},buy:{p:900000,y:2015},src:'2026'}));go('wohnung/angaben')});await p.waitForTimeout(500);
r=await p.evaluate(()=>({er:document.getElementById('er').value,eb:document.getElementById('eb').value,ebal:document.getElementById('ebal').value,eren:document.getElementById('eren').value,txt:document.getElementById('view').textContent,h:homeGet()}));
ok(r.er==='3.5'&&r.eb==='2'&&r.ebal==='12'&&r.eren==='2015'&&/Baujahr\s*1990/.test(r.txt)&&/Geschosse im Gebäude\s*4/.test(r.txt),'valid stored home: values unchanged '+JSON.stringify([r.er,r.eb,r.ebal,r.eren]));
ok(r.h&&r.h.x.typ==='attika'&&r.h.x.ori.join()==='S,W'&&r.h.buy&&r.h.buy.p===900000&&r.h.heat==='7520','valid stored home: type, orientation, purchase, heating kept');
// 2) register attributes (simulated building lookup)
await p.evaluate(()=>{localStorage.removeItem('apurion.home');go('wohnung/neu')});await p.waitForTimeout(500);
r=await p.evaluate(()=>{homeFlats({gdekt:'ZH',ggdenr:261,gbauj:'1990"><img src=x id=p3>',gastw:"x' onfocus='window.__x=1",ganzwhg:'2<img src=x id=p4>',
    warea:[80,'90"><img src=x id=p5>'],wazim:["3.5' autofocus onfocus='window.__x=1",4],wstwk:[3101,3102],wstat:[3004,3004],ewid:[1,2],
    strname_deinr:'Teststr. 3',dplz4:8000,dplzname:'Zürich',gexpdat:'2026'},'fid');
  return {n:document.querySelectorAll('#fpick button').length,txt:document.getElementById('bres').textContent}});
j=await inj();
ok(j.img===0&&j.x===0&&j.af===0,'flat list: no injected element or attribute '+JSON.stringify(j));
ok(r.n===1,'flat list: the flat with a non-numeric area is dropped ('+r.n+')');
ok(/Baujahr\s*–/.test(r.txt)&&/– Wohnungen|0 Wohnungen/.test(r.txt),'flat list: invalid year and flat count shown as unknown');
await p.evaluate(()=>document.querySelector('#fpick button').click());await p.waitForTimeout(600);
const h2=await p.evaluate(()=>JSON.parse(localStorage.getItem('apurion.home')));
ok(h2&&h2.by===null&&h2.gf===null&&h2.w.a===80&&h2.w.r===null&&h2.w.f===3101,'stored after pick: only typed values '+JSON.stringify(h2&&[h2.by,h2.gf,h2.w]));
// 3) photo URLs
r=await p.evaluate(()=>[cssUrl('img/ph/141.jpg'),cssUrl('javascript:alert(1)'),cssUrl('https://x.org/a"b\'c(d) e.jpg'),cssUrl(''),httpsUrl('javascript:alert(1)'),httpsUrl('https://commons.wikimedia.org/x')]);
ok(r[0]==="url('img/ph/141.jpg')",'cssUrl keeps a local path: '+r[0]);
ok(r[1]==='none'&&r[3]==='none','cssUrl rejects other protocols and empty values');
ok(r[2]==="url('https://x.org/a%22b%27c%28d%29%20e.jpg')",'cssUrl encodes quotes, brackets, spaces: '+r[2]);
ok(r[4]===''&&r[5]==='https://commons.wikimedia.org/x','httpsUrl only allows https://');
await p.evaluate(()=>go('gemeinde/141'));await p.waitForTimeout(800);
r=await p.evaluate(()=>{const d=document.querySelector('.dimg');return d?{bg:getComputedStyle(d).backgroundImage,a:(d.querySelector('a')||{}).href||''}:null});
ok(r&&/img\/ph\/141\.jpg/.test(r.bg)&&/^https:\/\/commons\.wikimedia\.org\//.test(r.a),'municipality page: photo and credit link still shown '+JSON.stringify(r));
await p.setViewportSize({width:1280,height:900});await p.evaluate(()=>go('filter'));await p.waitForTimeout(500);
await p.evaluate(()=>{document.querySelector('#show').click()});await p.waitForTimeout(800);
r=await p.evaluate(()=>{const f=[...document.querySelectorAll('#lres .kph')].find(e=>e.style.backgroundImage);return f?f.style.backgroundImage:'(no feed photo loaded)'});
ok(/img\/ph\/\d+\.jpg/.test(r),'result cards: lazy photo still loads via cssUrl: '+r);
ok(errs.length===0,'no page errors '+JSON.stringify(errs.slice(0,3)));
console.log(res.join('\n'));const f=res.filter(x=>x.startsWith('FAIL')).length;console.log((res.length-f)+'/'+res.length+' OK');await b.close();process.exit(f?1:0)})();
