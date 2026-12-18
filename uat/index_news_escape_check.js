// Checks values from external data in index.html news and maps (ChatGPT 18.12.2026 09:07):
// 1) building applications: unknown category -> "andere", link to a municipality only for a known BFS number, numbers in the headline coerced, map link only https:// and escaped
// 2) financial news: link only for https://, otherwise title as plain text
// 3) map shapes: keys must be BFS numbers, paths only SVG commands and numbers (demo.json and cantons.json are served with a bad entry)
// Other hosts are blocked; nothing is sent anywhere.
// URL=http://localhost:8765/ node uat/index_news_escape_check.js   (optional PW=<playwright module>, CHROME=<chrome path>)
const fs=require('fs'),path=require('path');
const {chromium}=require(process.env.PW||'playwright');(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const res=[];const ok=(c,m)=>{res.push((c?'OK   ':'FAIL ')+m)};
const root=path.join(__dirname,'..');
const demo=JSON.parse(fs.readFileSync(path.join(root,'data/demo.json'),'utf8'));
demo.shapes["1' onmouseover='window.__x=1"]='M0,0L1,1Z';demo.shapes['99998']="M0,0Z'/><img id=p1 src=x><path d='";
const cant=JSON.parse(fs.readFileSync(path.join(root,'data/cantons.json'),'utf8'));
const k0=Object.keys(cant.c).find(k=>cant.c[k].shapes);cant.c[k0].shapes["x'><img id=p2>"]='M0,0Z';cant.c[k0].shapes['99997']="M0,0Z'><img id=p3>";
const ctx=await b.newContext({viewport:{width:390,height:844}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(u=>!/localhost/.test(u.href),r=>r.abort());
await p.route(/data\/demo\.json/,r=>r.fulfill({contentType:'application/json',body:JSON.stringify(demo)}));
await p.route(/data\/cantons\.json/,r=>r.fulfill({contentType:'application/json',body:JSON.stringify(cant)}));
await p.goto((process.env.URL||'http://localhost:8765/')+'index.html');await p.waitForFunction(()=>typeof DATA!=='undefined'&&DATA&&DATA.m,{timeout:30000});await p.waitForTimeout(600);
// 3) shapes
let r=await p.evaluate(async()=>{await kLoad();const ks=Object.keys(DATA.shapes);const bad=ks.filter(k=>!/^\d+$/.test(k));
  const c=Object.values(KC.c).filter(x=>x.shapes);const cb=c.flatMap(x=>Object.keys(x.shapes)).filter(k=>!/^\d+$/.test(k));
  return {n:ks.length,bad,has98:'99998' in DATA.shapes,cb,has97:c.some(x=>'99997' in x.shapes)}});
ok(r.bad.length===0&&!r.has98&&r.n>=150,'demo.json shapes: bad key and bad path dropped, '+r.n+' kept');
ok(r.cb.length===0&&!r.has97,'cantons.json shapes: bad key and bad path dropped');
const inj=()=>p.evaluate(()=>({img:document.querySelectorAll('img[id^=p]').length,x:window.__x||0,on:document.querySelectorAll('[onmouseover],[onfocus],[onerror]').length,js:[...document.querySelectorAll('a[href]')].filter(a=>/^\s*javascript:/i.test(a.getAttribute('href'))).length}));
let j=await inj();ok(j.img===0&&j.x===0&&j.on===0,'start page after load: no injected element '+JSON.stringify(j));
// 1) + 2) render the news functions with bad values into a test box
r=await p.evaluate(()=>{const box=document.createElement('div');box.id='tbox';document.body.appendChild(box);const out={};
  const it={k:"x' onmouseover='window.__x=1",d:'2026-12-01',b:"261' onfocus='window.__x=1",t:'Neubau <img id=p4>',s:'Str. 1',z:'W3',h:{a:'new',b:[['2<img id=p5>','mfh'],[1,'zzz']],w:'3<img id=p6>',o:'evil'}};
  box.innerHTML="<ul>"+nItem(it,true)+"</ul>";out.cls=box.querySelector('.nk').className;out.link=box.querySelectorAll('a.nm').length;
  const it2=Object.assign({},it,{b:'261',k:'umbau'});box.innerHTML+="<ul>"+nItem(it2,true)+"</ul>";out.link2=box.querySelectorAll('a.nm').length;
  LANG='fr';const hl=headline(it);LANG='de';out.hl=hl;
  box.innerHTML+=nFoot({src:'Kanton Zürich',updated:'2026-12-01',mapUrl:"javascript:alert(1)"});out.mapA=box.querySelectorAll('.hint a').length;
  box.innerHTML+=nFoot({src:'Kanton Zürich',updated:'2026-12-01',mapUrl:"https://example.org/x' onmouseover='window.__x=1"});const a=[...box.querySelectorAll('.hint a')];out.mapB=a.length;out.mapHref=a.length?a[0].getAttribute('href'):'';
  box.innerHTML+="<ul>"+fItem({s:'SNB',d:'2026-12-01',t:'Titel',u:'javascript:alert(1)'})+fItem({s:'SNB',d:'2026-12-01',t:'Titel2',u:'https://www.snb.ch/x'})+"</ul>";
  out.fin=[...box.querySelectorAll('a.nflink')].map(a=>a.getAttribute('href'));out.finTxt=box.textContent.includes('Titel')&&box.textContent.includes('Titel2');
  return out});
j=await inj();
ok(j.img===0&&j.x===0&&j.on===0&&j.js===0,'news test box: no injected element, attribute or javascript: link '+JSON.stringify(j));
ok(r.cls==='nk k-andere','unknown category falls back to "andere" ('+r.cls+')');
ok(r.link===0&&r.link2===1,'municipality link only for a known BFS number');
ok(!/[<>]|img/.test(r.hl)&&!/\d/.test(r.hl),'headline: non-numeric counts dropped, unknown keys ignored ('+r.hl+')');
ok(r.mapA===0&&r.mapB===1&&r.mapHref==="https://example.org/x' onmouseover='window.__x=1",'map link: javascript: dropped, https link kept as one escaped attribute');
ok(r.fin.length===1&&r.fin[0]==='https://www.snb.ch/x'&&r.finTxt,'financial news: link only for https, title still shown');
ok(errs.length===0,'no page errors '+JSON.stringify(errs.slice(0,3)));
console.log(res.join('\n'));console.log((res.filter(x=>x.startsWith('OK')).length)+'/'+res.length);await b.close();process.exit(res.some(x=>x.startsWith('FAIL'))?1:0)})();
