// Kaufhilfe #kaufen: jeder Bildschirm, fünf Sprachen, Handy und Desktop. Hält Lucas Vorgaben vom 27.12.2026 fest:
// keine ganzen Sätze, Beträge mit Tasten, alle Tasten gleich gross, eine Aufgabe pro Bildschirm, nichts geht beim Zurückgehen verloren.
// URL=http://localhost:8765/ node uat/kaufen_flow_check.js   (optional PW, CHROME, SHOTS=<ordner>)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',SH=process.env.SHOTS;
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
for(const [l,w,h,dark] of [['de',390,844],['en',390,844],['de',320,640],['en',320,640],['fr',320,640],['it',320,640],['es',320,640],['de',1280,860,1]]){const tag=l+' '+w+' ';
  const c=await b.newContext({viewport:{width:w,height:h},locale:'de-CH',reducedMotion:'reduce',colorScheme:dark?'dark':'light',deviceScaleFactor:SH&&w===390?1.5:1});
  await c.addInitScript(l=>{try{localStorage.setItem('apurion.lang',l)}catch(e){}},l);await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());
  const p=await c.newPage();p.setDefaultTimeout(5000);const er=[];p.on('pageerror',e=>er.push(e.message));const hash=()=>p.evaluate(()=>location.hash);
  const size=new Set(),click=async s=>{await p.click(s);await p.waitForTimeout(40)};
  const see=async k=>{if(SH)await p.waitForTimeout(250);const o=await p.evaluate(()=>{const v=document.querySelector('.kauf'),long=[];const tw=document.createTreeWalker(v,NodeFilter.SHOW_TEXT);let t;
      while(t=tw.nextNode()){const e=t.parentElement,s=t.data.trim();if(!s||e.closest('textarea,svg')||!e.getClientRects().length||(e.closest('details:not([open])')&&!e.closest('summary')))continue;if(s.split(/\s+/).length>6)long.push(s)}
      const q=(s,f)=>[...new Set([...v.querySelectorAll(s)].map(f))],R=e=>e.getBoundingClientRect();
      return{long,wide:document.documentElement.scrollWidth-innerWidth,junk:/undefined|NaN|null|\{\d\}/.test(v.innerText),opt:q('.ko>*',e=>Math.round(R(e).width)+'x'+Math.round(R(e).height)),main:q('.kb',e=>Math.round(R(e).height)),
        cut:[...v.querySelectorAll('.ko>*,.kb,h1,.kmix div,.kw b,.kw em,.kck,.kbars b,.kbars small')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),small:[...v.querySelectorAll('button,a,summary')].filter(e=>e.getClientRects().length&&!e.closest('details:not([open])>:not(summary)')&&R(e).height<44).map(e=>e.textContent)}});
    ok(!o.long.length,tag+k+': zu viel Text '+o.long);ok(o.wide<=0,tag+k+': ragt heraus '+o.wide);ok(!o.junk,tag+k+': fehlerhafter Text');ok(!o.cut.length,tag+k+': abgeschnitten '+o.cut);ok(!o.small.length,tag+k+': Taste zu klein '+o.small);
    o.opt.forEach(x=>size.add(x));ok(o.main.every(x=>x===56),tag+k+': Haupttasten ungleich '+o.main);if(SH&&w===390&&l==='de')await p.screenshot({path:`${SH}/${k}.png`,fullPage:true})};
  try{await p.goto(URL);await p.waitForSelector('.kin');await p.waitForTimeout(300);ok(await p.$eval('.kin',e=>e.getBoundingClientRect().bottom<innerHeight-60),tag+'Einstieg sofort sichtbar');if(SH)await p.screenshot({path:`${SH}/start-${l}-${w}.png`});
    await click('.kin');ok(await hash()==='#kaufen',tag+'Einstieg führt zur Kaufhilfe');await see('weg');await click('.kw .nx button');
    ok((await p.$$('[data-do^="set:eq"]')).length===5&&(await p.$$('[data-do^="set:inc"]')).length===5,tag+'Beträge mit Tasten');await see('budget');
    await click('[data-do="own:eq"]');await p.fill('[data-own=eq]','180000');ok(/900.?000/.test(await p.innerText('.ksum>b')),tag+'eigener Betrag rechnet');await see('betrag');await click('[data-do="set:eq:300000"]');
    const site=await p.evaluate(()=>num0(maxPrice(300000,200000)));ok((await p.innerText('.ksum>b')).includes(site),tag+'gleicher Preis wie die Suche');
    const run=async(i,s)=>{for(let j=0;j<20;j++){const t=await p.$('.kauf [data-do^="ok:"],.kauf [data-do="reno:1"]');if(!t){await see(s+'-ende');return}
      ok(!(await p.$$('.kauf .kr')).length&&(await p.$$('.kauf .kq')).length===1,tag+s+j+': genau eine Aufgabe');await see(s+(j+1));
      if(await p.$('.kauf [data-do="reno:1"]')){await click('.kauf [data-do="reno:1"]');continue}
      const k=await p.$('.kck');if(k){await k.click();await click('.khp');await see(s+(j+1)+'-hilfe');ok(await p.$eval('.kck',e=>e.getAttribute('aria-checked')==='true'),tag+'abgehakt')}
      const a=await p.$('.kq .kb[data-to^="kaufen/"]');if(a){const was=await hash();await a.click();await p.waitForTimeout(40);if(await p.$('[data-do^="arb:"]')){for(const z of [0,4,7])if(await p.$(`[data-do="arb:${z}"][aria-pressed=false]`))await click(`[data-do="arb:${z}"]`)}
        await see(s+(j+1)+'-aktion');if(await p.$('#kta')){const x=await p.inputValue('#kta');ok(/Guten Tag/.test(x)&&!/undefined|NaN/.test(x),tag+'Anfrage auf Deutsch');
          if(await p.$('[data-do="tog:geld"]')){ok(!/Haushaltseinkommen/.test(x),tag+'Einkommen nur auf Wunsch');await click('[data-do="tog:geld"]');ok(/Haushaltseinkommen/.test(await p.inputValue('#kta')),tag+'Einkommen ergänzt')}}
        await click('#bk');ok(await hash()===was,tag+s+j+': zurück zur Aufgabe')}
      await click('.kauf [data-do^="ok:"]')}ok(false,tag+s+' endet nicht')};
    await click('.kauf>.kb');await run(0,'a');await click('.kauf>.kb');
    await see('standort');const cnt=async()=>+(await p.innerText('.kn')).replace(/\D/g,''),n45=await cnt();ok(n45>0,tag+'Gemeinden gefunden');await click('[data-do="set:max:90"]');ok(await cnt()>=n45,tag+'mehr Zeit, mehr Gemeinden');
    const before=await cnt();await click('.kh');ok(await p.evaluate(()=>S.saved.length===1),tag+'Favorit gemerkt');
    await click('[data-do=all]');await p.waitForSelector('#lres .row');ok((await p.$$('#lres .list .row')).length===before,tag+'Liste zeigt dieselben Gemeinden');await p.goBack();await p.waitForSelector('.kn');ok(await cnt()===before,tag+'Auswahl bleibt nach Zurück');
    await click('.kauf>.kb:not(.zw)');await run(2,'c');await click('.kauf>.kb');await run(3,'d');await click('.kauf>.kb');await run(4,'e');await click('.kauf>.kb');await run(5,'f');
    await click('[data-to="kaufen/steuer"]');await see('steuer');await click('.kauf>.kb');ok((await p.$$('.kw .ok')).length===6,tag+'Weg abgeschlossen');await see('fertig');
    await p.reload();await p.waitForSelector('.kw');ok((await p.$$('.kw .ok')).length===6,tag+'bleibt nach Neuladen');
    for(const x of ['kaufen/9','kaufen/brief/x','kaufen/3/99','kaufen/brief/constructor']){await p.evaluate(h=>{location.hash=h},x);await p.waitForTimeout(80);ok(await p.$('.kauf h1'),tag+'falsche Adresse '+x)}
    await p.evaluate(()=>localStorage.setItem('apurion.buy','{"eq":"<img src=x onerror=alert(1)>","ok":7,"arb":["<b>"],"tk":{"<i>":true},"max":7}'));await p.goto(URL+'?x#kaufen/1');await p.waitForSelector('.ksum');ok(!(await p.$('.kauf img'))&&/\d/.test(await p.innerText('.ksum>b')),tag+'beschädigte Angaben harmlos');
    ok(size.size===1,tag+'alle Auswahltasten gleich gross '+[...size]);
  }catch(e){ok(false,tag+'Abbruch '+e.message.slice(0,220))}ok(!er.length,tag+'Seitenfehler '+er);await c.close()}
console.log(n-bad+'/'+n);await b.close();process.exit(bad?1:0)})();
