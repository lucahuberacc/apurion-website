/* Feedback-Modus (Luca 02.01.2027): auf eine Stelle tippen, Notiz dazu, alles als Text kopieren und in den Projekt-Chat einfügen.
   Nur aktiv nach apurion.com/?feedback=1 oder sieben Mal Tippen auf den Seitenfuss; Besucher laden diese Datei nicht.
   Kein Server: die Notizen liegen nur in localStorage «apurion.feedback.notes», bis man sie löscht. Alle Texte laufen über textContent. */
"use strict";
(function(){
if(window.apurionFeedback)return;window.apurionFeedback=1;
const KEY="apurion.feedback.notes",ON="apurion.feedback",MAX=30;
const DE={Feedback:"Feedback","Tap the part you mean":"Tippe auf die Stelle, die du meinst",Cancel:"Abbrechen","What should change? (optional)":"Was soll anders sein? (freiwillig)",
 "Select larger area":"Grösserer Bereich",Save:"Speichern","Add a spot":"Stelle hinzufügen","Copy all":"Alles kopieren","Copied. Now paste it into the project chat.":"Kopiert. Jetzt im Projekt-Chat einfügen.",
 "Copying was blocked. Select the text below and copy it.":"Kopieren war gesperrt. Markiere den Text unten und kopiere ihn.","What gets copied":"Was kopiert wird","Delete all":"Alle löschen",Delete:"Löschen",Close:"Schliessen",
 "Turn feedback off":"Feedback ausschalten","No notes yet.":"Noch keine Notizen.","(no text)":"(ohne Text)"};
const t=s=>document.documentElement.lang.startsWith("de")?DE[s]||s:s;
const clean=(s,n)=>{s=String(s||"").replace(/\s+/g," ").trim();return s.length>n?s.slice(0,n-1)+"…":s};
const read=()=>{try{const a=JSON.parse(localStorage.getItem(KEY));return Array.isArray(a)?a.filter(x=>x&&typeof x.where==="string"&&typeof x.info==="string").map(x=>({where:x.where,info:x.info,note:typeof x.note==="string"?x.note:""})).slice(0,MAX):[]}catch(e){return[]}};
const write=a=>{try{localStorage.setItem(KEY,JSON.stringify(a))}catch(e){}};
let notes=read(),ver="";
if(window.caches)caches.keys().then(k=>{ver=k.filter(x=>/^apurion-v\d+$/.test(x)).join(", ")}).catch(()=>{});

/* ---- Stelle beschreiben ---- */
const HEAD="h1,h2,h3,h4",BLOCK="section,.card,.dblk,[role=dialog],#lsheet,header,nav,footer,main";
const shown=e=>e.getClientRects().length>0;
function block(el){let b=el.closest(BLOCK);while(b&&b.id!=="view"&&![...b.querySelectorAll(HEAD)].some(shown)){const p=b.parentElement&&b.parentElement.closest(BLOCK);if(!p)break;b=p}return b||document.body}
function title(b){const h=[...b.querySelectorAll(HEAD)].find(shown);return h?clean(h.innerText,70):""}
function path(el){const r=[];for(let e=el;e&&e!==document.body&&r.length<5;e=e.parentElement){const c=[...e.classList].slice(0,3).map(x=>"."+x).join("");r.unshift(e.tagName.toLowerCase()+(e.id?"#"+e.id:"")+c);if(e.id)break}return r.join(" > ")}
function label(el){return clean(el.innerText||el.getAttribute("aria-label")||el.getAttribute("alt")||(el.closest("[aria-label]")||el).getAttribute("aria-label"),160)}
function controls(b){const r=[];b.querySelectorAll("[aria-pressed=true],[aria-selected=true],[aria-checked=true],input:checked,input[type=range],input[type=number],select").forEach(e=>{if(r.length>=12||!shown(e))return;
  const n=clean(e.getAttribute("aria-label")||(e.labels&&e.labels[0]&&e.labels[0].innerText)||e.name||e.id,40);
  if(e.tagName==="SELECT")r.push(n+"="+clean(e.selectedOptions[0]&&e.selectedOptions[0].text,40));else if(e.type==="range"||e.type==="number")r.push(n+"="+(e.getAttribute("aria-valuetext")||e.value));else r.push(clean(e.innerText,40)||n)});return r.filter(Boolean).join("; ")}
/* Sucheinstellungen ohne eingetippte Adressen (dn, da) */
function search(){try{if(!S.q)return"";const o={};for(const[k,v]of Object.entries(S.q))if(v!=null&&v!==""&&k!=="dn"&&k!=="da")o[k]=k==="d2"?{dest:v.dest,max:v.max}:v;o.sort=S.sort;return JSON.stringify(o)}catch(e){return""}}
function describe(el){const b=block(el),h=title(b),l=label(el),doc=clean(document.title.split(/ [–|·] /)[0],60),d=document.documentElement;
  const where=[doc,h!==doc?h:"",l&&l!==h?"“"+clean(l,80)+"”":""].filter(Boolean).join(" › ");
  const info=[["Page",location.origin+location.pathname+location.hash],["Text",l],["Element",path(el)],["Selected nearby",controls(b)],["Search",search()],
    ["View",[d.lang,d.classList.contains("dark")?"dark":"light",innerWidth+"×"+innerHeight,ver,matchMedia("(display-mode: standalone)").matches||navigator.standalone?"home screen app":"browser"].filter(Boolean).join(", ")]].filter(x=>x[1]).map(x=>x[0]+": "+x[1]).join("\n");
  return{where,info}}
const text=()=>"Feedback apurion ("+notes.length+")\n\n"+notes.map((n,i)=>(i+1)+". "+n.where+"\nNote: "+(n.note||"–")+"\n"+n.info).join("\n\n");

/* ---- Oberfläche, im Shadow DOM: Stile der Seite und des Modus stören sich nicht ---- */
const host=document.createElement("div");host.id="apurion-feedback";const root=host.attachShadow({mode:"open"});
const mk=(tag,cls,txt,on)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;if(tag==="button")e.type="button";if(on)e.onclick=on;return e};
const st=mk("style");st.textContent=`:host{all:initial;position:relative;z-index:2147483000;font:16px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink,#1d1d1f)}
*{box-sizing:border-box}[hidden]{display:none!important}button,textarea{font:inherit;color:inherit}
button{min-height:44px;padding:0 16px;border:0;border-radius:12px;background:var(--field,#ededf0);font-weight:600;cursor:pointer}
button.p{background:var(--accf,#06c);color:#fff}button.l{background:none;color:var(--accent,#06c);padding:0;text-align:left}button:focus-visible,textarea:focus-visible,summary:focus-visible{outline:3px solid var(--accent,#06c);outline-offset:2px}
.fab{position:fixed;z-index:3;right:12px;bottom:calc(env(safe-area-inset-bottom) + var(--tbh,64px) + 84px);border-radius:22px;box-shadow:0 4px 16px #0004}
.lay{position:fixed;z-index:1;inset:0;cursor:crosshair;background:#0066cc14}.box{position:fixed;z-index:1;border:3px solid var(--accent,#06c);border-radius:10px;pointer-events:none}
.pan{position:fixed;z-index:4;top:calc(env(safe-area-inset-top) + 8px);left:8px;right:8px;max-width:544px;max-height:calc(100vh - 100px);margin:0 auto;overflow:auto;padding:14px 16px;border-radius:20px;background:var(--card,#fff);box-shadow:0 8px 32px #0005}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}.row.s{justify-content:space-between;margin:0}.w{font-weight:600;overflow-wrap:anywhere}.m{color:var(--muted,#6e6e73);font-size:15px;overflow-wrap:anywhere}
textarea{display:block;width:100%;min-height:76px;margin-top:10px;padding:10px 12px;border:1px solid var(--line,#e3e3e8);border-radius:12px;background:var(--bg,#f5f5f7);resize:vertical}
ol{list-style:none;margin:6px 0 0;padding:0}li{display:flex;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--line,#e3e3e8)}li div{flex:1;min-width:0}
summary{min-height:44px;line-height:44px;color:var(--accent,#06c);cursor:pointer}pre{margin:0;max-height:30vh;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;-webkit-user-select:text;user-select:text}`;
const fab=mk("button","fab p","",()=>notes.length?list():pick()),lay=mk("div","lay"),box=mk("div","box"),pan=mk("div","pan");
pan.setAttribute("role","dialog");pan.setAttribute("aria-label",t("Feedback"));lay.hidden=box.hidden=pan.hidden=true;root.append(st,lay,box,pan,fab);
/* Klicks im Modus erreichen die Seite nicht */
["click","pointerdown","mousedown","touchstart","keydown","input","change"].forEach(n=>host.addEventListener(n,e=>e.stopPropagation(),{passive:true}));
let cur=null;
const frame=()=>{if(!cur||!cur.isConnected){box.hidden=true;return}const r=cur.getBoundingClientRect();box.hidden=false;Object.assign(box.style,{left:r.left-4+"px",top:r.top-4+"px",width:r.width+8+"px",height:r.height+8+"px"})};
addEventListener("scroll",()=>{if(cur)frame()},{passive:true,capture:true});addEventListener("resize",()=>{if(cur)frame()});
function off(){cur=null;lay.hidden=box.hidden=pan.hidden=true;pan.replaceChildren();fab.hidden=false;fab.textContent=t("Feedback")+(notes.length?" ("+notes.length+")":"")}
function open(...k){pan.replaceChildren(...k);pan.hidden=false;pan.scrollTop=0;fab.hidden=true}
function row(...k){const r=mk("div","row");r.append(...k);return r}
function pick(){cur=null;box.hidden=true;lay.hidden=false;const r=row(mk("span","w",t("Tap the part you mean")),mk("button","",t("Cancel"),off));r.className="row s";open(r)}
lay.onclick=e=>{const el=document.elementsFromPoint(e.clientX,e.clientY).find(x=>x!==host&&x!==document.documentElement&&x!==document.body);if(el)note(el instanceof SVGElement?el.closest("svg").parentElement||el:el)};
function note(el,old){cur=el;lay.hidden=true;frame();let d=describe(el);const w=mk("div","w",d.where),ta=mk("textarea");ta.placeholder=t("What should change? (optional)");ta.setAttribute("aria-label",ta.placeholder);ta.maxLength=2000;ta.value=old||"";
  const big=mk("button","",t("Select larger area"),()=>{let p=cur.parentElement;const a=cur.getBoundingClientRect();
    while(p&&p!==document.body&&p.getBoundingClientRect().height-a.height<8&&p.getBoundingClientRect().width-a.width<8)p=p.parentElement;
    if(p&&p!==document.body&&p.id!=="view"){cur=p;d=describe(p);w.textContent=d.where;frame()}else big.disabled=true});
  const sv=mk("button","p",t("Save"),()=>{notes=notes.concat({where:d.where,info:d.info,note:ta.value.trim()}).slice(-MAX);write(notes);list()});
  open(w,ta,row(sv,big,mk("button","",t("Cancel"),off)))}
function list(msg,openText){cur=null;box.hidden=lay.hidden=true;const top=row(mk("span","w",t("Feedback")+" ("+notes.length+")"),mk("button","",t("Close"),off));top.className="row s";
  const ol=mk("ol");notes.forEach((n,i)=>{const li=mk("li"),d=mk("div");d.append(mk("div","",n.note||t("(no text)")),mk("div","m",n.where));const x=mk("button","",t("Delete"),()=>{notes.splice(i,1);write(notes);list()});li.append(d,x);ol.append(li)});
  const s=mk("div","m",msg||(notes.length?"":t("No notes yet.")));s.setAttribute("role","status");
  const det=mk("details");det.append(mk("summary","",t("What gets copied")),mk("pre","",text()));det.open=!!openText;
  const r=row(mk("button",notes.length?"":"p",t("Add a spot"),pick));if(notes.length)r.prepend(mk("button","p",t("Copy all"),copy));
  const r2=row(mk("button","l",t("Turn feedback off"),()=>{try{localStorage.removeItem(ON)}catch(e){}off();host.remove();window.apurionFeedback=0}));if(notes.length)r2.prepend(mk("button","l",t("Delete all"),()=>{notes=[];write(notes);list()}));r2.style.gap="20px";
  open(top,ol,s,r,...(notes.length?[det]:[]),r2)}
async function copy(){const x=text();let ok=false;try{await navigator.clipboard.writeText(x);ok=true}catch(e){const a=mk("textarea");a.value=x;a.readOnly=true;root.append(a);a.select();try{ok=document.execCommand("copy")}catch(_){}a.remove()}
  ok?list(t("Copied. Now paste it into the project chat.")):list(t("Copying was blocked. Select the text below and copy it."),true)}
document.body.append(host);off();
})();
