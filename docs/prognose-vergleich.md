# Preisprognose: Vergleich mit bestehenden Tools

Stand 15.12.2026. Kennzeichnung: **geprüft** = selbst auf der Quelle nachgelesen, **nicht geprüft** = Fachwissen ohne Quelle hier, **Annahme**.

## Was es gibt

| Tool | Was es macht | Wie | Schwächen (für Käufer) |
|---|---|---|---|
| Wüest Partner, IAZI, Fahrländer (FPRE) | Bewertung einzelner Objekte für Banken; Marktberichte mit Jahresprognosen für Regionen | Hedonische Modelle auf Transaktionsdaten von Banken und Partnern (nicht geprüft) | Kostenpflichtig, Methoden und Treffsicherheit nicht öffentlich. Prognosen nur für Kanton oder Region, kaum pro Gemeinde (nicht geprüft) |
| RealAdvisor | Gratis-Schätzung pro Objekt, Preiskarten | Räumliche Modelle pro Gebiet auf Wabenraster; Daten: 464k Verkaufsinserate, 433k Expertenschätzungen, amtliche Geodaten (geprüft, [Methodik](https://realadvisor.ch/en/blog/methodology-property-price)) | Keine Fehlerzahl veröffentlicht (geprüft). Vor allem Inserate, also Angebots- statt bezahlte Preise. Kein Prognosemodell beschrieben |
| PriceHubble | AVM für Banken und Makler, Marktanalysen | Daten: Abschlüsse, Inserate, Umgebung, Baugesuche. Nennt die Werttreiber ("zero blackbox") (geprüft, [Seite](https://pricehubble.com/en/pages/property-valuation-software)) | Keine Fehlerzahlen, kein Prognosehorizont, Preise nur auf Anfrage (geprüft) |
| UBS Swiss Real Estate Bubble Index | Misst das Risiko einer Überbewertung, für die Schweiz und einige Regionen | Fünf Teilindikatoren: Preis zu Miete, Preis zu Einkommen, Preis zu Teuerung, Kredite für Renditeobjekte, Hypotheken zu Einkommen (geprüft, [UBS](https://ubs.com/ch/en/private/mortgages/information/magazine/2021/swiss-real-estate-bubble-index-q3.html)) | Kein Preispfad und keine Gemeinden. Sagt "teuer", nicht "wohin" |
| Zillow (USA) | Zestimate und Prognose pro Objekt | Prognose auf County-Ebene (Wirtschafts- und Wohnungsdaten). Pro Objekt: Steigerung relativ zum County aus Merkmalen und eigener Vergangenheit, zum County-Wert hin gestutzt. 12 Monate. Rückblick: 5,84 % mittlerer Fehler gegen 7,35 % für "bleibt gleich" (geprüft, [Methodik, Stand 2014](https://www.zillow.com/research/zestimate-forecast-methodology)) | Nur 12 Monate, nur eine Zahl, keine Szenarien. Treiber pro Ort nicht sichtbar |
| Redfin (USA) | Estimate pro Objekt | Veröffentlicht den Median-Fehler, getrennt nach "auf dem Markt" und "nicht auf dem Markt" (nicht geprüft) | Keine Langfristprognose |

## Was wir daraus übernehmen, und was wir besser machen

1. **Aufbau wie Zillow**: erst Markt, dann die Lage der Gemeinde relativ zum Markt. Beides wird getrennt geprüft. Übernommen.
2. **Vergleich mit einer einfachen Regel**: Wie Zillow messen wir gegen eine naive Vorhersage (letzter Median). Unser Gemeindeteil ist 30 % besser (90-%-Intervall 19–41 %, Wohnungen).
3. **Ehrlicher als alle oben**: Wir zeigen auf der Seite den vollen Fehler im Rückblick, mit n und dem Anteil innerhalb ±10 %. Wir sagen auch, dass der Markt 2019 unterschätzt wurde und wie gut das Band ausserhalb der Stichprobe war (57 % bzw. 66 % statt 80 %). Keines der Schweizer Tools veröffentlicht solche Zahlen (geprüft für RealAdvisor und PriceHubble).
4. **Szenarien statt einer Zahl**: Basis, Abkühlung, wie bisher, plus ein **eigener Regler**: Nutzer setzen das Marktwachstum selbst und sehen den Pfad für ihre Gemeinde. Das bietet kein Gratis-Tool (Annahme, nicht vollständig geprüft).
5. **Treiber pro Gemeinde sichtbar**: Bahnprojekte mit Quelle und Status (geprüft / Annahme) und die Zerlegung "Markt + Projekte" bis 2031.
6. **Nur, was hilft**: Wir haben Steuerfuss (Niveau und Änderung), Preis zu Miete (wie bei UBS), Rückkehr zum Mittel, den eigenen Trend jeder Gemeinde und den Hypothekarzins für den Markt getestet. Dabei wurde die Wirkung auf 2016 geschätzt und auf 2019 geprüft. Keiner dieser Faktoren verkleinert den Fehler stabil, darum ist keiner im Modell. Die Tests stehen im Code (`forecast_model.py`, `cov_test`) und in `data/forecast.json → driversTested`.
7. **Amtliche bezahlte Preise** statt Inserate.

## Grenzen, die bleiben

- Die Marktrichtung bleibt das grösste Risiko. Die Basisregel ist eine Annahme: 80 % des Wachstums 2017–2025, nahe am Bankenkonsens von rund +3 % für 2026 (nicht geprüft).
- Für Aargau gibt es keine Verkaufsdaten, darum ist der Teil nicht validiert. Mieten werden nur über den Index fortgeschrieben.
- Keine Objektbewertung: wir arbeiten auf Gemeindeebene.
- **Hypothekarzins getestet (15.12.2026, geprüft im Code):** 10-Jahres-Festhypothek (SNB, `data/rates.json`) als Markttreiber, rollierende Ursprünge 2015–2019; Zins nach dem Ursprung konstant (eine Prognose kennt ihn nicht). Häuser: Fehler der Marktrate 1.42 → 1.23 Prozentpunkte pro Jahr, Vorzeichen plausibel. Wohnungen: 0.78 → 0.75, aber in 4 von 5 Fällen falsches Vorzeichen (höherer Zins → mehr Wachstum). Nur 5 überlappende Ursprünge in einer Phase fallender Zinsen: nicht robust, darum nicht im Modell. Ergebnis in `forecast.json → driversTested.mortgageRate`. Der Zins bleibt Erklärung für die Szenarien (Abkühlung = Zinsanstieg/Rezession), nicht Rechengrösse.
