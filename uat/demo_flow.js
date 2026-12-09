// Demo flow on a phone-sized screen (390 × 844), fresh session:
// start → inputs → list → detail → favourite → change inputs from the open detail → list updated;
// then a new visit: "Letzte Suche fortsetzen" restores search + favourite; "Neue Suche" starts with defaults and an empty Merkliste.
const {chromium}=require(process.env.PW||'playwright');const fs=require('fs');
const OUT=process.env.OUT||'demo-out';fs.mkdirSync(OUT,{recursive:true});
const URL=(process.env.URL||'https://apurion.com').replace(/\/?$/,'/');
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});let fails=0;const errs=[];
 const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true,locale:'de-CH'});
 const mk=async()=>{const p=await ctx.newPage();p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console: '+m.text())});
   if(URL.startsWith('http://localhost'))await p.route(/wikimedia/,r=>r.fulfill({body:''}));return p};
 let p=await mk();
 const T=ms=>p.waitForTimeout(ms),shot=async n=>{await T(350);await p.screenshot({path:`${OUT}/${n}.png`})};
 const ok=(c,m)=>{if(!c)fails++;console.log((c?'OK  ':'FAIL')+' '+m)};const h=()=>p.evaluate(()=>location.hash);
 const tst=()=>p.evaluate(()=>document.getElementById('toast').textContent);const rows=()=>p.$$eval('#view .list .row',r=>r.length);const steps=()=>p.evaluate(()=>[...document.querySelectorAll('.st')].map(s=>s.className.replace('st','').trim()||'-').join(','));
 const cnt=()=>p.evaluate(()=>(document.querySelector('.count')||{}).textContent||'');const merk=()=>p.evaluate(()=>'('+(((document.querySelector('#st3 b')||{}).textContent)||'0')+')');
 // 1 fresh session: start → detail
 await p.goto(URL);await T(1500);await shot('01_start');ok(await p.$('#go'),'start page with one main action');ok(/Eigentumswohnungen \+\d+ %/.test(await p.textContent('#hil')),'buy vs rent index inside the map card: '+(await p.textContent('#hil')));
 {const bx=await p.$('#tl');const r=await bx.boundingBox();await p.mouse.click(r.x+r.width*0.38,r.y+r.height/2);await T(400);const yr=await p.textContent('#hy');ok(+yr>2010&&+yr<2018&&/gegenüber 2008/.test(await p.textContent('#hil'))&&(await p.$eval('#tcur',e=>+e.getAttribute('x1')))>40,'tap on chart sets map year: '+yr+' · '+(await p.textContent('#hil')));}
 ok((await p.$$('#cnews .nlink')).length>=3,'top news link to the gazette notice');ok((await p.$$('#cnews .ni')).length>=3,'start page: new housing projects from the official gazette ('+(await p.$$('#cnews .ni')).length+')');ok(!(await p.$('#res')),'fresh visit: nothing to continue');
 await p.evaluate(()=>heroPaint(2025));await T(300);await p.click('.hmap path[data-b="118"]');await T(600);ok((await h())==='#gemeinde/118','tap on start map opens the municipality');ok(await p.$('.loc path.me')&&/km .* Zürich HB/.test(await p.textContent('#ldist')),'detail shows location in the canton: '+await p.textContent('#ldist'));await p.goBack();await T(600);
 await p.click('#go');await T(400);ok((await h())==='#suche','→ inputs');await shot('02_inputs');
 await p.fill('#eq','250000');await p.fill('#inc','180000');await p.click('#show');await T(600);
 const setT=async v=>{await p.evaluate(v=>{const r=document.getElementById('tr');r.value=v;r.dispatchEvent(new Event('input'))},v);await T(250)};
 ok((await h())==='#liste','"Gemeinden anzeigen" → list directly');ok((await steps())==='done,on,-','step bar: 1 done, 2 active');ok(!(await p.$('.feed'))&&(await p.$$('.row')).length>0,'phones open the list view by default (PR #8)');await p.click('#vw button[data-v="feed"]');await T(600);ok(await p.$('.feed .fcard'),'cards you swipe through (feed)');ok(await p.evaluate(()=>getComputedStyle(document.documentElement).scrollSnapType.startsWith('y')),'vertical snap scrolling on');ok((await p.$$('.fcard .fkv .k.t1,.fcard .fkv .k.t2,.fcard .fkv .k.t3')).length>0,'cards: metrics colour-coded vs canton');
 {const n0=+(await cnt()).replace(/\D/g,'');await p.evaluate(()=>{const r=document.getElementById('xr');r.value=105;r.dispatchEvent(new Event('input'))});await T(400);const n1=+(await cnt()).replace(/\D/g,'');
  const tx=await p.$$eval('.fcard .fkv .k:nth-child(2) b',a=>a.map(e=>parseInt(e.textContent)));ok(n1<n0&&tx.every(v=>v<=105),'tax filter ≤105 %: '+n0+' → '+n1);
  await p.evaluate(()=>{const r=document.getElementById('gr');r.value=3;r.dispatchEvent(new Event('input'))});await T(400);const n2=+(await cnt()).replace(/\D/g,'');ok(n2<=n1,'growth filter ≥3 %/Jahr: '+n1+' → '+n2);
  await p.click('#frs');await T(400);ok(+(await cnt()).replace(/\D/g,'')===n0,'reset filters: '+n0);}
 {const fc=await p.$('.fcard .fph');await fc.scrollIntoViewIfNeeded();await T(600);await fc.dblclick();await T(500);ok(/gemerkt/.test(await tst()),'double-tap photo saves: '+await tst());await p.click('#st3');await T(400);await p.click('.cmp .heart');await T(300);await p.click('#st2');await T(600);}
 const cA=await cnt();await setT(20);const cB=await cnt();ok(cA!==cB,'live travel slider: 40 → 20 Min.: '+cA+' → '+cB);await setT(30);
 await p.click('#tm [data-v=car]');await T(250);const cC=await cnt();ok(/Auto/.test(await p.textContent('#tv')),'car mode: '+await p.textContent('#tv')+' · '+cC);await p.click('#tm [data-v=pt]');await T(250);
 await p.selectOption('#sort','value');await T(300);{const v=await p.$$eval('#lres .fcard',a=>a.slice(0,5).map(e=>{const m=DATA.m[e.dataset.b];return m.v&&m.v[S.q.type]&&m.v[S.q.type].i?m.v[S.q.type].i:-999}));ok(v.every((x,i)=>!i||v[i-1]>=x),'sort by value index: '+v.join(', '))}await p.selectOption('#sort','growth');await T(300);{const g=await p.$$eval('#lres .rm',a=>a.map(e=>(e.textContent.match(/([+-]?\d+[.,]?\d*)\s*%\/Jahr/)||[])[1]).filter(Boolean).map(v=>+v.replace(',','.')));ok(g.length>1&&g.every((v,i)=>!i||g[i-1]>=v),'sort by 10-year growth: '+g.slice(0,3).join(', '))}await p.selectOption('#sort','price');await T(300);const c1=await cnt();ok(await rows()>0,'list: '+c1+' · toast: '+await tst());await shot('03_list');await p.evaluate(()=>{document.querySelectorAll('.fcard')[1].scrollIntoView();window.scrollBy(0,140)});await T(1200);{const top=await p.evaluate(()=>{const hh=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hh'));const c=[...document.querySelectorAll('.fcard')].map(e=>Math.round(e.getBoundingClientRect().top-hh));return c.filter(v=>Math.abs(v)<=12).length});ok(top===1,'scroll snaps a card to the top');}await p.evaluate(()=>window.scrollTo(0,0));await T(400);
 await p.click('#vw [data-v=list]');await T(400);ok(!(await p.$('.fcard'))&&(await rows())>0&&!(await p.evaluate(()=>document.documentElement.classList.contains('snap'))),'switch to classic list');await p.click('#vw [data-v=feed]');await T(400);const name1=await p.$eval('#view .row .rn',e=>e.textContent);
 await p.click('#view .heart');await T(300);ok(/gemerkt/.test(await tst()),'favourite: '+await tst());ok(/\(1\)/.test(await merk()),'Merkliste '+await merk());await p.click('#st3');await T(500);ok((await h())==='#favoriten'&&(await p.$$('.cmp tbody tr')).length===1,'step 3: favourites with comparison');await p.click('.cmp tbody tr th');await T(500);ok((await h()).startsWith('#gemeinde/')&&/Favoriten/.test(await p.textContent('#bk')),'favourite → detail, back to Favoriten');await p.click('#st2');await T(600);ok((await h())==='#liste','step 2 → back to exploring');
 await p.click('#view .row .rn');await T(500);ok((await h()).startsWith('#gemeinde/'),'detail '+name1);ok((await p.$$('.kv .t1,.kv .t2,.kv .t3')).length>=3,'detail: metrics colour-coded vs canton');await shot('04_detail');
 const dtxt=await p.evaluate(()=>document.getElementById('view').textContent);ok(!/Monatskosten|pro Monat/.test(dtxt),'no modelled monthly costs on detail');ok(/Auto nach Zürich HB/.test(dtxt),'car time on detail (also inside folded sections)');
 ok(await p.$('.pchart .ax'),'price chart has a scale');ok(/Preis-Leistung/.test(await p.textContent('.ratios'))&&(await p.$$('.ratios details')).length>=1,'ratio tiles with formula: '+(await p.textContent('.ratios .wide b')));ok(/comparis\.ch\/immobilien\/marktplatz\/[a-z0-9-]+\/(wohnung|haus)\/kaufen$/.test(await p.getAttribute('#cmp','href'))&&(await p.$$('.portals a[href*=homegate],.portals a[href*=immoscout24]')).length===2,'main link to Comparis, plus Homegate and ImmoScout24: '+await p.getAttribute('#cmp','href'));await p.waitForSelector('#mnews .nsum, #mnews .rm',{timeout:8000}).catch(()=>{});if(await p.$('#nf')){const r0=(await p.$$('#nlist .ni')).length;await p.click('#nf [data-v=all]');await T(300);const r1=(await p.$$('#nlist .ni')).length;ok(r1>=r0,'news filter important '+r0+' / all '+r1);await p.click('#nf [data-v=rel]');await T(200);}ok(await p.$('#mnews .nsum, #mnews .rm'),'municipality page: building projects '+((await p.textContent('#mnews .nsum').catch(()=>''))||'').replace(/\s+/g,' '));
 ok(/Statistisches Amt/.test(dtxt)&&/20\d\d/.test(dtxt),'source and period on detail');
 await p.goBack();await T(400);ok((await h())==='#liste'&&(await cnt())===c1,'browser back → same list');await p.goForward();await T(400);
 // 2 change an input from the open detail
 await p.click('#chg2');await T(400);ok((await h())==='#suche','"Angaben ändern" from detail opens inputs');
 ok((await p.inputValue('#eq')).replace(/\D/g,'')==='250000','current inputs kept ('+await p.inputValue('#eq')+')');await shot('05_change');
 await p.fill('#eq','400000');await p.click('#show');await T(600);
 const c2=await cnt();ok((await h())==='#liste','→ list after update');ok(/aktualisiert/.test(await tst()),'feedback: '+await tst());ok(c2!==c1,'results recalculated: '+c1+' → '+c2);
 ok(/\(1\)/.test(await merk()),'favourite kept within the search: '+await merk());await shot('06_updated');
 // 3 new visit: continue restores search + favourite
 await p.close();p=await mk();await p.goto(URL);await T(1500);ok(await p.$('#res'),'new visit offers "Letzte Suche fortsetzen"');await shot('07_newvisit');
 await p.click('#res');await T(600);ok((await h())==='#liste','continue → list');ok((await cnt())===c2,'search restored: '+await cnt());ok(/\(1\)/.test(await merk()),'favourite restored: '+await merk());
 // 4 new search: defaults, empty Merkliste
 await p.click('#rs');await T(500);ok((await h())==='#suche','"Neue Suche" → inputs');ok((await p.inputValue('#eq')).replace(/\D/g,'')==='200000','defaults');ok(/Neue Suche/.test(await tst()),'feedback: '+await tst());
 await p.click('#show');await T(600);ok(/\(0\)/.test(await merk()),'new search: empty Merkliste '+await merk());await shot('08_newsearch');
 // 5 empty result + deep link without search
 await p.goto(URL+'#suche');await T(800);await p.fill('#eq','60000');await p.fill('#inc','60000');await p.click('#show');await T(600);await setT(10);
 ok(await p.$('#view .empty'),'empty result message');
 const p3=await (await b.newContext({viewport:{width:390,height:844},isMobile:true,locale:'de-CH'})).newPage();await p3.goto(URL+'#liste');await p3.waitForTimeout(1200);
 ok((await p3.evaluate(()=>location.hash))==='#suche','fresh browser, link to list → inputs');
 // language like on apple.com: banner on first visit, choice kept, globe button to change
 const p4=await (await b.newContext({viewport:{width:390,height:844},isMobile:true,locale:'fr-CH'})).newPage();p4.on('pageerror',e=>errs.push(e.message));await p4.goto(URL);await p4.waitForTimeout(1500);
 ok(await p4.isVisible('#lang')&&(await p4.inputValue('#lsel'))==='fr','first visit: language banner suggests Français');
 await p4.click('#lgo');await p4.waitForTimeout(400);ok(/Zurich/.test(await p4.textContent('h1'))&&(await p4.textContent('#go'))==='Trouver des communes','French after «Continuer»: '+await p4.textContent('#go'));
 await p4.reload();await p4.waitForTimeout(1500);ok(!(await p4.isVisible('#lang'))&&/Trouver/.test(await p4.textContent('#go')),'choice kept after reload, banner gone');
 await p4.click('#lb');await p4.waitForTimeout(400);await p4.click('.lopt[data-l=en]');await p4.waitForTimeout(500);ok((await p4.textContent('#go'))==='Find matching municipalities','globe button → language sheet → English');
 await p4.waitForSelector('#cnews .nhl',{timeout:8000}).catch(()=>{});ok(/build|flats|apartment/i.test(await p4.textContent('#cnews .nhl').catch(()=>'')),'top news headline in English: '+(await p4.textContent('#cnews .nhl').catch(()=>'')));await p4.click('#go');await p4.waitForTimeout(300);await p4.click('#show');await p4.waitForTimeout(600);ok(/municipalit/.test(await p4.textContent('.count')||''),'English list: '+await p4.textContent('.count'));
 await p4.evaluate(()=>{const f=document.querySelector('#vw button[data-v="feed"]');if(f&&!document.querySelector('.feed'))f.click()});await p4.waitForTimeout(600);await p4.evaluate(()=>document.querySelectorAll('.fcard')[3].scrollIntoView());await p4.waitForTimeout(800);const nm=await p4.evaluate(()=>document.querySelectorAll('.fcard')[3].dataset.b);
 await p4.evaluate(()=>document.getElementById('lb').click());await p4.waitForTimeout(400);const vis=await p4.evaluate(()=>{const r=document.getElementById('lsheet').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1});ok(vis,'language sheet visible while deep in the cards');
 await p4.evaluate(()=>document.querySelector('.lopt[data-l=it]').click());await p4.waitForTimeout(900);const at=await p4.evaluate(()=>{const hh=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hh'));return [...document.querySelectorAll('.fcard')].find(c=>Math.abs(c.getBoundingClientRect().top-hh)<40)?.dataset.b});
 ok(at===nm&&/comun/.test(await p4.textContent('#lbar .count')),'switch to Italiano keeps the same card: '+at+' / '+nm);
 // «Wo hat sich Kaufen gelohnt?»: Rangliste mit Balken, folgt dem Jahr der Zeitachse
 {const c6=await b.newContext({viewport:{width:390,height:844},isMobile:true,locale:'de-CH'});const p6=await c6.newPage();p6.on('pageerror',e=>errs.push(e.message));await p6.goto(URL);await p6.waitForTimeout(1500);
  await p6.evaluate(()=>{heroStop();heroPaint(2025)});await p6.waitForTimeout(700);const n1=await p6.$$eval('#hyc .ybr',r=>r.filter(x=>!x.classList.contains('off')).length);
  const t25=await p6.textContent('#hys');await p6.evaluate(()=>heroPaint(2016));await p6.waitForTimeout(700);const t16=await p6.textContent('#hys');
  ok(n1===8&&/2025/.test(t25)&&/2016/.test(t16)&&t25!==t16,'buying-paid-off ranking: 8 bars, story follows the year');
  await p6.click('#hymore');await p6.waitForTimeout(700);ok(await p6.$$eval('#hyc .ybr',r=>r.filter(x=>!x.classList.contains('off')).length)>8,'show all municipalities');await c6.close()}
 // «Meine Wohnung»: Adresse → Wohnung aus dem GWR → Angaben → Bericht (lokal mit Testgebäude, live mit echtem Register)
 {const c5=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,locale:'de-CH'});const p5=await c5.newPage();p5.on('pageerror',e=>errs.push(e.message));
  if(URL.startsWith('http://localhost')){const A={ggdenr:295,ggdename:"Horgen",gdekt:"ZH",strname_deinr:"Testweg 1",dplz4:8810,dplzname:"Horgen",gbauj:1995,gastw:4,genh1:7530,gklas:1122,ganzwhg:3,gkode:2687100,gkodn:1235600,gexpdat:"2026-12-01",warea:[110,95,140],wazim:[4.5,3.5,5.5],wstwk:[3101,3102,3103],wstat:[3004,3004,3004],ewid:[1,2,3]};
    await p5.route(/SearchServer/,r=>r.fulfill({json:{results:[{attrs:{featureId:"1_0",label:"Testweg 1 <b>8810 Horgen</b>"}}]}}));await p5.route(/gebaeude_wohnungs_register\/1_0/,r=>r.fulfill({json:{feature:{attributes:A}}}));}
  await p5.goto(URL+'#wohnung');await p5.waitForTimeout(1500);ok(await p5.$('#tabbar [aria-current=page][data-h=wohnung]'),'tab bar: «Meine Wohnung» active');
  await p5.fill('#adr',URL.startsWith('http://localhost')?'Testweg 1':'Seestrasse 50 Horgen');await p5.waitForSelector('#sug button',{timeout:10000}).catch(()=>{});await p5.click('#sug button');
  await p5.waitForSelector('#fpick button, #hpick',{timeout:15000}).catch(()=>{});const nf=(await p5.$$('#fpick button')).length;ok(nf>0||await p5.$('#hpick'),'GWR building with flats: '+nf);
  await p5.click(nf?'#fpick button':'#hpick');await p5.waitForTimeout(800);ok((await p5.evaluate(()=>location.hash))==='#wohnung/angaben'&&+(await p5.inputValue('#ea'))>0,'details form prefilled from the register: '+await p5.inputValue('#ea')+' m²');
  await p5.evaluate(()=>document.getElementById('esave').click());await p5.waitForTimeout(1500);
  ok(await p5.$('.hval'),'report with value card: '+((await p5.textContent('.hval .big').catch(()=>''))||'(house)'));
  await p5.waitForSelector('#hnews .ni, #hnews p.rm',{timeout:8000}).catch(()=>{});ok(await p5.$('#hnews a[href*="data/rss/"]'),'nearby building applications + RSS link');
  if(await p5.$('#bp')){await p5.fill('#bp','900000');await p5.fill('#by','2016');await p5.evaluate(()=>document.getElementById('bsave').click());await p5.waitForTimeout(400);ok(/CHF/.test(await p5.textContent('#hbuy .big')),'gain since purchase: '+await p5.textContent('#hbuy .big'))}
  await p5.reload();await p5.waitForTimeout(1500);ok(await p5.$('.hval')&&await p5.evaluate(()=>!!localStorage.getItem('apurion.home')),'kept on this device after reload');
  const rss=await (await p5.request.get(URL+'data/rss/295.xml')).text();ok(/<rss/.test(rss)&&/<item>/.test(rss),'RSS feed for Horgen is served');
  await p5.evaluate(()=>document.getElementById('hdel').click());await p5.waitForTimeout(500);ok(!(await p5.evaluate(()=>localStorage.getItem('apurion.home'))),'delete removes it from the device');await c5.close()}
 console.log('ERRORS',JSON.stringify(errs));await b.close();process.exit(fails||errs.length?1:0)})();
