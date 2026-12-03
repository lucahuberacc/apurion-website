// Regression check for the monthly cost (normal owner view): shared tax cancels in buy vs. rent,
// card, list and breakdown agree after rounding. Usage: URL=... [STUB=leaflet stub] node uat/cost_check.js
const {chromium}=require(process.env.PW||'playwright');const fs=require('fs');
const URL=process.env.URL||'https://apurion.com';
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 const p=await (await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,locale:'en-GB'})).newPage();
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 if(process.env.STUB)await p.route('**/*',r=>{const u=r.request().url();if(u.includes('leaflet.js'))return r.fulfill({body:fs.readFileSync(process.env.STUB,'utf8'),contentType:'application/javascript'});
   if(u.startsWith('http://localhost'))return r.continue();return r.fulfill({body:''})});
 await p.goto(URL,{waitUntil:'networkidle'});await p.waitForTimeout(1500);
 await p.click('[data-h=start]');for(const _ of [1,2,3])await p.click('[data-act=next]');await p.waitForTimeout(1500);
 await p.click('[data-act=skipall]');await p.waitForTimeout(800);
 const fails=await p.evaluate(()=>{const out=[],f=findIn(),num=t=>+String(t).replace(/[^\d–-]/g,"").replace("–","-");
   const bs=Object.keys(D.names).filter(b=>pLatest(b,f.type)!=null).slice(0,160);let n=0;
   for(const b of bs){const x=findOne(b,f);if(!x||!x.rentY)continue;n++;
     // 1) the tax difference is shared: owning minus renting must not depend on it
     const gap=x.total-x.rentTot,gap0=x.cash-x.rentY;if(Math.abs(gap-gap0)>1e-6)out.push(b+" tax does not cancel: "+gap+" vs "+gap0);
     // 2) breakdown rows add up to the shown total, and match the card
     selected=b;render();const rc=document.querySelectorAll('#sheet .rcpt .rcptl');if(!rc.length){out.push(b+" no breakdown");continue}
     const v=[...rc].map(e=>num(e.querySelector('.rcptv').textContent));
     const own=v[0]+v[1]+v[2];if(own!==v[3])out.push(b+" rows "+v.slice(0,3)+" sum "+own+" ≠ total "+v[3]);
     if(v[3]+v[4]!==v[5])out.push(b+" cash out "+v[5]+" ≠ "+v[3]+"+"+v[4]);
     if(v.length>=9&&v[6]+v[7]!==v[8])out.push(b+" rent rows don't add up");
     const card=num(document.querySelector('#sheet .dbig b').textContent);if(card!==v[3])out.push(b+" card "+card+" ≠ breakdown "+v[3]);
     const rentCard=(document.querySelector('#sheet .dbig').innerText.match(/about CHF ([\d'’]+)/)||[])[1];
     if(v.length>=9&&rentCard&&num(rentCard)!==v[8])out.push(b+" card rent "+rentCard+" ≠ breakdown "+v[8])}
   return {n,out}});
 console.log('cost check: municipalities',fails.n,'failures',fails.out.length);fails.out.slice(0,20).forEach(x=>console.log('  FAIL',x));
 console.log('  errors',JSON.stringify(errs));await b.close();process.exit(fails.out.length||errs.length?1:0)})();
