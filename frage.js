"use strict";
/* Frage zum Kauf (Luca 31.12.2026 und 02.01.2027): Besucher stellen eine Frage, die Antwort kommt per E-Mail. Adresse #frage oder #frage/<BFS-Nummer>.
   Regeln: kostenlos, allgemeine Auskunft. Nichts wird gespeichert, apurion sendet nichts selbst: Die Nachricht geht aus dem E-Mail-Programm des Nutzers. Vor dem Senden steht gut sichtbar, dass eine KI den Entwurf schreibt.
   Benutzt T, T2, LANG, esc, setTop, prev aus index.html und Kaufen.t. */
window.Frage=(()=>{
/* Texte: Deutsch, English, Français, Italiano, Español */
const X=[
["Frage zum Kauf","Question about buying","Question sur l’achat","Domanda sull’acquisto","Pregunta sobre la compra"],
["Kostenlos, Antwort per E-Mail","Free, answer by email","Gratuit, réponse par e-mail","Gratis, risposta via e-mail","Gratis, respuesta por correo"],
["Thema","Topic","Thème","Tema","Tema"],
["Finanzierung","Financing","Financement","Finanziamento","Financiación"],
["Preis und Zustand","Price and condition","Prix et état","Prezzo e stato","Precio y estado"],
["Kaufvertrag","Purchase contract","Contrat de vente","Contratto d’acquisto","Contrato de compra"],
["Steuern","Taxes","Impôts","Imposte","Impuestos"],
["Gemeinde","Municipality","Commune","Comune","Municipio"],
["Deine Frage","Your question","Ta question","La tua domanda","Tu pregunta"],
["Bitte ohne Namen, Adressen, Einkommen, Vermögen oder Dokumente.","Please leave out names, addresses, income, assets and documents.","Merci de ne pas indiquer noms, adresses, revenu, fortune ou documents.","Per favore senza nomi, indirizzi, reddito, patrimonio o documenti.","Por favor, sin nombres, direcciones, ingresos, patrimonio ni documentos."],
["E-Mail öffnen","Open email","Ouvrir l’e-mail","Aprire l’e-mail","Abrir correo"],
["Text kopieren","Copy text","Copier le texte","Copia testo","Copiar texto"],
["Bitte Thema und Frage ergänzen.","Please add a topic and a question.","Merci d’ajouter un thème et une question.","Aggiungi un tema e una domanda.","Añade un tema y una pregunta."],
["Jetzt im E-Mail-Programm auf «Senden» tippen. Öffnet sich nichts: Text kopieren und an {0} schicken.","Now tap “Send” in your email app. If nothing opens, copy the text and send it to {0}.","Appuie maintenant sur « Envoyer » dans ta messagerie. Si rien ne s’ouvre, copie le texte et envoie-le à {0}.","Ora tocca «Invia» nel programma e-mail. Se non si apre nulla, copia il testo e invialo a {0}.","Ahora toca «Enviar» en tu correo. Si no se abre nada, copia el texto y envíalo a {0}."],
["Kopiert. Jetzt an {0} schicken.","Copied. Now send it to {0}.","Copié. Envoie-le maintenant à {0}.","Copiato. Ora invialo a {0}.","Copiado. Ahora envíalo a {0}."],
["Kopieren geht hier nicht. Schreib direkt an {0}.","Copying does not work here. Write directly to {0}.","La copie ne fonctionne pas ici. Écris directement à {0}.","Qui non è possibile copiare. Scrivi direttamente a {0}.","Aquí no se puede copiar. Escribe directamente a {0}."],
["So geht es weiter","What happens next","Et ensuite","Come continua","Qué pasa después"],
["Eine KI schreibt den Entwurf der Antwort. Ein Mensch prüft ihn, bevor er an dich geht.","An AI drafts the answer. A person checks it before it goes to you.","Une IA rédige le projet de réponse. Une personne le vérifie avant l’envoi.","Un’IA scrive la bozza della risposta. Una persona la controlla prima dell’invio.","Una IA redacta el borrador de la respuesta. Una persona lo revisa antes de enviártelo."],
["Die KI erhält deine Frage ohne Name und E-Mail-Adresse.","The AI gets your question without your name or email address.","L’IA reçoit ta question sans nom ni adresse e-mail.","L’IA riceve la domanda senza nome né indirizzo e-mail.","La IA recibe tu pregunta sin nombre ni dirección de correo."],
["Der KI-Dienst kann im Ausland sein (USA). Wir löschen deine Frage nach 90 Tagen.","The AI service may be abroad (USA). We delete your question after 90 days.","Le service d’IA peut se trouver à l’étranger (États-Unis). Nous effaçons ta question après 90 jours.","Il servizio di IA può trovarsi all’estero (USA). Cancelliamo la tua domanda dopo 90 giorni.","El servicio de IA puede estar en el extranjero (EE. UU.). Borramos tu pregunta a los 90 días."],
["Allgemeine Auskunft, keine Rechts-, Steuer- oder Finanzberatung.","General information, not legal, tax or financial advice.","Information générale, pas un conseil juridique, fiscal ou financier.","Informazione generale, non una consulenza legale, fiscale o finanziaria.","Información general, no asesoramiento legal, fiscal ni financiero."],
["Für Wohneigentum, in dem du selbst wohnst.","For homes you live in yourself.","Pour un logement que tu habites toi-même.","Per un’abitazione in cui vivi tu.","Para una vivienda en la que vives tú."],
/* Datenschutztext (Start, «Quellen und Datenschutz») */
["Stellst du uns eine Frage, schickst du sie selbst per E-Mail. Wir brauchen sie nur für die Antwort und löschen sie nach 90 Tagen. Für den Entwurf der Antwort geht die Frage ohne Name und E-Mail-Adresse an einen KI-Dienst, auch im Ausland (USA).","If you ask us a question, you send it yourself by email. We use it only to answer you and delete it after 90 days. To draft the answer, the question goes to an AI service, also abroad (USA), without your name or email address.","Si tu nous poses une question, tu l’envoies toi-même par e-mail. Nous l’utilisons seulement pour te répondre et l’effaçons après 90 jours. Pour préparer la réponse, la question est transmise à un service d’IA, aussi à l’étranger (États-Unis), sans nom ni adresse e-mail.","Se ci fai una domanda, la invii tu stesso via e-mail. La usiamo solo per risponderti e la cancelliamo dopo 90 giorni. Per preparare la risposta, la domanda va a un servizio di IA, anche all’estero (USA), senza nome né indirizzo e-mail.","Si nos haces una pregunta, la envías tú por correo. Solo la usamos para responderte y la borramos a los 90 días. Para preparar la respuesta, la pregunta se envía a un servicio de IA, también en el extranjero (EE. UU.), sin nombre ni dirección de correo."]
];
const COL={en:1,fr:2,it:3,es:4},MAP=new Map(X.map(x=>[x[0],x])),TO="info@apurion.com",TOP=["Finanzierung","Preis und Zustand","Kaufvertrag","Steuern"];
const H=(s,...a)=>{const x=MAP.get(s),r=x?x[COL[LANG]||0]:T(s);return r.replace(/\{(\d)\}/g,(m,i)=>a[i]??m)};
const CSS=`.fra{max-width:560px;margin:0 auto}.fra .card{display:grid;gap:16px}.fra .seg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.fra .seg button{min-width:0;min-height:56px;border-radius:16px;padding:8px 4px;font-size:.95rem;line-height:1.25}.fra .lb{display:block;font-weight:600;margin:0 0 6px}.fra fieldset{border:0;margin:0;padding:0;min-width:0}.fra legend{padding:0}
.fra input,.fra textarea{display:block;width:100%;border:0;border-radius:12px;background:var(--field);color:var(--ink);font:inherit;font-size:1rem;padding:12px;min-height:48px}.fra textarea{resize:vertical;min-height:120px}.fra input:focus-visible,.fra textarea:focus-visible,.fra button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.fra ul{margin:0;padding:0 0 0 20px}.fra li{margin:0 0 6px;line-height:1.4}.fra .rm{margin:6px 0 0}.fra .frb{display:grid;gap:8px}.fra .frb>button{width:100%}.fra .frm{margin:0;font-size:.92rem;line-height:1.4}.fra .frm:empty{display:none}.fra .frn{margin:12px 4px 0;font-size:.8rem;line-height:1.45;color:var(--muted)}`;
const css=()=>{if(!$("frcss")){const s=document.createElement("style");s.id="frcss";s.textContent=CSS;document.head.appendChild(s)}};
/* Nachricht aus den Angaben; der erste Teil wird zum Betreff */
const mail=(t,o,f)=>({s:"apurion: "+H(t),b:H("Thema")+": "+H(t)+(o?"\n"+H("Gemeinde")+": "+o:"")+"\n\n"+f});
const href=m=>"mailto:"+TO+"?subject="+encodeURIComponent(m.s)+"&body="+encodeURIComponent(m.b.replace(/\r?\n/g,"\r\n"));
/* Zeile auf der Gemeindeseite beim Kauf zum Selbstwohnen */
const card=b=>"<nav class='card rgl' id='frc' aria-label='"+esc(H("Frage zum Kauf"))+"'><a href='#frage/"+esc(b)+"'><span><b>"+H("Frage zum Kauf")+"</b><small>"+H("Kostenlos, Antwort per E-Mail")+"</small></span><span aria-hidden='true'>›</span></a></nav>";
function view(b){css();const m=Object.hasOwn(DATA.m,b||"")?DATA.m[b]:null;let top="";setTop(m?"gemeinde/"+b:"","Zurück");
  $("view").innerHTML="<div class='fra'>"+T2(H("Frage zum Kauf"),H("Kostenlos, Antwort per E-Mail"))+"<form class='card' id='frf' novalidate><fieldset><legend class='lb'>"+H("Thema")+"</legend><div class='seg'>"+TOP.map((t,i)=>"<button type='button' data-t='"+i+"' aria-pressed='false'>"+H(t)+"</button>").join("")+"</div></fieldset>"+
    "<div><label class='lb' for='fro'>"+H("Gemeinde")+"</label><input id='fro' maxlength='60' autocomplete='off' value='"+esc(m?m.n:"")+"'></div>"+
    "<div><label class='lb' for='frq'>"+H("Deine Frage")+"</label><textarea id='frq' rows='5' maxlength='1200' aria-describedby='frh'></textarea><p class='rm' id='frh'>"+H("Bitte ohne Namen, Adressen, Einkommen, Vermögen oder Dokumente.")+"</p></div>"+
    "<div id='frn'><b class='lb'>"+H("So geht es weiter")+"</b><ul>"+["Eine KI schreibt den Entwurf der Antwort. Ein Mensch prüft ihn, bevor er an dich geht.","Die KI erhält deine Frage ohne Name und E-Mail-Adresse.","Der KI-Dienst kann im Ausland sein (USA). Wir löschen deine Frage nach 90 Tagen.","Allgemeine Auskunft, keine Rechts-, Steuer- oder Finanzberatung."].map(t=>"<li>"+H(t)+"</li>").join("")+"</ul></div>"+
    "<div class='frb'><button type='submit' class='cta'>"+H("E-Mail öffnen")+"</button><button type='button' class='sec' id='frk'>"+H("Text kopieren")+"</button><p class='frm' id='frm' role='status'></p></div></form><p class='frn'>"+H("Für Wohneigentum, in dem du selbst wohnst.")+"</p></div>";
  const f=$("frf"),say=t=>{$("frm").textContent=t},get=()=>{const q=$("frq").value.trim();if(!top||!q){say(H("Bitte Thema und Frage ergänzen."));(top?$("frq"):f.querySelector("[data-t]")).focus();return null}return mail(top,$("fro").value.trim(),q)};
  f.querySelector(".seg").onclick=e=>{const x=e.target.closest("[data-t]");if(!x)return;top=TOP[+x.dataset.t];for(const y of f.querySelectorAll("[data-t]"))y.setAttribute("aria-pressed",y===x);say("")};
  f.onsubmit=e=>{e.preventDefault();const m=get();if(!m)return;say(H("Jetzt im E-Mail-Programm auf «Senden» tippen. Öffnet sich nichts: Text kopieren und an {0} schicken.",TO));location.href=href(m)};
  $("frk").onclick=()=>{const m=get();if(!m)return;const no=()=>say(H("Kopieren geht hier nicht. Schreib direkt an {0}.",TO));try{navigator.clipboard.writeText(m.b).then(()=>say(H("Kopiert. Jetzt an {0} schicken.",TO)),no)}catch(x){no()}}}
return{view,card,t:H,mail,href,X}})();
