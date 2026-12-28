// «Was ist dir wichtig?» sortiert nur und blendet nichts aus; die Prozentzahl der Favoriten ist der gewichtete Durchschnitt (Luca 28.12.2026).
// Aufruf: PW=… CHROME=… URL=http://localhost:8765/ [OUT=/tmp/bilder] node uat/index_gewichte_check.js
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/',OUT=process.env.OUT;
let n=0,f=0;const ok=(c,t)=>{n++;if(!c){f++;console.log('FAIL '+t)}};
const W={de:['Sortiert die Liste. Blendet nichts aus.','100 % = Bestwert im Kanton'],en:['Sorts the list. Hides nothing.','100% = best in the canton'],fr:['Trie la liste. Ne masque rien.','100 % = meilleur du canton'],it:['Ordina la lista. Non nasconde niente.','100 % = migliore del cantone'],es:['Ordena la lista. No oculta nada.','100 % = mejor del cantón']};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
 for(const l of Object.keys(W))for(const w of [320,390]){const c=await b.newContext({viewport:{width:w,height:844},locale:l+'-CH',reducedMotion:'reduce'}),p=await c.newPage(),err=[],t=l+' '+w+' ';p.on('pageerror',e=>err.push(e.message));
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());await c.addInitScript(x=>localStorage.setItem('apurion.lang',x),l);await p.goto(URL);await p.waitForSelector('#intro .kin');
  await p.evaluate(()=>{S.q=Object.assign({},DEF,{path:'live',focus:'afford',eq:3000000,inc:2000000,pri:['price','tax','time','growth'],w:{price:2,tax:2,time:3,growth:2}});save();location.hash='suche'});await p.waitForSelector('.kgw input');
  const g=await p.evaluate(()=>{const e=document.querySelector('.kgw .kwsub'),r=e.getBoundingClientRect(),h=document.querySelector('.kgw h2').getBoundingClientRect(),d=document.querySelector('.kgw>div').getBoundingClientRect();return{t:e.textContent,frei:h.bottom<=r.top+1&&r.bottom<=d.top+1,breit:document.documentElement.scrollWidth<=innerWidth+1}});
  ok(g.t===W[l][0]&&g.frei&&g.breit,t+'Gewichte '+JSON.stringify(g));if(OUT)await(await p.$('.kgw')).screenshot({path:`${OUT}/gewichte-${l}-${w}.png`});
  // jede Gewichtung zeigt dieselben Gemeinden, nur anders sortiert
  const L=await p.evaluate(()=>[[2,2,3,2],[3,1,1,1],[1,3,0,0],[0,0,3,3]].map(x=>{const K=['price','tax','time','growth'];S.q.pri=K.filter((_,i)=>x[i]);S.q.w=Object.fromEntries(K.map((k,i)=>[k,x[i]]));S.sort=qSort(S.q);return compute().ok.map(z=>z.b)}));
  ok(L[0].length>20&&L.every(x=>x.slice().sort().join()===L[0].slice().sort().join()),t+'gleiche Gemeinden '+L.map(x=>x.length));ok(new Set(L.map(x=>x.join())).size===L.length,t+'andere Reihenfolge');
  // Prozentzahl von Hand: Summe Punkte × Gewicht ÷ Summe Gewichte
  const F=await p.evaluate(()=>{const P={price:2,tax:2,time:3,growth:2};S.q.pri=Object.keys(P);S.q.w=P;S.saved=['Regensdorf','Embrach','Zell','Rüti','Glattfelden'].map(n=>Object.keys(DATA.m).find(b=>DATA.m[b].n.startsWith(n)));save();location.hash='favoriten';vFav();const v=(b,k)=>Netz.val(b,k,'etw');
   return{s:[...document.querySelectorAll('.nzr li')].map(e=>{const x=e.querySelector('button').dataset.nzgo;return[parseInt(e.querySelector('strong').textContent),Math.round((2*v(x,'price')+2*v(x,'tax')+3*v(x,'pt')+2*v(x,'value'))/9)]}),t:document.querySelector('.nzsub').textContent,i:document.querySelector('#view').textContent,breit:document.documentElement.scrollWidth<=innerWidth+1}});
  ok(F.s.length===5&&F.s.every(([a,z])=>a===z),t+'Prozentzahl '+JSON.stringify(F.s));ok(F.t===W[l][1]&&F.breit,t+'Favoriten '+F.t);ok(/0 .{1,4} ?100/.test(F.i)&&(l==='de'||!/So entsteht/.test(F.i)),t+'Info übersetzt');
  if(OUT)await p.screenshot({path:`${OUT}/favoriten-${l}-${w}.png`});ok(!err.length,t+err[0]);await c.close()}
 await b.close();console.log(`${n-f}/${n}`);process.exit(f?1:0)})();
