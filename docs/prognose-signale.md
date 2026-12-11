# Zinsen und Baugesuche als mögliche Prognosesignale – Abklärung

Stand: 11.12.2026. Noch **keine** Preisprognose auf der Website. Dieses Dokument klärt zuerst Datenquellen, Lizenz,
Abdeckung und ob sich ein Signal zeitlich sauber rücktesten lässt. Prüfstatus je Punkt: «geprüft» (Code oder Quelle
gelesen, mit Datum), «nicht geprüft» oder «Annahme».

## 1. Stand im Code (geprüft am 11.12.2026, main 09cc7c9)

- `build_rates.py`: SNB-Datenportal, Würfel `zikrepro` (Zinsen für neue Hypotheken, Mittel über die Banken:
  fest 5 und 10 Jahre, variabel), monatlich. Ausserdem Würfel `plimoincha`: Mietpreisindex (Angebotsmieten,
  Wüest Partner) und weitere Preisindizes, jährlich.
- Eine CHF-Swapkurve, SARON oder Renditen von Bundesobligationen sind **nicht** enthalten.
- `build_news.py`: Zürcher Baugesuche (offener Datensatz des Kantons, täglich). Bisher nur gleitende Zählungen über
  90 und 365 Tage. Ein Gesuch ist ein geplantes Vorhaben, keine Bewilligung und keine Fertigstellung.
- Preise: `update-data.py`, Datensatz «Immobilienpreise im Kanton Zürich» (KTZH_00003158), Mediane pro Gemeinde und
  Jahr, 2007–2025. Nur Jahre mit genügend Verkäufen.

## 2. Mögliche Signale

| Signal | Quelle | Abdeckung, Historie | Lizenz / Weiterverwendung | Status |
|---|---|---|---|---|
| Neue Hypotheken (5/10 J., variabel) | SNB `zikrepro` | CH, monatlich, ab 2008 genutzt | SNB-Website: Nutzung «for non-commercial purposes»; eigene Bedingungen des Datenportals nicht lesbar (nicht geprüft) | im Code; **Lizenzfrage offen** |
| SNB-Leitzins, Lagebeurteilung | SNB-Medienmitteilungen | CH, datierte Ereignisse | wie oben | 10.12.2026: Leitzins unverändert 0 % (geprüft, snb.ch, pre_20261210) |
| Renditen Bundesobligationen 1–30 J. | SNB `rendoblim` | monatlich ab 1988 | wie oben | nicht im Code |
| SARON | SNB `zimoma` (Daten von SIX) | monatlich, SARON ab 1999 | SIX: verzögerte historische Werte gratis; SNB zeigt SARON «for information only» | nicht im Code |
| CHF-Swapsätze 1/3/7/10 J. | **keine offene Quelle gefunden** | – | Bei SNB kein Würfel gefunden (nicht abschliessend geprüft); SIX publiziert dort keine; kommerzielle Anbieter sind keine offene Quelle | **blockiert** |
| Baugesuche ZH | Kanton ZH, opendata.swiss «Baugesuche im Kanton Zürich» | 160 Gemeinden, täglich; **Daten ab 10.06.2022** (geprüft am ersten Archivlauf, 11.12.2026; die erste Fassung dieses Dokuments nannte nach einer Web-Recherche Herbst 2024 – das war falsch) | «Open use» (terms_open), kommerziell erlaubt, Quellenangabe empfohlen (geprüft) | im Code; Historie ab jetzt im Archiv |
| Wohnungsbestand | BFS GWR | alle Gemeinden | BFS: seit 15.07.2026 kommerziell gratis mit Quellenangabe (geprüft, bfs.admin.ch) | im Code (`features.json`) |
| Neu erstellte Wohnungen | BFS Bau- und Wohnbaustatistik | Gemeinden, jährlich 2013–2023 | BFS wie oben | nicht im Code |
| Bewilligte / im Bau befindliche Wohnungen | BFS | laut Suchergebnis nur Gemeinden > 5000 Einw. | BFS wie oben | nicht geprüft |
| Leerwohnungen | BFS Leerwohnungszählung; Kanton ZH «Gemeinden in Zahlen» | jährlich, 1. Juni; BFS-Datei nur Gemeinden > 5000 Einw.; ZH alle Gemeinden, Methoden teils nicht vergleichbar | BFS wie oben; ZH-Portal ohne Lizenzangabe | nicht im Code |
| Bevölkerung | BFS STATPOP | Gemeinden, jährlich ab 2010 | BFS wie oben | nur Veränderung im Code (Regionalporträts 2021) |
| Baugesuche AG | AGIS / Geodatenshop Aargau | – | nur auf Bestellung mit Nutzungsbedingungen, kein offener Download | **nicht verwenden** |

