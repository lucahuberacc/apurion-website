"""Welche Baugesuche für Käufer und Mieter wirklich zählen (Entscheid Luca 27.12.2026: «Besser wenig, aber dafür wirklich relevante Sachen»).
Positivliste statt Stichwortsuche: Bau-Wort und Gebäude müssen direkt zusammengehören. «Orgelrevision Reformierte Kirche» oder
«Neubau Klimaanlage bei Wohnhaus» zählen nicht, «Neubau von 2 Mehrfamilienhäusern» schon. Im Zweifel weglassen.
Rückgabe: "wohnen", "schule", "versorgung", "verkehr", "gewerbe", "abbruch" oder None.
"gewerbe" und "abbruch" nur, wenn das Vorhaben erkennbar gross ist (Vorschlag ChatGPT 27.12.2026: Verkehr und Baulärm); Werkhöfe, Lagerhallen und einzelne Abbrüche nicht."""
import re

NUM = {"drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12}
MIN_FLATS = 3
BUILD = r"(?:ersatz-?neubau(?:ten)?|neubau(?:ten)?|neuerstellung|erstellung|errichtung|bau)"
GROW = r"(?:" + BUILD + r"|erweiterung|aufstockung|ausbau)"
# höchstens vier Wörter dazwischen, kein Satzzeichen und kein «bei», «zu», «für» … (sonst gehört das Gebäude nicht zum Bauvorhaben)
GAP = r"\s+(?:(?!(?:bei|beim|zu|zum|zur|für|am|an|im|in|auf|neben|hinter|vor|mit|und|sowie|bestehend\w*|best)\b)[\w'’«»\"-]+\s+){0,4}?[«\"]?"
HOMES = r"(?:mehrfamilien\w*|mfh\b|terrassenh\w*|wohn(?:über|ge)bau\w*|wohnhäuser\w*|wohnsiedlung\w*|wohnbauten|(?:areal)?überbauung\w*|alterswohnungen|reihen(?:einfamilien)?häuser\w*|(?:wohn- und (?:gesch|gewerbe)\w+))"
SCHOOL = r"(?:(?:primar|sekundar|kantons|berufs|tages|heilpädagogische\s+)?schul(?:haus\w*|häuser\w*|anlage\w*|raum\w*|pavillon\w*|gebäude\w*|trakt\w*)?\b|(?:doppel|dreifach)?kindergarten\w*|kindergärten)"
SUPPLY = r"(?:einkaufszent\w+|supermarkt\w*|alters(?:zentrum|heim|- und pflege)\w*|pflege(?:zentrum|heim)\w*|spital\w*|ärztezentrum\w*|gesundheitszentrum\w*)"
TRAFFIC = r"(?:bahnhof\w*|tram(?:linie|bahn|strecke)?\b|stadtbahn\w*|umfahrung\w*|s-bahn\w*)"
BUSINESS = r"(?:gewerbe(?:haus|häuser|bau|bauten|gebäude|park|zentrum|überbauung)\w*|industrie(?:bau|gebäude|halle|park)\w*|logistik\w*|büro(?:gebäude|haus|hochhaus)\w*|geschäftshaus\w*|produktions(?:halle|gebäude)\w*|hotel\w*|rechenzentrum\w*|datacenter\w*|parkhaus\w*|hochhaus\w*)"
# Gewerbe nur mit belegter Grösse: Hochhaus, Park, Zentrum … oder eine genannte Zahl ab 50 Plätzen, 20 Zimmern oder 1000 m² (Prüfung ChatGPT 27.12.2026)
LARGE = re.compile(r"hochhaus|gewerbepark|industriepark|gewerbezentrum|logistikzentrum|rechenzentrum|datacenter|überbauung|\b(?:[5-9]\d|\d{3,})\s+(?:auto\w*|park\w*|arbeits)plätze|\b(?:[2-9]\d|\d{3,})\s+(?:hotel)?zimmer|\b(?:\d{4,}|\d{1,3}['’]\d{3})\s*m(?:2|²)", re.I)
DEMOLISH = re.compile(r"^arealüberbauung\b.*\babbruch|\babbruch\b.*\(arealüberbauung\)|\b(?:abbruch|rückbau)\s+(?:der|von|bestehende[rn]?|\s)*(?:liegenschaften|(?:[3-9]|\d\d|" + "|".join(NUM) + r")\s+(?:\w+\s+)?(?:\w*gebäude|\w*häuser\w*|\w*bauten|liegenschaften))\b", re.I)
SKIP = re.compile(r"projektänderung|projektanpassung|änderungseingabe|nachträglich|abänderung|umgebungsgestaltung|umgebungsaufwertung|reklame|velo\w+ bahnhof|bushaltestelle", re.I)

def _has(verb, obj, d):
    return re.search(r"\b" + verb + GAP + obj, d, re.I)

def flats(d):
    """Grösste genannte Zahl neuer Wohnungen (0 = nicht genannt)."""
    best = 0
    for n in re.findall(r"\b(\d{1,3}|" + "|".join(NUM) + r")\s+(?:neuen?\s+)?(?:[\w-]*wohnungen|whg\b|wohneinheiten)", d, re.I):
        best = max(best, int(n) if n.isdigit() else NUM[n.lower()])
    return best

def relevance(desc):
    d = re.sub(r"\s+", " ", desc or "").strip()
    if not d or SKIP.search(d):
        return None
    n = flats(d)
    small = re.search(r"\b(?:1|2|einer|zwei)\s+(?:neuen?\s+)?(?:[\w-]*wohnung(?:en)?|whg|wohneinheiten)\b", d, re.I) and not n
    if not small:
        if _has(BUILD, HOMES, d):
            return "wohnen"
        if n >= MIN_FLATS and re.search(r"\b(?:ersatz-?)?neubau|\b(?:umnutzung|umbau)\b.{0,60}\b(?:zu|in)\b", d, re.I):
            return "wohnen"
        if re.search(r"\b(?:ersatz-?)?neubau (?:mit|von) (?:\w+ )?mehrfamilienh", d, re.I):
            return "wohnen"
        m = re.search(r"\bneubau (?:von )?(\d{1,3}|" + "|".join(NUM) + r") (?:einfamilienh|efh\b|doppeleinfamilienh)", d, re.I)
        if m and (int(m.group(1)) if m.group(1).isdigit() else NUM[m.group(1).lower()]) >= MIN_FLATS:
            return "wohnen"
        if re.match(r"(?:\w+\s+)?(?:mehrfamilienh\w+|mfh) mit (?:tiefgarage|\d+ )", d, re.I):
            return "wohnen"
        if re.match(r"(?:areal|wohn)?überbauung\b.*neubau", d, re.I):
            return "wohnen"
    if _has(GROW, SCHOOL, d) or re.search(r"\bschul(?:raum|haus)erweiterung", d, re.I):
        return "schule"
    if _has(GROW, SUPPLY, d):
        return "versorgung"
    if _has(GROW, TRAFFIC, d):
        return "verkehr"
    if _has(BUILD, BUSINESS, d) and LARGE.search(d):
        return "gewerbe"
    if DEMOLISH.search(d):
        return "abbruch"
    return None
