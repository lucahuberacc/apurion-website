// Links zu den Zinsseiten der Anbieter auf der Seite Markt: alphabetisch, https, gleich gross, ohne Zinszahlen, in jeder Sprache ganz sichtbar (Luca 30.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_anbieter_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const H={LLB:'llb.ch',Migros:'www.migrosbank.ch',Swiss:'www.swisslife.ch',ZKB:'www.zkb.ch'};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of ['de','en','fr','it','es'])for(const w of [320,390,1280]){const c=await b.newContext({viewport:{width:w,height:844},deviceScaleFactor:2,locale:l+'-CH',reducedMotion:'reduce',colorScheme:w===390?'dark':'light'}),p=await c.newPage(),t=l+' '+w+' ',err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL+'#markt');await p.waitForSelector('.anb a');
  const r=await p.evaluate(()=>{const e=document.querySelector('.anb');return{t:e.innerText,A:[...e.querySelectorAll('a')].map(a=>{const q=a.getBoundingClientRect();return{n:a.textContent.replace('↗','').trim(),u:a.href,rel:a.rel,w:Math.round(q.width),h:Math.round(q.height),cut:a.scrollWidth>a.clientWidth+1}}),wide:document.documentElement.scrollWidth>innerWidth+1}});
  const N=r.A.map(x=>x.n);ok(N.length===4&&N.join()===[...N].sort((x,y)=>x.localeCompare(y,'de')).join(),t+'Reihenfolge '+N);
  ok(r.A.every(x=>x.u.startsWith('https://'+H[x.n.split(' ')[0]]+'/')&&x.rel.includes('noopener')),t+'Links');
  ok(r.A.every(x=>x.h>=44&&x.w===r.A[0].w&&x.h===r.A[0].h&&!x.cut)&&!r.wide,t+'Grösse '+JSON.stringify(r.A));
  ok(!/\d|%/.test(r.t),t+'keine Zinszahl der Anbieter '+r.t);ok(l==='de'||!/Anbieter|Auswahl|Geld/.test(r.t),t+'übersetzt '+r.t);ok(!err.length,t+err[0]);
  if(OUT)await(await p.$('.rtk')).screenshot({path:`${OUT}/anbieter-${l}-${w}.png`});await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
