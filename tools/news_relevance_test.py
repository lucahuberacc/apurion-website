"""Prüft news_relevance.py an echten Texten aus dem Amtsblatt. Aufruf: python tools/news_relevance_test.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from news_relevance import relevance
CASES = [
    # weg damit
    (None, "BG Nr. 2026-152: Orgelrevision Reformierte Kirche Horgen (Kantonales Inventarobjekt)"),
    (None, "Umgebungsaufwertung mit neuen Bäumen und Pflanzen sowie Neuerstellung eines Weihers, Teil einer Arealüberbauung"),
    (None, "Neubau Klimaanlage aussen, bei Wohnhaus"),
    (None, "Installation von Klimageräten im EG / 1.OG / DG bei MFH"),
    (None, "Erstellung 2 Dachlukarnen beim Mehrfamilienhaus"),
    (None, "Neubau Einfamilienhaus westlich bestehendem Einfamilienhaus"),
    (None, "Neubau Velounterstand Bahnhof Feldmeilen bei Kat. Nr. 9180"),
    (None, "Neubau Bushaltestelle Bahnhof nach BehiG"),
    (None, "Abbruch Unterstand sowie Anpassung Umgebungsgestaltung mit Kiesfläche, Pflanzgarten und Trockenmauern"),
    (None, "Umbau bestehende Mobilfunkanlage ZH_1806A"),
    (None, "Neubau zwei Mehrfamilienhäuser (Änderungseingabe)"),
    (None, "Ersatzneubau mit zwei Wohnungen anstelle Scheune"),
    (None, "Abbruch"), (None, ""), (None, None),
    # zeigen
    ("wohnen", "Neubau von zwei Mehrfamilienhäusern, Kat. Nr. 10980"),
    ("wohnen", "Abbruch EFH + Neubau MFH"),
    ("wohnen", "Neubau von 13 Einfamilienhäusern mit gemeinsamer Tiefgarage"),
    ("wohnen", "Umnutzung Gewerbe zu 4 Wohnungen im 1. OG"),
    ("wohnen", "Neubau einer Arealüberbauung mit sieben Hauspaaren"),
    ("wohnen", "Überbauung Weihermatt: Abbruch 11 Wohngebäude, Tiefgaragen, Kindergarten und Neubau 11 Wohngebäude mit Tiefgaragen"),
    ("schule", "Schulraumerweiterung Schulanlage Weiher"),
    ("schule", "Neubau Kindergarten Eggwies"),
    (None, "Neubau Werkhof"),
    (None, "Abbruch Einfamilienhaus"),
    (None, "Teilabbruch und Erweiterung Einstellhalle"),
    ("gewerbe", "Rückbau Gebäude Nr. 1332 und Neubau Hochhaus für Gewerbe-, Büro- und Hotelnutzung"),
    (None, "Erstellung Gewerbebau mit Büro und Betriebswohnung, Kat.-Nr. 2679"),
    (None, "Neubau Bürohaus"),
    (None, "Neubau Hotel"),
    (None, "Neubau Hotel mit 12 Zimmern"),
    ("gewerbe", "Neubau Hotel mit 80 Zimmern"),
    ("gewerbe", "Neubau Bürogebäude / Einstellhalle und 126 Parkplätze für Auto-Occasionshandel"),
    ("abbruch", "Arealüberbauung Widacher, Abbruch bestehende Gebäude"),
    ("abbruch", "Rückbau der Liegenschaften Heuelstrasse 100, 100.1, 100.2, 100.3"),
    ("versorgung", "Abbruch bestehende Gebäude / Neubau Pflegezentrum Peteracker"),
]
bad = [(w, relevance(t), t) for w, t in CASES if relevance(t) != w]
for b in bad: print("FAIL soll {} ist {}: {}".format(*b))
print("{} Fälle, {} FAIL".format(len(CASES), len(bad)))
sys.exit(1 if bad else 0)
