// Resultatkarten: alle Kacheln einer Karte gleich gross, nichts abgeschnitten (Luca 31.12.2026: «ist ja nichts wichtiger als das andere»).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ node uat/index_kacheln_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const live={path:'live',focus:'afford',eq:3e6,inc:2e6,com:true,max:90},zwei={d2:{dest:'win',mode:'pt'}},inv={path:'inv',focus:'ret',eq:3e6,inc:2e6,max:90};
/* Name, Suche, erwartete Zahl Kacheln auf der vollsten Karte */
const V=[['ohne Matura',live,4],['mit Matura',{...live,pri:['price','mat']},5],['zwei Orte und Matura',{...live,...zwei,pri:['price','mat']},6],['Haus',{...live,type:'efh'},4],['Auto',{...live,mode:'car'},3],
 ['Mieten',{path:'live',focus:'rent',rmax:9000,com:true,max:90},3],['Mieten mit Matura',{path:'live',focus:'rent',rmax:9000,com:true,max:90,pri:['price','mat']},4],['Vermieten',inv,3],['Vermieten mit Ort',{...inv,com:true},4],['Vermieten mit zwei Orten',{...inv,...zwei,com:true},5]];
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 /* Sprachen gleichzeitig, damit der Test kurz bleibt */await Promise.all(['de','en','fr','it','es'].map(async l=>{for(const w of [320,390,1100]){const c=await b.newContext({viewport:{width:w,height:844},reducedMotion:'reduce'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');
  for(const [name,q,max] of V){const t=[l,w,name].join(' ')+' ';
   await p.evaluate(q=>{location.hash='';S.q=Object.assign({},DEF,{d2:null},q);S.sort=qSort(S.q);save()},q);await p.waitForSelector('#intro .kin');await p.evaluate(()=>{location.hash='liste'});await p.waitForSelector('#lres .kg');
   const r=await p.evaluate(()=>{const R=e=>e.getBoundingClientRect(),o={n:0,max:0,size:[],out:[],over:[]};for(const k of document.querySelectorAll('#lres .kg')){const D=[...k.querySelectorAll('.ifx>div')],a=D.map(R),K=R(k.querySelector('.kgt'));o.n++;o.max=Math.max(o.max,D.length);const name=k.querySelector('.rn').textContent;
     if(a.some(x=>Math.abs(x.width-a[0].width)>1||Math.abs(x.height-a[0].height)>1))o.size.push(name+' '+a.map(x=>Math.round(x.width)+'x'+Math.round(x.height)));
     if(a.some((x,i)=>a.some((y,j)=>i<j&&x.left<y.right-.5&&y.left<x.right-.5&&x.top<y.bottom-.5&&y.top<x.bottom-.5)))o.over.push(name);
     if(D.some((d,i)=>a[i].left<K.left||a[i].right>K.right||[...d.querySelectorAll('b,small,b>span')].some(e=>{const z=R(e);return z.left<a[i].left-.5||z.right>a[i].right+.5||z.bottom>a[i].bottom+.5||e.clientWidth&&e.scrollWidth>e.clientWidth+1})))o.out.push(name+' '+D.map(d=>d.textContent))}
     o.wide=document.documentElement.scrollWidth>innerWidth+1;return o});
   ok(r.n>5&&r.max===max,t+'Kacheln '+r.max+' statt '+max+' ('+r.n+' Karten)');ok(!r.size.length,t+'nicht gleich gross: '+r.size.slice(0,2));ok(!r.over.length,t+'überlappt: '+r.over.slice(0,2));ok(!r.out.length&&!r.wide,t+'abgeschnitten: '+r.out.slice(0,2))}
  ok(!err.length,l+' '+w+' '+err[0]);await c.close()}}));
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