Quellen und Prüfung: Recherche am 11.12.2026 (snb.ch Copyright-Seite und Medienmitteilung 10.12.2026,
SNB-Rede «Bank funding costs», 13.11.2025, opendata.swiss, bfs.admin.ch Nutzungsbedingungen und kommerzielle Nutzung,
ag.ch Geodatenbezug, SIX Referenzzinssätze). Einzelne Seiten nur als zwischengespeicherte Kopie gelesen.

Zu Swapsätzen: Laut SNB-Rede vom 13.11.2025 hängen die Hypothekarzinsen nicht nur am Swapsatz; der Abstand der
Refinanzierungskosten zum Swapsatz ist seit Mitte 2023 gestiegen. Swapsätze wären also höchstens ein Teil des Bildes.
Ohne offene Quelle bleibt als Ersatz die Rendite der Bundesobligationen (gleiche Lizenzfrage wie alle SNB-Daten).

## 3. Warum noch keine Prognose

- **Kurze Historie bei den Baugesuchen.** Der Datensatz beginnt am 10.06.2022, die Preise sind Jahreswerte (bis 2025).
  Gesuche aus 2022–2024 lassen sich höchstens mit 1–3 Preisjahren vergleichen: für 12 Monate knapp, für 36 Monate
  erst in einigen Jahren genug Datenpunkte.
- **Unklares Vorzeichen.** Gebaut wird vor allem, wo die Nachfrage hoch ist. Mehr Gesuche gehen deshalb eher mit
  steigenden Preisen einher, ohne dass sie diese verursachen. Eine Preiswirkung wird nicht unterstellt.
- **Rauschen.** Mediane kleiner Gemeinden beruhen auf wenigen Verkäufen; ein Gesuch wird nicht immer gebaut.
- **Zinsen wirken landesweit.** Sie erklären eher das Niveau aller Gemeinden als Unterschiede zwischen ihnen.

## 4. Was jetzt umgesetzt ist (dieser PR)

- `data/news_history.json`: monatliche Zählungen je Gemeinde (alle Gesuche, Gesuche für neue Wohnbauten, davon
  Ersatzneubauten, im Text genannte Wohnungen). Monate, die die Quelle noch enthält, werden bei jedem Lauf neu
  berechnet, ältere bleiben erhalten. Nicht vollständig abgedeckte Monate tragen `p: 1`.
- `data/build_activity.json` und Kartenebene «Bautätigkeit»: Gesuche für neue Wohnbauten der letzten 12 Monate pro
  1000 bestehende Wohnungen. Beschreibung ohne Preisaussage, Erklärung in «About the data».
- Wohnungen aus den Gesuchen werden getrennt von der Zahl der Gesuche gespeichert (`wn`, `wnc`), aber nur, wo der Text
  eine Zahl nennt. Fläche ist im Datensatz nicht als eigenes Feld bekannt (nicht geprüft).

## 5. Rücktest, bevor etwas angezeigt wird

