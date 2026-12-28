// Kein Treffer, fehlende Daten und lange Werte (Nutzertest 28.12.2026): Mieter sehen nie Kaufpreise, jeder Vorschlag trifft wirklich, nichts abgeschnitten.
// URL=http://localhost:8765/ node uat/kaufen_leer_check.js   (optional PW, CHROME)
const {chromium}=require(process.env.PW||'playwright');const URL=process.env.URL||'http://localhost:8765/';
let n=0,bad=0;const ok=(c,m)=>{n++;if(!c){bad++;console.log('FAIL '+m)}};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
const open=async(z,l='de',w=390)=>{const c=await b.newContext({viewport:{width:w,height:844},locale:'de-CH',reducedMotion:'reduce'});
  await c.addInitScript(([l,z])=>{try{localStorage.setItem('apurion.lang',l);if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('apurion.buy',JSON.stringify(z))}}catch(e){}},[l,z]);
  await c.route('**/*',r=>r.request().url().startsWith(URL)?r.continue():r.abort());const p=await c.newPage();p.setDefaultTimeout(6000);p.er=[];p.on('pageerror',e=>p.er.push(e.message));await p.goto(URL+'#filter');await p.waitForSelector('#show');await p.waitForTimeout(200);return p};
const end=async(p,t)=>{ok(!p.er.length,t+' Fehler '+p.er);await p.context().close()};
const BUY={goal:'buy',use:'own'},LOCK={de:'Filter lockern',en:'Loosen filters',fr:'Assouplir les filtres',it:'Allentare i filtri',es:'Relajar los filtros'};
try{
for(const l of Object.keys(LOCK))for(const [t,z] of [['Miete 1000',{goal:'rent',rmax:1000}],['Miete 0',{goal:'rent',rmax:0}],['Haus',{...BUY,type:'efh',eq:150000,inc:180000}],['kein Erspartes',{...BUY,eq:0,inc:200000}],['kein Einkommen',{...BUY,eq:300000,inc:0}],['nichts',{...BUY,eq:0,inc:0}],['Vermieten',{goal:'buy',use:'inv',eq:50000,inc:60000}],['10 Min.',{...BUY,type:'efh',eq:150000,inc:180000,max:10,tax:80}]]){
  const p=await open(z,l,320),s=l+' '+t;ok((await p.innerText('#show')).trim()===LOCK[l],s+': Taste '+await p.innerText('#show'));await p.click('#show');await p.waitForSelector('#lres .empty');
  const x=(await p.innerText('#lres .empty')).replace(/[’'\s]/g,'');ok(!/CHF0k|CHF0(?!\d)|undefined|NaN/.test(x),s+': '+x.slice(0,200));if(z.goal==='rent')ok(!/CHF1M|\dk/.test(x)&&(z.rmax?/CHF1000/.test(x):true),s+': Miete statt Kaufpreis '+x.slice(0,160));
  const A=await p.$$eval('.alt',e=>e.map(x=>[+x.dataset.i,+(x.querySelector('b').textContent.match(/\d+/)||[0])[0]]));ok(A.length>0,s+': keine Sackgasse');if(t!=='nichts')ok(A.every(a=>a[0]>=0&&a[1]>0),s+': Vorschläge treffen '+A);
  if(t==='Haus')ok(await p.evaluate(()=>[...document.querySelectorAll('.alt')].some(x=>x.textContent.startsWith(T('Wohnung statt Haus')))),s+': Wohnung vorgeschlagen');
  ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),s+': ragt heraus');
  if(l==='de')for(const [i,c] of A){const q=await open(z,l,320);await q.click('#show');await q.waitForSelector('.alt');await q.click(`.alt[data-i="${i}"]`);await q.waitForTimeout(150);
    if(i<0)ok(await q.evaluate(()=>location.hash)==='#filter',s+': zurück zum Filter');else{ok((await q.$$('#lres .kg')).length===c,s+`: Vorschlag ${i} zeigt ${c}`);await q.click('#chg');await q.waitForSelector('#show');ok(+(await q.innerText('#show')).replace(/\D/g,'')===c,s+': Filter übernimmt Vorschlag '+i+' '+await q.innerText('#show'))}await end(q,s)}
  await end(p,s)}
/* gewählter Ort ohne Daten: kurzer Grund auf Filter und Liste; mit Daten kein Hinweis */
{const p=await open({goal:'rent',near:{b:'180',l:'Weisslingen'},km:20});ok(await p.innerText('.kzn')==='Weisslingen: keine Mietdaten','Filter nennt fehlende Miete');await p.click('#show');await p.waitForSelector('#lres .kg');ok(await p.innerText('.kzn')==='Weisslingen: keine Mietdaten','Liste nennt fehlende Miete');await end(p,'Ort ohne Miete');
 const q=await open({goal:'rent',near:{b:'230',l:'Winterthur'}});ok(!(await q.$('.kzn')),'mit Miete kein Hinweis');ok(/Wo suchen\?/.test(await q.innerText('.kpl'))&&/Reisezeit zu/.test(await q.innerText('#kst')),'zwei Ortsfelder klar benannt');await end(q,'Ort mit Miete')}
/* lange Werte */
for(const l of Object.keys(LOCK))for(const w of [320,360,390,430]){const s=l+' '+w,p=await open({...BUY,eq:99999999,inc:99999999,d2:{dest:'win',dn:'',da:''},max:75,near:{b:'118',l:'8620 Wetzikon (ZH)'},km:20},l,w);
  const cut=()=>p.evaluate(()=>{const R=document.createRange(),o=[];document.querySelectorAll('.kgw span').forEach(e=>{R.selectNodeContents(e);if(R.getBoundingClientRect().width>e.getBoundingClientRect().width-3)o.push(e.textContent)});document.querySelectorAll('.ksl label input,.kzf,.kmix b').forEach(e=>{if(e.scrollWidth>e.clientWidth+1&&e.clientWidth)o.push(e.value||e.textContent)});
    const f=document.querySelector('#sbar p');if(f){const[a,b]=[...f.children].map(e=>{R.selectNodeContents(e);return R.getBoundingClientRect()});if(a.right>b.left&&a.bottom>b.top+2)o.push('Preisrahmen');if(b.right>innerWidth)o.push('Betrag')}if(document.documentElement.scrollWidth>innerWidth)o.push('breit');return o});
  let x=await cut();ok(!x.length,s+' Filter '+x);for(const v of ['0','1','2','3'])for(const k of ['price','tax','time'])await p.check(`[name=kw-${k}][value="${v}"]`,{force:true}).catch(()=>{}),x=x.concat(v==='2'||v==='3'?await cut():[]);ok(!x.length,s+' Gewichte '+x);
  await p.click('#show');await p.waitForSelector('.kzf');x=await cut();ok(!x.length&&await p.$eval('.kzf',e=>getComputedStyle(e).textOverflow!=='ellipsis'),s+' Zusammenfassung '+x);await p.click('#chg');await p.click('[data-do="use:inv"]');for(const e of ['400000','19999999']){await p.fill('.ksl[data-g=eq] label input',e);x=await cut();ok(!x.length,s+' Vermieten '+e+' '+x)}await end(p,s)}
}catch(e){ok(false,'Abbruch '+e.message.slice(0,300))}
console.log(n-bad+'/'+n);await b.close();process.exit(bad?1:0)})();
