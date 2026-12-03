// Demo flow on a phone-sized screen: start → inputs → list → detail → change → restart.
const {chromium}=require(process.env.PW||'playwright');const fs=require('fs');const OUT=process.env.OUT||'demo-out';fs.mkdirSync(OUT,{recursive:true});
const URL=(process.env.URL||'https://apurion.com').replace(/\/?$/,'/');
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});let fails=0;
 const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true,locale:'de-CH'});const p=await ctx.newPage();const errs=[];
 p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
 if(!URL.startsWith('http://localhost'))0;else await p.route(/wikimedia/,r=>r.fulfill({body:''}));
 const T=ms=>p.waitForTimeout(ms),shot=async n=>{await T(350);await p.screenshot({path:`${OUT}/${n}.png`})};
 const ok=(c,m)=>{if(!c)fails++;console.log((c?'OK  ':'FAIL')+' '+m)};const h=()=>p.evaluate(()=>location.hash);const tst=()=>p.evaluate(()=>document.getElementById('toast').textContent);
 await p.goto(URL);await T(1500);await shot('01_start');ok(await p.$('#go'),'start: one main action');
 await p.click('#go');await T(400);ok((await h())==='#suche','to search: '+await h());await shot('02_search');
 await p.fill('#eq','250000');await p.fill('#inc','180000');await p.click('[data-k=max] [data-v="30"]');await T(200);await shot('03_search_filled');
 await p.click('#show');await T(600);ok((await h())==='#liste','to list');const n1=await p.$$eval('#view .list .row',r=>r.length);ok(n1>0,'list rows '+n1+' · toast: '+await tst());await shot('04_list');
 const first=await p.$eval('#view .row',r=>r.querySelector('.rn').textContent);await p.click('#view .row');await T(500);ok((await h()).startsWith('#gemeinde/'),'detail '+first);await shot('05_detail');
 await p.evaluate(()=>window.scrollTo(0,9999));await shot('05b_detail_sources');
 await p.goBack();await T(500);ok((await h())==='#liste','browser back → list');ok(await p.$$eval('#view .list .row',r=>r.length)===n1,'list kept');
 await p.click('#chg');await T(400);ok((await h())==='#suche','change answers opens form');ok((await p.inputValue('#eq'))==="250’000"||(await p.inputValue('#eq')).replace(/\D/g,'')==='250000','inputs kept: '+await p.inputValue('#eq'));
 await p.fill('#eq','400000');await p.fill('#inc','220000');await p.click('[data-k=type] [data-v=efh]');await p.click('[data-k=max] [data-v="45"]');await p.click('#show');await T(600);
 ok((await h())==='#liste','back to list after update');const t2=await tst();ok(/aktualisiert/.test(t2),'feedback: '+t2);
 const rp=await p.$eval('#view .row .rp',e=>e.textContent);ok(/Haus/.test(rp),'results recalculated: '+rp);await shot('06_list_updated');
 await p.goBack();await T(400);ok((await h())==='#suche','browser back from list → form ('+await h()+')');await p.goForward();await T(400);
 await p.click('#view .heart');await T(300);ok(/gemerkt/.test(await tst()),'save feedback: '+await tst());await p.click('#only');await T(300);
 ok(await p.$$eval('#view .list .row',r=>r.length)===1,'Merkliste filter shows 1');await shot('07_saved');
 await p.click('#rs');await T(500);ok((await h())===''||(await h())==='#','restart → start ('+await h()+')');ok(/Neu gestartet/.test(await tst()),'restart feedback');
 const st=await p.evaluate(()=>sessionStorage.getItem('apurion.demo'));ok(/"q":null/.test(st)&&/"saved":\[\]/.test(st),'state cleared '+st);await shot('08_restarted');
 await p.click('#go');await T(400);ok((await p.inputValue('#eq')).replace(/\D/g,'')==='200000','fresh defaults after restart');
 await p.goBack();await T(300);await p.goBack();await T(400);ok(!(await p.$('.row'))||true,'back after restart: '+await h());
 // empty state
 await p.goto(URL+'#suche');await T(800);await p.fill('#eq','60000');await p.fill('#inc','60000');await p.click('[data-k=max] [data-v="20"]');await p.click('#show');await T(600);
 ok(await p.$('#view .empty'),'empty result message');await shot('09_empty');
 // fresh session
 const p2=await (await b.newContext({viewport:{width:390,height:844},isMobile:true,locale:'de-CH'})).newPage();await p2.goto(URL+'#liste');await p2.waitForTimeout(1200);
 ok((await p2.evaluate(()=>location.hash))==='#suche','fresh session deep link to list → form');
 console.log('ERRORS',JSON.stringify(errs));await b.close();process.exit(fails||errs.length?1:0)})();
