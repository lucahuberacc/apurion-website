"use strict";
/* Favoriten-Vergleich als Rangliste und Netz (Luca 28.12.2026, wie bei Wahlhilfen): welche Gemeinde passt am besten?
   Jede Achse = Lage unter allen Gemeinden im Kanton, 0 bis 100, 100 = am besten für diese Person (gleiche Grundlage wie die Tabelle: pctl, crits).
   Fehlt ein Wert, bleibt die Achse leer. Fehlt ein gewichteter Wert (ohne Gewichte: eine gezeigte Achse), gibt es keine Prozentzahl und keinen Sieger, nur «Daten unvollständig».
   fit() ist die einzige Rangberechnung, auch für die Liste («Passt am besten», compute in index.html). Benutzt S, T, esc, pctl, crits und Reisezeiten aus index.html. */
window.Netz=(()=>{
/* Achsen: [Schlüssel, Beschriftung, Art für pctl, Gewicht aus S.q.w, Stärke im besten Drittel]. Lange Wörter oben oder unten, dort ist Platz. */
const AX={rent:["Miete","rent","price","tiefe Miete"],price:["Preis","price","price","tiefer Preis"],tax:["Steuern","tax","tax","tiefe Steuern"],pt:["ÖV|Netz","time","time","kurze Reisezeit"],car:["Auto","time","time","kurze Reisezeit"],
  ph:["Verbindungen","ph","ph","viele Verbindungen"],value:["Wachstum","growth","growth","starkes Wachstum"],growth:["Wachstum","growth","growth","starkes Wachstum"],ry:["Mietrendite","ry","ry","hohe Mietrendite"],mat:["Matura|Netz","mat","mat","viele Maturaabschlüsse"]};
const SETS={rent:["rent","tax","pt","ph","car"],buy:["value","price","tax","ph","pt","car"],inv:["ry","growth","price","pt","car","tax"]};
const who=()=>S.q&&S.q.path==="inv"?"inv":isRent(S.q)?"rent":"buy",MAX=5,START=3;
/* Ziel der Reisezeit wie in der Suche: ein Ort, oder zwei Orte mit dem Mittel beider Zeiten; solange Zeiten fehlen, Zürich HB */
const mode=k=>{if(k!=="pt"&&k!=="car")return"pt";const q=Object.assign({},qZ(),{mode:k}),b=qm2(q);return qm(q)+(b?"+"+b:"")},goals=()=>mode("pt").split("+").map(m=>{const k=mdest(m);return k==="nc"?T("die nächste Stadt"):dName(k)}).join(" + ");
/* besser wenn tief oder hoch, wie in crits */
const DIR={rent:"lo",price:"lo",tax:"lo",time:"lo",ph:"hi",growth:"hi",ry:"hi",mat:"hi"};
/* Wert 0..100 oder null. Die Zielgemeinde selbst hat 0 Minuten Weg, also den besten Wert (wie in der Liste). */
function val(b,k,t){const kind=AX[k][1],m=mode(k);if(kind==="time"&&!m.includes("+")&&atDest(b,m))return 100;const r=pctl(kind,b,t,m);if(!r||r.p==null)return null;
  return 100*(DIR[kind]==="lo"?1-r.p:r.p)}
/* Gewicht: ohne Angaben (null) zählt jede Achse gleich viel; sonst nach S.q.w, ausgeschaltete bleiben aus. Reisezeit zählt mit dem gewählten Verkehrsmittel, nicht doppelt. */
function weights(ks){const q=S.q||{},w=q.w&&typeof q.w==="object"?q.w:Array.isArray(q.pri)?Object.fromEntries(q.pri.map(k=>[k,1])):null;if(!w)return null;
  const o=Object.fromEntries(ks.map(k=>{const v=(k==="pt"||k==="car")&&k!==(S.q.mode==="car"?"car":"pt")?0:+w[AX[k][2]];return[k,v>0&&v<=3?v:0]}));return ks.some(k=>o[k])?o:null}
/* Bis zu zwei Stärken: nur gewichtete Achsen im besten Drittel, Weg nur einmal */
function strong(v,w,ks){const o=[];let way=0;for(const k of ks.filter(k=>w[k]&&v[k]>200/3).sort((a,b)=>w[b]*v[b]-w[a]*v[a])){if(AX[k][1]==="time"&&way++)continue;o.push(k);if(o.length===2)break}return o}
/* Gemeinsame Rangfolge für Liste und Favoriten: gewichteter Durchschnitt der Lage im Kanton, vollständige Gemeinden zuerst, bei Gleichstand nach Name.
   p = Durchschnitt der vorhandenen Werte (nur Reihenfolge), s = Prozentzahl oder null, miss = gewichtete Achsen ohne Wert. wo = nur gewichtete Achsen rechnen. */
function fit(bs,t,wo){/* Schulen nur als Achse, wenn gewichtet */const all=SETS[who()].filter(k=>!(AG()&&k==="ry"))/* Aargau: Mietrendite ohne Wertung */.concat(schW(S.q)),u=weights(all),w=u||Object.fromEntries(all.map(k=>[k,1])),ks=wo?all.filter(k=>w[k]):all;
  const R=bs.map(b=>{const v=Object.fromEntries(ks.map(k=>[k,val(b,k,t)])),miss=u?ks.filter(k=>w[k]&&v[k]==null):[];let s=0,g=0;for(const k of ks)if(v[k]!=null){s+=w[k]*v[k];g+=w[k]}
    const p=g?Math.round(s/g*1e9)/1e9:null;return{b,v,p,s:miss.length?null:p,miss}});
  return{ks,w,u:!!u,R:R.sort((a,b)=>(b.s!=null)-(a.s!=null)||(b.p??-1)-(a.p??-1)||DATA.m[a.b].n.localeCompare(DATA.m[b.b].n,"de"))}}
/* Favoriten: Achse ohne einen einzigen Wert wird nicht gezeichnet; ist sie gewichtet, steht sie in lost.
   Ohne Gewichte zählt jede gezeigte Achse: Fehlt eine, gibt es keine Prozentzahl und keinen Sieger, und die Gemeinde steht hinter den vollständigen (28.12.2026). */
function rank(bs,t){const o=fit(bs,t),ks=o.ks.filter(k=>o.R.some(r=>r.v[k]!=null)),lost=o.ks.filter(k=>!ks.includes(k)&&o.R.length&&o.R.every(r=>r.miss.includes(k)));
  for(const r of o.R){r.why=strong(r.v,o.w,ks);r.no=ks.filter(k=>r.v[k]==null);if(!o.u&&r.no.length){r.miss=r.no;r.s=null}}
  return{ks,w:o.w,R:o.R.filter(r=>r.s!=null).concat(o.R.filter(r=>r.s==null)),lost}}
const LOST={rent:"Mietdaten fehlen",price:"Preisdaten fehlen",tax:"Steuerdaten fehlen",pt:"Reisezeiten fehlen",car:"Reisezeiten fehlen",value:"Wachstum fehlt",growth:"Wachstum fehlt",ry:"Mietrendite fehlt",mat:"Maturaabschluss: Angabe fehlt"};
/* Zeichnung */
const W=360,H=308,CX=180,CY=154,RD=100,DASH=["","7 4","2 4","11 3 2 3","16 5"];
const pt=(i,n,v)=>{const a=2*Math.PI*i/n;return[CX+Math.sin(a)*RD*v/100,CY-Math.cos(a)*RD*v/100]},xy=p=>p.map(z=>z.toFixed(1)).join(",");
const mark=(s,x,y,r=4.5)=>{const c="class='nzm' ",X=x.toFixed(1),Y=y.toFixed(1),p=a=>"<path "+c+"d='M"+a.map(([i,j])=>(x+i*r).toFixed(1)+","+(y+j*r).toFixed(1)).join("L")+"Z'";
  return s===0?"<circle "+c+"cx='"+X+"' cy='"+Y+"' r='"+r+"'":s===1?p([[-.9,-.9],[.9,-.9],[.9,.9],[-.9,.9]]):s===2?p([[0,-1.2],[1.15,.9],[-1.15,.9]]):s===3?p([[0,-1.3],[1.3,0],[0,1.3],[-1.3,0]]):p([[-.45,-1.2],[.45,-1.2],[.45,-.45],[1.2,-.45],[1.2,.45],[.45,.45],[.45,1.2],[-.45,1.2],[-.45,.45],[-1.2,.45],[-1.2,-.45],[-.45,-.45]])};
const name=b=>esc(DATA.m[b].n),txt=(k,v)=>T(AX[k][0])+" "+(v==null?T("Keine Daten"):Math.round(v));
function draw(o,on){const{ks,R}=o,n=ks.length,L=on.map(b=>R.find(r=>r.b===b));let h="";
  for(const v of [25,50,75,100])h+="<polygon class='nzg' points='"+ks.map((_,i)=>xy(pt(i,n,v))).join(" ")+"'/>";
  ks.forEach((k,i)=>{const e=pt(i,n,100),s=Math.sin(2*Math.PI*i/n),c=-Math.cos(2*Math.PI*i/n),side=Math.abs(s)>.8;
    h+="<line class='nzg' x1='"+CX+"' y1='"+CY+"' x2='"+e[0].toFixed(1)+"' y2='"+e[1].toFixed(1)+"'/><text class='nzt' x='"+(e[0]+(side?Math.sign(s)*8:0)).toFixed(1)+"' y='"+(e[1]+(side?5:c<0?-10:22)).toFixed(1)+"' text-anchor='"+(side?s>0?"start":"end":"middle")+"'>"+T(AX[k][0])+"</text>"});
  for(const r of L){const P=ks.map((k,i)=>r.v[k]==null?null:pt(i,n,r.v[k])),full=P.every(Boolean),s=SL[r.b];let f="",l="";
    /* Lücke: nur zwischen benachbarten Achsen mit Wert verbinden, nichts überbrücken */
    if(full){f="M"+P.map(xy).join("L")+"Z";l=f}else P.forEach((p,i)=>{const q=P[(i+1)%n];if(p&&q){f+="M"+CX+","+CY+"L"+xy(p)+"L"+xy(q)+"Z";l+="M"+xy(p)+"L"+xy(q)}});
    h+="<g class='nzs s"+s+"' data-b='"+r.b+"'>"+(f?"<path class='nzf' d='"+f+"'/><path class='nzl' stroke-dasharray='"+DASH[s]+"' d='"+l+"'/>":"")+P.map((p,i)=>p?mark(s,p[0],p[1])+"><title>"+name(r.b)+", "+txt(ks[i],r.v[ks[i]])+"</title></"+(s?"path":"circle")+">":"").join("")+"</g>"}
  return "<svg class='nz' viewBox='0 0 "+W+" "+H+"' role='img' aria-label='"+T("Netz")+": "+L.map(r=>name(r.b)+" – "+ks.map(k=>txt(k,r.v[k])).join(", ")).join("; ")+"'>"+h+"</svg>"}
/* Auswahl: zu Beginn und nach neuer Gewichtung die drei Besten, höchstens fünf. Jede Gemeinde behält ihre Farbe und Linie, solange sie gezeigt wird. */
let ON=[],SL={},KEY=null,LAST=null;
const put=b=>{if(ON.includes(b)||ON.length>=MAX)return;const u=ON.map(x=>SL[x]);if(SL[b]==null||u.includes(SL[b]))SL[b]=[0,1,2,3,4].find(i=>!u.includes(i));ON.push(b)};
function pick(o){const ids=o.R.map(r=>r.b),k=who()+JSON.stringify(o.w);if(!KEY||KEY.k!==k||ids.some(b=>!KEY.ids.includes(b))){ON=[];SL={};ids.slice(0,START).forEach(put)}else ON=ON.filter(b=>ids.includes(b));KEY={k,ids}}
const chips=o=>"<div class='nzc' role='group' aria-label='"+T("Gemeinden im Netz")+"'>"+o.R.map(({b})=>{const on=ON.includes(b),s=SL[b];
  return "<button type='button' data-nz='"+b+"' aria-pressed='"+on+"'"+(!on&&ON.length>=MAX?" disabled":"")+"><svg class='nzk"+(on?" nzs s"+s:"")+"' viewBox='0 0 34 14' aria-hidden='true'>"+(on?"<path class='nzl' stroke-dasharray='"+DASH[s]+"' d='M1,7H33'/>"+mark(s,17,7)+"/>":"<path class='nzo' d='M1,7H33'/>")+"</svg><span>"+name(b)+"</span></button>"}).join("")+"</div>";
const chart=()=>LAST.ks.length<3?"":draw(LAST,ON)+"<p class='nzax'>"+T("Aussen = besser")+"</p>"+chips(LAST);
function view(bs,t){boot();const o=LAST=rank(bs,t);if(!o.ks.length&&!o.lost.length)return "";pick(o);const top=Math.round(o.R[0].s);
  const row=(r,i)=>{const best=o.R.length>1&&r.s!=null&&Math.round(r.s)===top,pl=r.s==null?"–":1+o.R.filter(x=>x.s!=null&&Math.round(x.s)>Math.round(r.s)).length;
    return "<li"+(best?" class='best'":"")+"><button type='button' data-nzgo='"+r.b+"'><i>"+pl+"</i><span><b>"+name(r.b)+"</b>"+(best?"<em>"+T("Passt am besten")+"</em>":r.miss.some(k=>!o.lost.includes(k))?"<em class='nd'>"+T("Daten unvollständig")+"</em>":"")+"<small>"+(r.why.length?r.why.map(k=>T(AX[k][3])).join(" · "):r.s==null?"":T(Object.values(o.w).every(Boolean)?"Keine Achse im besten Drittel":"Keine gewichtete Achse im besten Drittel"))+"</small>"+(r.no.length?"<small class='nzno'>"+T("Keine Daten")+": "+r.no.map(k=>T(AX[k][0])).join(", ")+"</small>":"")+"</span><strong>"+(r.s==null?"–":Math.round(r.s)+" %")+"</strong></button></li>"};
  const on=o.ks.filter(k=>o.w[k]),one=o.ks.length>1&&on.length===1?on[0]:null;/* sonst liest sich «95 %» wie eine Gesamtnote */
  return "<section class='card nzw'><h3>"+T("Passt zu dir")+"</h3><p class='nzsub'>"+(one?T("Zählt nur: {0}",T(AX[one][0])):T("100 % = Bestwert im Kanton"))+"</p>"+(o.lost.length?"<p class='nzls'>"+o.lost.map(k=>T(LOST[k])).join(" · ")+"</p>":"")+"<ol class='nzr'>"+o.R.map(row).join("")+"</ol><div id='nzb'>"+chart()+"</div></section>"}
function click(e){const x=e.target.closest&&e.target.closest("[data-nz],[data-nzgo]");if(!x)return;if(x.dataset.nzgo)return go("gemeinde/"+x.dataset.nzgo);
  const b=x.dataset.nz;if(ON.includes(b))ON=ON.filter(z=>z!==b);else put(b);$("nzb").innerHTML=chart();const f=$("nzb").querySelector("[data-nz='"+b+"']");if(f)f.focus({preventScroll:true})}
/* Erklärungen: nur unter «Info» */
const info=()=>[T("So entsteht die Prozentzahl: Jede Gemeinde erhält pro Thema 0 bis 100 Punkte, verglichen mit allen Gemeinden im Kanton. «Wenig» zählt einfach, «Mittel» doppelt, «Sehr» dreifach. Daraus wird der Durchschnitt. Ohne Gewichtung zählt jede Achse gleich viel."),T("Netz: Lage unter allen Gemeinden im Kanton, 0 = am schwächsten, 100 = am besten. Die Fläche ist keine Gesamtnote. Ohne Daten bleibt die Achse leer."),
  T("Fehlt ein gewichteter Wert, gibt es keine Prozentzahl: Die Gemeinde steht hinter den vollständigen."),T("Die genannten Stärken liegen im besten Drittel des Kantons."),T("Reisezeit nach {0}. Gewichtet zählt nur das gewählte Verkehrsmittel. Verbindungen: ÖV pro Stunde nach "+(AG()?"{1}":"Zürich HB")+", 7–8 Uhr.",goals(),T("die nächste Stadt")).replace(/nach die nächste/g,"in die nächste").replace(/fino a la /g,"fino alla ")];
/* Preis gegenüber der Modellschätzung (value_model.py): v.a = bezahlter Preis im Mittel, v.e = Modell, v.s = Unterschied deutlich */
const mod=(b,t)=>{const v=DATA.m[b].v&&DATA.m[b].v[t];return v&&v.e>0&&v.a>0?v:null};
const say=(v,A)=>{const d=Math.round(100*Math.abs(v.a/v.e-1));return !v.s||!d?T(A[1]):T(v.a<v.e?A[0]:A[2],d)};
const modInfo=t=>T("Modellschätzung: typischer Preis für Steuerfuss und Lage, Daten {0}. Seesicht, Grösse und Qualität kennt das Modell nicht. «Nicht eindeutig» heisst: Der Unterschied kann Zufall sein. Keine Kaufempfehlung.",esc(((DATA.meta.vm||{})[t]||{}).years||""));
/* Favoriten-Tabelle: derselbe Modellwert wie auf der Gemeindeseite (worth in index.html, data/forecast.json; Luca 02.01.2027). Die Zeile erscheint erst mit den Daten, ohne einen Wert gar nicht. */
const modRow=()=>isRent(S.q)||AG()?"":"<tr class='nzmr' hidden></tr>";
const modFill=(bs,t)=>{const r=document.querySelector(".nzmr");if(r)fcLoad().then(d=>{if(!r.isConnected)return;const W=bs.map(b=>worth(d,b,t));if(!W.some(Boolean))return;
  r.innerHTML="<th scope='row'>"+T("Preis zum Modellwert")+"</th>"+W.map(w=>"<td class='"+(!w||!w.sgn?"":w.sgn<0?"t1":"t3")+"'>"+(!w?"–":w.sgn?T(w.sgn<0?"{0} % unter":"{0} % über",Math.round(Math.abs(w.own)*100)):T("nahe"))+"</td>").join("");
  r.hidden=false;const i=$("modi");if(i)i.hidden=false})};
const modLine=(b,t)=>{const v=!isRent(S.q)&&mod(b,t);return v?(boot(),"<details class='sinf nzml'><summary>"+T("Preis")+": <b>"+say(v,["{0} % unter der Modellschätzung","kein klarer Unterschied zur Modellschätzung","{0} % über der Modellschätzung"])+"</b></summary><p>"+modInfo(t)+"</p></details>"):""};
const CSS=`:root{--nz0:#0066CC;--nz1:#8D6B07;--nz2:#DA6CA3;--nz3:#6B0606;--nz4:#1E1E76}html.dark{--nz0:#2997FF;--nz1:#D09F0B;--nz2:#EAB6FB;--nz3:#D00B9F;--nz4:#5E9626}
.nzw{padding:16px 14px}.nzw h3{margin:0 0 10px;font-size:1.1rem}.nzsub{margin:-6px 0 10px;font-size:.9rem;color:var(--muted)}.nzr{list-style:none;margin:0;padding:0;display:grid;grid-auto-rows:1fr;gap:8px}.nzr li{display:flex}
.nzr button{flex:1;min-width:0;display:grid;grid-template-columns:20px 1fr auto;gap:10px;align-items:center;text-align:left;border:1.5px solid var(--line);border-radius:14px;background:none;padding:9px 12px;min-height:60px;cursor:pointer}
.nzr .best button{border-color:var(--accent);background:var(--accent2)}.nzr i{font-style:normal;color:var(--muted);font-weight:600}.nzr button>span{min-width:0;overflow-wrap:anywhere}.nzr b{margin-right:8px}.nzr em{font-style:normal;font-size:.76rem;font-weight:650;color:var(--accent);white-space:nowrap}.nzr em.nd{color:var(--muted)}.nzls{margin:0 0 10px;color:var(--muted);font-weight:600}.nzr small{display:block;color:var(--muted);font-size:.8rem;line-height:1.35}.nzr strong{font-size:1.15rem;white-space:nowrap}
.nz{display:block;width:100%;max-width:460px;margin:14px auto 0;height:auto}.nzg{fill:none;stroke:color-mix(in srgb,var(--muted) 38%,transparent);stroke-width:1}.nzt{font-size:14.5px;fill:var(--ink)}@media(max-width:360px){.nzw .nz{width:calc(100% + 24px);margin-left:-12px;margin-right:-12px}.nzt{font-size:15px}}.nzax{margin:2px 0 12px;text-align:center;font-size:.8rem;color:var(--muted)}
.nzf{fill:var(--c);fill-opacity:.06}.nzl{fill:none;stroke:var(--c);stroke-width:2.4;stroke-linejoin:round}.nzm{fill:var(--c);stroke:var(--card);stroke-width:1.2}.nzo{stroke:var(--muted);stroke-width:1.5;opacity:.5}
.s0{--c:var(--nz0)}.s1{--c:var(--nz1)}.s2{--c:var(--nz2)}.s3{--c:var(--nz3)}.s4{--c:var(--nz4)}
.nzc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:1fr;gap:8px}.nzc button{display:flex;align-items:center;gap:8px;min-height:48px;min-width:0;border:1.5px solid var(--line);border-radius:14px;background:var(--card);padding:6px 10px;text-align:left;font-size:.88rem;font-weight:500;line-height:1.2;cursor:pointer}
.nzc button[aria-pressed=true]{border-color:var(--accent);background:var(--accent2)}.nzc button[aria-pressed=false]{color:var(--muted)}.nzc button:disabled{opacity:.45;cursor:default}.nzc span{min-width:0;overflow-wrap:anywhere;hyphens:auto}.nzk{flex:none;width:34px;height:14px}
@media(max-width:360px){.nzc button{padding:6px 7px;gap:6px}.nzk{width:28px}}
.nzr button:focus-visible,.nzc button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.nzml{margin:0 0 6px}.nzml b{color:var(--ink);font-weight:600}`;
function boot(){if(boot.on)return;boot.on=1;const s=document.createElement("style");s.textContent=CSS;document.head.appendChild(s);document.addEventListener("click",click)}
/* Achse → Kriterium in S.q.pri */
const crit=k=>AX[k][2];
return{view,info,modRow,modFill,modLine,rank,fit,val,crit}})();
