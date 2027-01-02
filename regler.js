// Ein Aussehen für alle Schieberegler (Luca 02.01.2027): Auf dem iPhone zeichnet der Browser den eigenen Griff neben die Linie.
// Deshalb zeichnen wir Linie und Griff selbst. Die Regler der Suche (.krg in kaufen.js) tun das schon und bleiben unberührt.
(()=>{
const R="input[type=range]",LINE="height:8px;border-radius:9px;background:linear-gradient(90deg,var(--accf,var(--accent)) var(--rp),var(--na,var(--line)) var(--rp))",
 KNOB="box-sizing:border-box;width:28px;height:28px;border:0;border-radius:50%;background:#fff;box-shadow:0 1px 6px #0006,0 0 0 1px #0001";
const st=document.createElement("style");
st.textContent=R+"{-webkit-appearance:none;appearance:none;min-height:36px;background:none;cursor:pointer;touch-action:pan-y}"+
 R+"::-webkit-slider-runnable-track{"+LINE+"}"+R+"::-moz-range-track{"+LINE+"}"+
 R+"::-webkit-slider-thumb{-webkit-appearance:none;margin-top:-10px;"+KNOB+"}"+R+"::-moz-range-thumb{"+KNOB+"}";
document.head.appendChild(st);
/* blaue Füllung bis zur Mitte des Griffs (28 px breit) */
const fill=r=>{const a=+r.min||0,b=r.max===""?100:+r.max,p=b>a?(r.value-a)/(b-a):0,v="calc(14px + (100% - 28px)*"+p.toFixed(4)+")";if(r.dataset.rp!==v){r.dataset.rp=v;r.style.setProperty("--rp",v)}},
 all=()=>document.querySelectorAll(R).forEach(r=>{if(!r.closest(".krg"))fill(r)});
document.addEventListener("input",e=>{if(e.target.matches(R)&&!e.target.closest(".krg"))fill(e.target)},true);
/* neue Regler und Werte, die das Skript setzt: dabei ändert sich immer auch ein Text auf der Seite */
new MutationObserver(all).observe(document.body,{childList:true,characterData:true,subtree:true});
all();
})();
