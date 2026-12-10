// Screenshots for the "So funktioniert's" cards on the start page (img/how/*.png, converted to webp afterwards).
// Run against a local server: URL=http://localhost:8765/ PW=<playwright> CHROME=<chrome> node uat/how_shots.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';const OUT=process.env.OUT||'img/how';
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const ctx=async()=>{const c=await b.newContext({viewport:{width:390,height:780},deviceScaleFactor:2,isMobile:true,hasTouch:true,locale:'de-CH',colorScheme:'light'});
  await c.addInitScript(()=>{localStorage.setItem('apurion.lang','de');window.__noAnim=1});return c};
const hide=p=>p.addStyleTag({content:'#tabbar,.toast,#lang,.langbar{display:none!important} *{transition:none!important;animation:none!important}'});
// 1: inputs
let c=await ctx(),p=await c.newPage();await p.goto(URL+'#suche');await p.waitForTimeout(3000);await hide(p);
await p.screenshot({path:OUT+'/1.png'});
// 2: list with workplace filter
await p.evaluate(()=>{document.getElementById('next')&&document.getElementById('next').click()});await p.waitForTimeout(400);
for(let i=0;i<4&&!(await p.evaluate(()=>location.hash==='#liste'));i++){const n=await p.$('#next, .cta');if(!n)break;await n.click();await p.waitForTimeout(500)}
await p.goto(URL+'#liste');await p.waitForTimeout(4000);
const lv=await p.$('#vw button[data-v="list"]');if(lv){await lv.click();await p.waitForTimeout(500)}
await hide(p);const r=await p.$('#lres');if(r)await r.evaluate(e=>e.scrollIntoView({block:'start'}));await p.evaluate(()=>scrollBy(0,-120));await p.waitForTimeout(300);
await p.screenshot({path:OUT+'/2.png'});
// 3: «Meine Wohnung» report (mocked register lookup)
c=await ctx();p=await c.newPage();
const A={ggdenr:295,ggdename:"Horgen",gdekt:"ZH",strname_deinr:"Seestrasse 1",dplz4:8810,dplzname:"Horgen",gbauj:2004,gastw:4,genh1:7410,gklas:1122,ganzwhg:3,gkode:2687100,gkodn:1235600,gexpdat:"2026-12-01",warea:[110,95,140],wazim:[4.5,3.5,5.5],wstwk:[3101,3102,3103],wstat:[3004,3004,3004],ewid:[1,2,3]};
await p.route(/SearchServer/,q=>q.fulfill({json:{results:[{attrs:{featureId:"1_0",label:"Seestrasse 1 <b>8810 Horgen</b>",lat:47.259,lon:8.598}}]}}));
await p.route(/gebaeude_wohnungs_register\/1_0/,q=>q.fulfill({json:{feature:{attributes:A}}}));
await p.goto(URL+'#wohnung');await p.waitForTimeout(1200);await p.fill('#adr','Seestrasse 1');await p.waitForSelector('#sug button');await p.click('#sug button');
await p.waitForSelector('#fpick button');await p.click('#fpick button');await p.waitForTimeout(600);await p.evaluate(()=>document.getElementById('esave').click());await p.waitForTimeout(1200);
if(await p.$('#bp')){await p.fill('#bp','980000');await p.fill('#by','2015');await p.evaluate(()=>document.getElementById('bsave').click());await p.waitForTimeout(400)}
await hide(p);await p.evaluate(()=>{const e=document.querySelector('.hval');if(e)scrollTo(0,e.getBoundingClientRect().top+scrollY-72)});await p.waitForTimeout(300);await p.screenshot({path:OUT+'/3.png'});
await b.close()})();
