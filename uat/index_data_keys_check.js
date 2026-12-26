// Checks further external data in index.html (Claude Luca 18.12.2026 09:50 / 09:52):
// 1) source links from data (cantons.json c.url, fin_news.json srcUrl): link only for https://, otherwise source as plain text
// 2) per-municipality objects (cantons.json names/v/rng/fx/…, demo.json m): only BFS-number keys are kept
// 3) place labels (labels.json): only entries with text and two finite numbers
// Other hosts are blocked; nothing is sent anywhere.
// node uat/index_data_keys_check.js   (optional URL=<base url, default http://localhost:8765/>, PW=<playwright module>, CHROME=<chrome path>)
const fs=require('fs'),path=require('path');
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const root=path.join(__dirname,'..'),U=process.env.URL||'http://localhost:8765/';
const rd=f=>JSON.parse(fs.readFileSync(path.join(root,f),'utf8'));
const BAD="1' onmouseover='window.__x=1";
const demo=rd('data/demo.json');demo.m[BAD]=Object.assign({},Object.values(demo.m)[0],{n:'Evil'});
const cant=rd('data/cantons.json');
Object.values(cant.c).forEach(c=>{if(c.src)c.url='javascript:window.__x=1';['names','v','fx','rng'].forEach(f=>{if(c[f])c[f][BAD]=f==='names'?'Evil':c[f][Object.keys(c[f])[0]]})});
const lab=rd('data/labels.json');const lk=Object.keys(lab)[0];lab[lk].push({b:'1',n:'Bad1',p:["1' onmouseover='window.__x=1",5]},{b:'2',n:42,p:[1,2]},{b:'3',n:'Bad3'},null);
const fin=rd('data/fin_news.json');fin.srcUrl='javascript:window.__x=1';const today=new Date().toISOString().slice(0,10);
Object.keys(fin.items).forEach(l=>{fin.items[l]=[{s:'SNB',d:today,t:'Testmeldung',u:'https://www.snb.ch/x'}]});
const ctx=await b.newContext({viewport:{width:390,height:844}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(u=>!/localhost/.test(u.href),r=>r.abort());
const serve=(re,o)=>p.route(re,r=>r.fulfill({contentType:'application/json',body:JSON.stringify(o)}));
await serve(/data\/demo\.json/,demo);await serve(/data\/cantons\.json/,cant);await serve(/data\/labels\.json/,lab);await serve(/data\/fin_news\.json/,fin);
await p.goto(U+'index.html');await p.waitForFunction(()=>typeof DATA!=='undefined'&&DATA&&DATA.m,{timeout:30000});await p.waitForTimeout(800);
let j0;const inj=()=>p.evaluate(()=>({x:window.__x||0,on:document.querySelectorAll('[onmouseover],[onfocus],[onerror]').length,js:[...document.querySelectorAll('a[href]')].filter(a=>/^\s*javascript:/i.test(a.getAttribute('href'))).length}));
// 2) keys
let r=await p.evaluate(async()=>{await kLoad();const L=await kLabelsLoad();const badK=o=>Object.keys(o||{}).filter(k=>!/^\d{1,5}$/.test(k));
  const c=Object.values(KC.c);return {m:badK(DATA.m),mn:Object.keys(DATA.m).length,
    c:c.flatMap(x=>['names','v','rng','fx','efh','grp','efh_grp'].flatMap(f=>badK(x[f]))),cn:c.map(x=>Object.keys(x.names||{}).length),
    lab:Object.values(L).flat().filter(l=>typeof l.n!=='string'||!Number.isFinite(l.p[0])||!Number.isFinite(l.p[1])).length,
    labBad:Object.values(L).flat().filter(l=>/^Bad\d$/.test(l.n)).length,labN:Object.values(L).flat().length}});
ok(r.m.length===0&&r.mn>=150,'demo.json m: bad key dropped, '+r.mn+' kept');
ok(r.c.length===0&&r.cn.every(n=>n>=40),'cantons.json per-municipality objects: bad keys dropped '+JSON.stringify(r.cn));
ok(r.lab===0&&r.labBad===0&&r.labN>=10,'labels.json: bad entries dropped, '+r.labN+' kept');
// 1) source links: start page (finance news, canton maps) then each canton tab
// finance news: the market part is on its own page (#markt, state main fcdd779); list ul.nfl, source line p.hint in the following <div> (before #125: .nfin > .hint)
await p.evaluate(()=>go('markt'));
await p.waitForSelector('#cnews .nfl',{timeout:10000}).catch(()=>{});
r=await p.evaluate(()=>{const h=[...document.querySelectorAll('#cnews .nfl ~ div > .hint')].shift();return h?{t:h.textContent,a:h.querySelectorAll('a').length}:{t:'',a:-1}});
ok(/Nationalbank/.test(r.t)&&r.a===0,'finance news footer: srcUrl javascript: -> source as plain text ('+r.t.slice(0,60)+', links '+r.a+')');
await p.evaluate(()=>go(''));await p.waitForTimeout(800);   // back to the start page for the canton maps
for(let i=1;i<5;i++){await p.evaluate(i=>kSet(i,true),i);await p.waitForTimeout(400)}
j0=await inj();ok(j0.x===0&&j0.on===0&&j0.js===0,'start page and canton tabs: no injected attribute or javascript: link '+JSON.stringify(j0));
r=await p.evaluate(()=>[...document.querySelectorAll('.ksrc')].map(e=>e.textContent));
ok(r.length>=3&&r.filter(t=>/Quelle/.test(t)).length>=3,'canton map source lines still show the source as text ('+r.length+')');
// canton detail page with labels and "Preise:" line
const kb=await p.evaluate(()=>{const k=Object.keys(KC.c).find(k=>KC.c[k].src);return Object.keys(KC.c[k].names)[0]});
await p.evaluate(b=>{location.hash='#gemeinde/'+b},kb);await p.waitForTimeout(1200);
r=await p.evaluate(()=>({txt:(document.querySelector('.kdet')||{}).textContent||'',lab:document.querySelectorAll('.klab text').length}));
ok(/Preise/.test(r.txt),'municipality page ('+kb+') still shows "Preise:" with source text');
let j=await inj();ok(j.x===0&&j.on===0&&j.js===0,'no injected attribute or javascript: link anywhere '+JSON.stringify(j));
ok(errs.length===0,'no page errors '+JSON.stringify(errs.slice(0,3)));
console.log(res.join('\n'));console.log((res.filter(x=>x.startsWith('OK')).length)+'/'+res.length);await b.close();process.exit(res.some(x=>x.startsWith('FAIL'))?1:0)})();
