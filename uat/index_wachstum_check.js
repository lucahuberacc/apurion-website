// Wachstum bei wenigen Jahrespreisen (Luca 28.12.2026): ab 8 Jahren mit «≈» und Anzahl Jahre, darunter keine Kachel, im Diagramm «zu wenige Verkäufe». Ranglisten, Karte, Filter und Rendite bleiben bei zwei Dritteln der Jahre.
// Aufruf: PW=… CHROME=… URL=http://localhost:8773/ [OUT=/tmp/bilder] node uat/index_wachstum_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8773/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const V={own:{path:'live',focus:'afford',eq:3000000,inc:900000,type:'etw'},inv:{path:'inv',focus:'ryield',eq:3000000,inc:900000,type:'etw'}};
const AUS={de:'aus {0} Jahren',en:'from {0} years',fr:'sur {0} années',it:'su {0} anni',es:'con {0} años'},WEN={de:'zu wenige Verkäufe',en:'too few sales',fr:'trop peu de ventes',it:'troppo poche vendite',es:'muy pocas ventas'};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 await Promise.all(['de','fr','it','en','es'].map(async l=>{for(const w of [320,390]){
  const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce',deviceScaleFactor:OUT?2:1}),p=await c.newPage(),errs=[];p.on('pageerror',e=>errs.push(e.message));p.setDefaultTimeout(8000);
  await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  await p.goto(URL);await p.waitForSelector('#intro .kin');
  const to=async(q,h,sel)=>{await p.evaluate(([q,h])=>{S.q=Object.assign({},DEF,q);save();if(location.hash==='#'+h)route();else location.hash=h},[q,h]);await p.waitForSelector(sel);await p.waitForTimeout(150)};
  /* Beispiele aus den Daten: voll, kurz (8–11 Jahre), zu wenig */
  const X=await p.evaluate(()=>{const pts=s=>Object.keys(s||{}).map(Number).filter(y=>s[y]&&y>=2008&&y<=HY1),out={bad:[],full:null,few:null,houseFew:null};
   for(const[b,m]of Object.entries(DATA.m))for(const t of['etw','efh']){const P=pts(m[t]),e=P.some(y=>y<=2010)&&P.some(y=>y>=HY1-2),need=Math.ceil((HY1-2007)*2/3),want=!e||P.length<8?0:P.length<need?1:2,s=gShow(m,t),has=!s?0:s.few?1:2;
     if(want!==has||(want===2)!==!!(m.g&&m.g[t])||s&&s.few&&s.n!==P.length)out.bad.push(b+t);
     if(t==='etw'&&P.length){if(has===2&&!out.full&&yMap()[b])out.full=b;if(!has&&!out.few&&latest(m,t))out.few=b}}
   const S_=DATA.m['136'];return Object.assign(out,{sg:gShow(S_,'etw'),rank:!!yMap()['136'],crit:mval('growth','136',S_,'etw','pt'),y13:gTrend({2008:1,2009:1,2010:1,2013:1},2013)!=null,y13b:gTrend({2008:1,2009:1,2013:1},2013)!=null})});
  const t=l+' '+w;ok(!X.bad.length,t+' Regel verletzt: '+X.bad.slice(0,5));ok(X.sg&&X.sg.few&&X.sg.pa>1.5&&X.sg.pa<3,t+' Langnau '+JSON.stringify(X.sg));
  ok(!X.rank&&X.crit==null,t+' Langnau darf nicht in Rangliste oder Vergleich');ok(X.y13&&!X.y13b,t+' Rangliste 2013 braucht weiterhin 4 von 6 Jahren');
  const low=s=>s.toLowerCase().replace(/\u00a0/g,' '),aus=low(AUS[l].replace('{0}',X.sg&&X.sg.n)),wen=low(WEN[l]);
  const look=()=>p.evaluate(()=>{const s=document.querySelector('.pchart'),a=[...s.querySelectorAll('.avt')],W=s.viewBox.baseVal.width;return{aria:s.getAttribute('aria-label'),avt:a.map(e=>e.textContent).join(' '),line:!!s.querySelector('.trd'),fit:a.every(e=>{const b=e.getBBox();return b.x>=-.5&&b.x+b.width<=W+.5}),txt:document.querySelector('#view').textContent,wide:document.documentElement.scrollWidth-innerWidth,
    cut:[...document.querySelectorAll('.g3 *,.ifx b,.ifx small')].filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+1&&!e.closest('svg')).map(e=>e.textContent),top:(document.querySelector('.gd>.ifx,.gd>.g3')||{}).textContent||''}});
  for(const v of ['own','inv']){
   await to(V[v],'gemeinde/136','.pchart');let r=await look();
   ok(r.line&&r.avt.includes('≈')&&low(r.avt).includes(aus),t+' '+v+' Diagramm: '+r.avt);ok(r.fit,t+' '+v+' Beschriftung ragt hinaus');ok(r.wide<=0&&!r.cut.length,t+' '+v+' abgeschnitten '+r.cut);
   const say=r=>r.aria.includes(r.avt)&&r.aria.length>r.avt.length+3;/* Screenreader hören dasselbe, was im Diagramm steht */ok(say(r),t+' '+v+' Screenreader: '+r.aria);
   if(v==='inv')ok(r.top.includes('≈')&&low(r.top).includes(aus),t+' Kachel: '+r.top);
   ok(low(r.txt).split(aus).length>2,t+' '+v+' Alle Zahlen: Anzahl Jahre fehlt');
   if(OUT&&w===390)await p.screenshot({path:`${OUT}/langnau-${v}-${l}.png`});
   await to(V[v],'gemeinde/'+X.few,'.pchart');r=await look();
   ok(say(r),t+' '+v+' zu wenig, Screenreader: '+r.aria);ok(!r.line&&low(r.avt).includes(wen),t+' '+v+' zu wenig, Diagramm: '+r.avt);ok(r.fit&&r.wide<=0&&!r.cut.length,t+' '+v+' zu wenig abgeschnitten '+r.cut);
   ok(!r.top.includes('–'),t+' '+v+' zu wenig, leere Kachel: '+r.top);
   if(OUT&&w===390)await p.screenshot({path:`${OUT}/wenig-${v}-${l}.png`});
   await to(V[v],'gemeinde/'+X.full,'.pchart');r=await look();
   ok(r.line&&!r.avt.includes('≈')&&!low(r.avt).includes(wen),t+' '+v+' voll: '+r.avt);
   ok(say(r),t+' '+v+' voll, Screenreader: '+r.aria);
   await to(V[v],'gemeinde/84','.pchart');r=await look();ok(say(r)&&low(r.aria).includes(wen),t+' '+v+' Dällikon, Screenreader: '+r.aria);
   /* Resultate */
   await to(V[v],'liste','.kg');const K=await p.evaluate(([a])=>{const g=b=>{const e=document.querySelector(".kgo[data-b='"+b+"']");return e?e.textContent.replace(/\u00a0/g,' '):null};return{s:g('136'),f:g(a),wide:document.documentElement.scrollWidth-innerWidth,cut:[...document.querySelectorAll('.kg .ifx b,.kg .ifx small')].filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)}},[X.few]);
   if(v==='own'){ok(K.s&&K.s.includes('≈')&&low(K.s).includes(aus),t+' Karte Langnau: '+K.s);ok(K.f&&!/–(?!\d)/.test(K.f)&&!K.f.includes('2008'),t+' Karte ohne Wachstum: '+K.f)}
   ok(K.wide<=0&&!K.cut.length,t+' '+v+' Liste abgeschnitten '+[...new Set(K.cut)].slice(0,4));
   if(OUT&&w===390&&K.s){await p.evaluate(()=>document.querySelector(".kgo[data-b='136']").scrollIntoView({block:'center'}));await p.waitForTimeout(200);await p.screenshot({path:`${OUT}/liste-${v}-${l}.png`})}}
  ok(!errs.length,t+' Fehler: '+errs);await c.close()}}));
 await b.close();console.log(`${n-f}/${n} ok`);process.exit(f?1:0)})().catch(e=>{console.error(e);process.exit(1)});