1. Zielwert festlegen: Veränderung des Medianpreises je Gemeinde und Typ (Wohnung, Haus) über 12 und 36 Monate,
   auf dem 3-Jahres-Mittel, damit kleine Gemeinden nicht dominieren.
2. Basismodell: nur bisherige Preise (Trend, Rückkehr zum Mittel).
3. Erweitertes Modell: plus Zinsen, Mieten, Leerstand, Bevölkerung, Fertigstellungen, Baugesuche – jedes Signal
   einzeln zuschalten.
4. Zeitlich sauber prüfen: nur Daten, die zum jeweiligen Zeitpunkt veröffentlicht waren; rollierend Jahr für Jahr.
5. Ein Signal bleibt nur, wenn es die Fehler gegenüber dem Basismodell messbar senkt (Fehlermass vorher festlegen).
6. Anzeige nur als Bandbreite mit Quellen, Datenstand und Unsicherheit, nie als Punktwert.

Realistisch prüfbar sind heute nur Zinsen, Mieten, Bevölkerung und Fertigstellungen (BFS 2013–2023). Baugesuche (ab Juni 2022)
höchstens vorsichtig über 12 Monate; über 36 Monate erst, wenn mehr Preisjahre vorliegen.

## 6. Offene Entscheide (Luca)

1. **SNB-Lizenz – entschieden (Luca, 11.12.2026):** Solange apurion nicht kommerziell genutzt wird, dürfen die
   SNB-Daten gezeigt werden. Vor einer kommerziellen Nutzung braucht es einen Ersatz (siehe Abschnitt 7) oder eine
   Bewilligung der SNB.
2. Swapsätze: ohne offene Quelle weglassen, oder eine lizenzierte Quelle prüfen (kostenpflichtig)?
3. Leerstand: BFS (nur Gemeinden > 5000 Einw.) oder kantonale Werte (alle Gemeinden, Methoden uneinheitlich)?
4. Aargau-Baugesuche: nicht verwenden, solange es keinen offenen Bezug gibt.

## 7. Mögliche Ersatzquellen für SNB-Daten bei kommerzieller Nutzung

Noch nicht geprüft (Lizenz, Abdeckung und Historie je Quelle vor der Umstellung abklären). Ziel: dieselbe Aussage
mit einer Quelle, deren Bedingungen kommerzielle Nutzung erlauben.

| Heute (SNB) | Möglicher Ersatz | Was zu prüfen ist |
|---|---|---|
| Hypothekarzinsen Neugeschäft (`zikrepro`) | Hypothekarischer Referenzzinssatz des Bundesamts für Wohnungswesen (BWO) | Lizenz; nur vierteljährlich und ein Durchschnitt über bestehende Hypotheken, reagiert träge – eher Kontrollgrösse als Ersatz |
| | SARON (SIX), um mindestens einen Bankarbeitstag verzögert | laut SIX gratis ohne Lizenz (Recherche 11.12.2026); deckt nur variable Hypotheken ab, plus Annahme zur Bankmarge |
| | Renditen der Bundesanleihen direkt von der Eidgenössischen Finanzverwaltung | ob dort eine Zeitreihe offen publiziert ist und unter welchen Bedingungen |
| Mietpreisindex (Wüest Partner via `plimoincha`) | BFS-Mietpreisindex | BFS seit 15.07.2026 kommerziell gratis mit Quellenangabe; misst Bestandesmieten, nicht Angebotsmieten |
| Wohnimmobilienpreisindizes (`plimoincha`) | BFS-Wohnimmobilienpreisindex (IMPI) | wie oben; nur Grossregionen und Gemeindetypen, nicht Gemeinden |

Für Festhypotheken gibt es ohne SNB oder kommerzielle Anbieter keinen offenen Marktsatz. Eine Möglichkeit wäre,
den Satz als Rendite der Bundesanleihe plus einen festen, offen ausgewiesenen Aufschlag zu schätzen – dann klar als
Schätzung kennzeichnen.
