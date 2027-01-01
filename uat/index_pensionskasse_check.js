// Pensionskasse auf der Filterseite (Luca 01.01.2027): die 10-%-Regel der Banken steht beim Regler, Beziehen und Verpfänden sind erklärt, die Rechnung bleibt gleich.
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_pensionskasse_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
/* Bankregel, hier noch einmal unabhängig gerechnet */
const max=(h,i,k)=>{let lo=0,hi=2e7;const o=P=>{const M=Math.max(0,P-h-k);return h+k>=.2*P&&h>=.1*P&&.05*M+.01*P+Math.max(0,M-P*2/3)/15<=i/3};for(let j=0;j<60;j++){const m=(lo+hi)/2;o(m)?lo=m:hi=m}return Math.floor(lo/1000)*1000};
const DE=/(?<![\p{L}])(und|der|die|das|für|Pensionskasse|Hypothek|Steuer|bleibt|Bezug|Beziehen|Regel)(?![\p{L}])/u;
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const [l,w,ag] of [['de',390],['de',320,1],['en',390],['fr',320],['it',320],['es',320]]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',serviceWorkers:'block'}),p=await c.newPage(),t=l+w+' ';p.setDefaultTimeout(8000);const err=[];p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(([l,ag])=>{localStorage.setItem('apurion.lang',l);if(ag)sessionStorage.setItem('apurion.canton','ag')},[l,ag]);await p.goto(URL);await p.waitForSelector('.kin');await p.locator('#intro .kin').first().click();await p.waitForSelector('#show');
  await p.click('details[data-k=vo] summary');const set=async(g,v)=>{const i=p.locator(`.ksl[data-g=${g}] input[data-own]`);await i.fill(String(v));await i.dispatchEvent('change');await p.waitForTimeout(80)},txt=()=>p.innerText('#kpk'),on=()=>p.$$eval('#kpk .on',e=>e.length),P=()=>p.evaluate(()=>qP(S.q));
  ok((await txt()).includes('10')&&await on()===0,t+'Regel steht beim Regler '+await txt());
  // Grenze durch die 10 %: 50'000 + 0 und viel Pensionskasse, hohes Einkommen
  for(const [eq,v3,pk,inc,lim] of [[50000,0,300000,400000,1],[50000,30000,300000,400000,1],[200000,0,100000,90000,0],[200000,0,0,400000,0],[300000,0,50000,400000,0]]){await set('eq',eq);await set('v3',v3);await set('pk',pk);await set('inc',inc);const v=await P(),s=max(eq+v3,inc,pk);ok(v===s,t+'Preisrahmen '+[eq,v3,pk,inc]+': '+v+' statt '+s);ok((await on()>0)===!!lim,t+'Hinweis '+[eq,v3,pk,inc]+' '+await txt());if(lim)ok(s===10*(eq+v3)&&(await txt()).replace(/\D/g,'').startsWith(String(eq+v3)),t+'Betrag im Hinweis '+await txt())}
  await set('pk',10000);ok(/20.?000/.test(await txt()),t+'Mindestbetrag');await set('pk',20000);ok(!/20.000 (möglich|erst)/.test(await txt())&&await on()===0,t+'ab 20 000 kein Hinweis');
  await p.click('.kpv summary');const x=await p.innerText('.kpv');ok(await p.$$eval('.kpv tbody tr',e=>e.length===4&&e.every(r=>r.children.length===3&&[...r.children].every(c=>c.textContent&&!c.textContent.includes('|')))),t+'Tabelle');if(l!=='de')ok(!x.split('\n').some(s=>DE.test(s)),t+'deutsche Reste '+x.split('\n').filter(s=>DE.test(s)).join(' | '));
  ok(await p.$eval('.kpv a',a=>a.href.startsWith('https://www.bsv.admin.ch/')&&a.rel==='noopener'),t+'Quelle');ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),t+'ragt heraus');if(OUT)await p.screenshot({path:`${OUT}/pk-${l}-${w}.png`,fullPage:true});
  await p.click('[data-do="use:inv"]');await p.waitForTimeout(150);ok(!(await p.$('#kpk')),t+'Vermieten ohne Pensionskasse');ok(!err.length,t+'Fehler '+err[0]);await c.close()}
 await b.close();console.log((n-f)+'/'+n);process.exit(f?1:0)})();
