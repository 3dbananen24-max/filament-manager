#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Filament-Manager 2.0
- Spulen-Lager mit Farbmuster, Füllstand, Lagerort und Trocknungs-Erinnerung
- Verbrauch buchen, direkt aus Slicer-Dateien (.gcode / .3mf) gelesen
- Ordner-Wächter: neue Slicer-Dateien werden erkannt und zum Buchen angeboten
- Nachwiegen, Verlauf mit Rückgängig, Kostenrechner, Statistik
- Hell / Dunkel, Warnung beim Start, Sync nach Home Assistant

Benötigt nur Python 3.8+ (tkinter ist bei Windows-Python dabei).
Daten liegen in "Dokumente/Filament-Manager/filament_data.json" (beim Entwickeln neben dem Skript).
"""

import csv
import json
import os
import re
import sys
import threading
import queue
import time
import urllib.request
import urllib.error
import urllib.parse
import uuid
import copy
import math
import zipfile
import shutil
import subprocess
import webbrowser
from datetime import datetime, date
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog, font as tkfont
from ente import Duck, OUTFITS, unlocked_outfits
import drucker
import modelle
import muster
import advent
import oberflaeche

APP_NAME = "Filament-Manager"
APP_VERSION = "5.0"
MATERIALS = ["PLA", "PLA+", "PLA Matte", "PLA Silk", "PLA High Speed", "PLA-CF", "PLA Holz", "PLA Glow", "PLA Marmor",
             "PETG", "PETG HF", "PETG-CF", "ABS", "ASA", "TPU", "TPU 95A", "PC", "Nylon", "PA-CF", "HIPS", "PVA", "PP",
             "Sonstiges"]
BRANDS = sorted({
    "123-3D", "22 Network", "3D Fila", "3D Lab", "3D Printing Canada", "3D-basics", "3D-Fuel", "3DE", "3DEA",
    "3DFOX", "3DHoJor", "3DJake", "3DK Berlin", "3DO", "3DPower", "3DXTech", "4D-Lab", "Abaflex", "Aceaddity",
    "ACESAY", "add:north", "Alchemakes", "Alzament", "Amazon Basics", "Ambrosia", "AmeLeis", "American Filament",
    "Amolen", "Anycubic", "Arianeplast", "Artillery", "ATARAXIA ART", "Atomic Filament", "Aurapol", "Azurefilm",
    "Bambu Lab", "BASF Forward AM", "Bavaria Filaments", "BigRep", "BIQU", "Bresser", "Buddy3D", "BuildVolume",
    "C-tech", "Cai Lab", "CC3D", "CHCKX", "Clas Ohlson", "Cliever", "Closin", "COEX 3D", "ColorFabb", "Cookiecad",
    "Copymaster", "CR3D", "Creality", "Dancyn 3D Prints", "Das Filament", "Deeplee", "Devil Design", "Dremel",
    "Duramic", "EasyPrint", "EconoFil", "Elegoo", "Eolas Prints", "EPAX", "Eryone", "eSun", "EUMAKERS", "Extrudr",
    "F3D Filament", "Fiberlogy", "Fiberon", "FiberThree", "Filacraft", "FilaCube", "Filafarm", "Filamatrix",
    "Filament Unger", "Filamentive", "FilamentPM", "Filamentree", "Filamentworld", "Filatech", "Filaxix", "Filazoo",
    "Filkemp", "Fillamentum", "Flashforge", "Floreon3D", "Formfutura", "Francofil", "Fremover", "Fusion",
    "Geeetech", "Gembird", "Giantarm", "Gizmo Dorks", "GratKit", "GST3D", "Hatchbox", "Henkel", "Hobby Lobby",
    "Hotfine", "iBOSS 3D", "IC3D", "IEMAI", "igus", "IIID MAX", "Inland", "Insignia", "Inslogic", "Intamsys",
    "iSangHu", "iSANMATE", "Janbex", "Jayo", "Jessie", "Kexcelled", "Kimya", "Kingroon", "KiwiFil", "L3D", "Landu",
    "LayerWorks Solutions", "LDO", "LineBoss Filament", "LOCYFENS", "lostboyslab", "Lovoon", "Machi", "Make Market",
    "MarsWork", "Material 4 Print", "Matter3D Inc", "MatterHackers", "Mika3D", "Mitsubishi Chemical", "Mosaic",
    "Nanovia", "Nebula", "Nexaforge", "NextShapes", "NinjaTek", "Nobufil", "Noctuo", "Noulei", "NovaMaker",
    "Novtau", "NTH Grillon", "Numakers", "Overture", "OVV3D", "OWL Filament", "Panchroma", "Paramount 3D",
    "Patron EG", "Phrozen", "Plast Spaw", "Plasty Mladeč", "Polar Filament", "Polymaker", "Precision 3D Filament",
    "PrimaCreator", "PrimaSelect", "PrimaValue", "Print With Smile", "Print-Me", "Printed Solid", "Printy Please",
    "Professional LAB", "Prografen", "Proteor Print", "Protopasta", "Prusament", "Purefil", "Push Plastic", "Qidi",
    "R3D", "Raise3D", "RatRig", "Recreus", "RecyclingFabrik", "Redline Filament", "Renkforce", "Rosa3D", "RS PRO",
    "SainSmart", "Sakata 3D", "Siddament", "Siraya Tech", "Slic3D (Jaycar)", "SMART MATERIALS 3D", "SmartPrint",
    "Snapmaker", "Soleyin", "SOVB 3D", "Sovol", "Spectrum", "StrongHero3D", "Sunlu", "Taulman3D", "Tecbears",
    "Tectonic 3D", "TEQStone", "The Filament", "Tianse", "Tinmorry", "TreeD", "Ultimaker", "UniTak3D", "VANYO",
    "Verbatim", "Voolt3D", "Voxelab", "VoxelPLA", "Winkle", "Würth", "XZN", "YooPai", "YXPOLYER", "Ziro", "Zortrax",
    "Zyltech", "Sonstige",
}, key=str.lower)
SENSITIVE = ("PETG", "TPU", "NYLON", "PA", "PC", "ASA")          # ziehen schnell Feuchtigkeit
DENSITY = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04, "ASA": 1.07, "TPU": 1.21, "PC": 1.20, "NYLON": 1.14, "PA": 1.14}
SLICER_EXT = (".gcode", ".gco", ".g", ".3mf")

DEFAULT_SETTINGS = {
    "theme": "Neon",
    "low_threshold_g": 150,
    "start_warning": True,
    "dry_days_sensitive": 30,
    "dry_days_normal": 90,
    "power_price_kwh": 0.35,
    "printer_watts": 120,
    "failure_markup_pct": 0,
    "watch_enabled": False,
    "ha_books": True,             # Home Assistant zieht Drucke ab → hier nicht von selbst nachfragen
    "watch_folder": "",
    "ha_url": "http://homeassistant.local:8123",
    "ha_token": "",
    "ac_token": "",            # Anycubic-Cloud (aus Anycubic Slicer Next) – bleibt nur auf diesem PC
    "ac_printer": 0,
    "ac_phone_jobs": True,     # Druckaufträge vom Handy annehmen und starten
    "ha_auto_sync": False,
    "custom_brands": [],
    "min_stock": [],
    "fach_off": ["A3", "B3", "C3", "D3"],     # untere Reihe nicht als Lager
    "sb_url": "https://vxiboujtydcdlitdypvz.supabase.co", "sb_key": "sb_publishable_2t_bC99B0kcV-GrAY7rloQ_wI76sPmC", "sb_email": "", "sb_refresh": "", "sb_access": "", "sb_exp": 0, "sb_uid": "",
    "sync_enabled": False,
    "fach_capacity": 6,
    "kallax_layout": "quer",
    "sale_profit_pct": 30,          # Verkaufsrechner: Gewinnaufschlag
    "sale_hourly": 0.5,             # Verkaufsrechner: € pro Druckstunde (Maschine/Verschleiß)
    "inv_name": "", "inv_address": "", "inv_contact": "", "inv_small_business": False, "inv_next": 1,
    "backup_enabled": True, "backup_keep": 14, "backup_last": "",
    "update_check": True, "seen_version": "",
    "duck_enabled": True, "duck_voice": False, "duck_voice_speed": "Langsam",
    "duck_voice_engine": "Natürlich", "duck_voice_name": "Katja (Frau)", "duck_sound": True, "duck_tips": True, "duck_models": True,
    "duck_models_folder": "", "duck_outfit": "Automatisch", "duck_sleep_min": 5,
    "model_folders": [], "model_meta": {},
    "printer_price": 0, "printer_life_h": 3000,          # Maschinenzeit = Kaufpreis ÷ Nutzungsdauer
    "flush_g": 0,                                       # Spülabfall pro Farbwechsel (g)
    "dry_days_mat": dict(TPU=14, NYLON=7, PA=7, PC=7, PETG=30, ASA=30, ABS=60),
    "learn": {},                                        # gelernte Abweichung Slicer ↔ Waage je Marke|Material
    "printer_hours_offset": 0,                          # Druckstunden vor dem Programm
    "maintenance": [],
}
FAIL_REASONS = ["Haftung / gelöst", "Spaghetti", "Düse verstopft", "Layer verschoben", "Filament leer / gerissen",
                "Warping", "Stromausfall / Abbruch", "Falsche Einstellung", "Sonstiges"]
DEFAULT_MAINT = [("Düse reinigen / prüfen", 100), ("Druckbett gründlich reinigen", 50), ("Achsen & Führungen schmieren", 200),
                 ("Riemenspannung prüfen", 300), ("Düse wechseln", 800), ("Schrauben nachziehen", 400)]

GITHUB_REPO = "3dbananen24-max/filament-manager"
ORDER_STATUS = ["Angebot", "Offen", "Druckt", "Fertig", "Abgeholt"]
WHATS_NEW = {
    "5.0": ["Neues, großes Aussehen: das Lager sieht jetzt aus wie deine Filament-Seite in Home Assistant und das Programm startet im Vollbild",
            "Alle Bereiche stehen links im Menü. Das Regal ist jetzt direkt im Lager",
            "Spule anklicken öffnet rechts alles dazu: Buchen, Nachwiegen, Bearbeiten … Doppelklick bucht, Rechtsklick zeigt alle Aktionen",
            "Regal-Check: Spule für Spule durchgehen und „Stimmt“ oder „Fehlt“ anklicken",
            "Die alte Liste gibt es weiter: im Lager auf „Mehr …“ → „Als Liste anzeigen“"],
    "4.34": ["Viel mehr Filament-Marken zur Auswahl: jetzt 225 statt 50, am PC und in der Handy-App. Deine meistbenutzten stehen weiter oben"],
    "4.33": ["Keine doppelten Buchungen: Home Assistant zieht fertige Drucke ab, deshalb fragt das Programm nicht mehr von selbst nach",
             "Neues Aussehen „Neon“: neongelb auf Schwarz mit dem Drucker-Ente-Logo, wie in der Handy-App (Hell und Dunkel gibt es weiterhin)",
             "Umschaltbar unter Einstellungen → „Home Assistant zieht fertige Drucke ab“. Von Hand buchen geht weiterhin"],
    "4.32": ["Mehrfarbige Drucke: beim Buchen aus der Slicer-Datei wird jede Farbe einzeln abgezogen – mit ihren eigenen Gramm "
             "und von der passenden Spule. Vorher ging alles auf eine Spule",
             "Nutzt ein Druck nur eine von mehreren eingestellten Farben, wird jetzt die richtige Spule vorgeschlagen"],
    "4.31": ["Zweiter Drucker: Plätze für den Bambu Lab P1S (AMS 1–4 und Halter) im Regal und bei jeder Spule",
             "Handy-App: neongelbes Aussehen mit dem Drucker-Ente-Logo und NFC-Aufkleber für Spulen"],
    "4.30": ["Drucken vom Handy: in der Handy-App „🖨 Jetzt drucken“ (am Auftrag) oder „Datei drucken …“ – das PC-Programm startet den Druck",
             "Abschaltbar unter Einstellungen → 3D-Drucker („Druckaufträge vom Handy annehmen“)"],
    "4.29": ["Drucke direkt starten: geslicte Datei (G-Code oder geslicte 3MF) über die Anycubic-Cloud an den Kobra 4 schicken – "
             "bei Aufträgen „🖨 Drucken …“, unter Planen „🖨 Druck starten …“; jede Farbe bekommt automatisch ihr ACE-Fach",
             "Einmalig unter Einstellungen → „3D-Drucker“ die Anmeldung aus dem Anycubic Slicer übernehmen"],
    "4.28": ["Mehrfarbige Aufträge: weitere Rollen mit Gramm – Farben aus der Slicer-Datei werden automatisch passenden Rollen zugeordnet",
             "Dateien am Auftrag: Slicer-Dateien in der Cloud speichern und am PC oder Handy öffnen"],
    "4.21": ["Druckkosten jetzt mit Maschinenzeit: Material + Strom + Verschleiß (Kaufpreis ÷ Nutzungsdauer, Einstellungen → Kosten)",
             "Spülabfall bei Farbwechseln mit der ACE Pro wird mitgezählt, Projekte bündeln mehrere Drucke, Fotos im Verlauf",
             "Fehldrucke mit Grund (Haftung, Spaghetti, verstopft …) und Auswertung, welche Gründe am häufigsten sind",
             "Ich lerne aus dem Nachwiegen, wie genau der Slicer bei jeder Marke ist, und rechne danach genauer",
             "Offen-Dauer je Material (TPU 14 Tage, Nylon/PC 7 …), Barcode (EAN) merken, Daten aus Produkt-Link übernehmen",
             "Bewertung mit Sternen, zweifarbige Spulen, „Fehlende Etiketten“ druckt nur neue Spulen",
             "Neuer Reiter „Auswertung“: Wartungsplan nach Druckstunden, was bald leer wird, Lagerwert & Ladenhüter, Vergleich zum Vormonat",
             "Handy-App: alles davon beim Buchen, Barcode-Scan und ein Widget für den Startbildschirm (neue APK)"],
    "4.16": ["Fehler behoben: „Fach abschalten“ ging beim Regal „3 breit × 4 hoch“ nicht"],
    "4.15": ["Neben dem Kallax-Regal gibt es jetzt den Drucker: die vier Fächer der ACE Pro und den Spulenhalter",
             "Spulen kannst du direkt in den Drucker legen – die alte Spule kommt automatisch zurück in ihr Fach",
             "Beim Buchen aus dem Slicer wird bevorzugt die Spule vorgeschlagen, die gerade im Drucker steckt"],
    "4.14": ["Fehler behoben: Nach einem Update per Klick kam beim Neustart „Failed to load Python DLL“"],
    "4.13": ["Die Ente hat jetzt eine natürliche, menschliche Stimme (Katja, Amala, Seraphina, Conrad oder Killian) und spricht langsamer",
             "Neues Sprechtempo „Sehr langsam“ und ein Knopf „Probe hören“ in den Einstellungen",
             "Ohne Internet spricht sie mit der Windows-Stimme – jetzt auch dort wirklich langsamer"],
    "4.12": ["Richtiger Installer: Filament-Manager-Setup.exe installiert das Programm fest auf dem PC, mit Startmenü- und Desktop-Verknüpfung und Eintrag zum Deinstallieren",
             "Nach dem Installieren findet das Programm deine alten Daten (z. B. im Download-Ordner) von selbst"],
    "4.11": ["Deine Daten liegen jetzt fest in „Dokumente\\Filament-Manager“ – egal, wo die EXE liegt. Neu herunterladen oder verschieben macht die Spulen nicht mehr leer, und du bleibst angemeldet"],
    "4.10": ["Handy-App: zeigt jetzt unter „Mehr“ die Version an, und das Kallax-Regal lässt sich auch dort umstellen"],
    "4.9": ["Kallax-Regal kann jetzt auch hochkant stehen (3 breit × 4 hoch) – einstellbar unter Einstellungen, gilt auch in der Handy-App"],
    "4.8": ["🎄 Filament-Adventskalender: vom 1. bis 24. Dezember schlägt dir die Ente jeden Tag ein kleines Weihnachtsmodell vor",
            "Sie sucht die passende Spule aus – am liebsten eine, deren Rest du damit aufbrauchen kannst"],
    "4.7": ["Musterplättchen: pro Spule eine kleine Farbprobe als STL – mit Name, Material, Temperatur und einer Treppe, die zeigt, wie durchscheinend die Farbe ist",
            "Zu finden über den Knopf „Musterplättchen“ im Lager oder per Rechtsklick auf eine Spule"],
    "4.6": ["Die Ente spricht jetzt langsamer – Tempo einstellbar unter Einstellungen → Die Ente (Langsam, Normal, Schnell)"],
    "4.5": ["Neuer Reiter „Modelle“: deine STL-, 3MF- und OBJ-Dateien mit Vorschaubild bzw. kleiner 3D-Vorschau",
            "„Schon gedruckt“ mit Datum und Spule – wird auch automatisch erkannt, wenn ein Druck so heißt wie die Datei",
            "Schlagwörter wie „Deko“ oder „Ersatzteil“ und Filter danach",
            "Doppelte Modelldateien finden, die nur Platz fressen"],
    "4.4": ["Die druck.ente wohnt jetzt unten im Fenster: watschelt beim Start rein und winkt, gibt Tipps und erzählt dir, was los ist",
            "Antippen → Quak und ein kleines Kunststück",
            "Beim Drucken tanzt sie auf dem Fortschrittsbalken mit, bis der Druck fertig ist",
            "Schläft ein, wenn du länger nichts machst, und winkt zum Abschied",
            "Im Winter mit Schal, im Sommer mit Sonnenbrille – Outfits wie die Weihnachtsmütze schaltest du über Erfolge frei",
            "Schlägt dir MakerWorld-Modelle passend zu deinen Downloads vor",
            "Kann auf Wunsch sprechen (Einstellungen → Die Ente)"],
    "4.3": ["Neuer Reiter „Aufträge“: Drucke für andere mit Kunde, Farbwunsch-Check, Bezahlt-Haken und Rechnung per Klick",
            "Kundenliste mit Anzahl der Aufträge und offenen Beträgen",
            "Verkaufsrechner: Preisvorschlag aus Filament, Strom, Druckzeit und Gewinnaufschlag",
            "Shop-Link pro Spule – aus der Einkaufsliste mit einem Klick zum Shop",
            "Bestellte Spulen als „unterwegs“ – bei Ankunft mit einem Klick ins Lager",
            "Preisverlauf pro Sorte (Rechtsklick auf eine Spule)",
            "Automatisches tägliches Backup und Hinweis, wenn auf GitHub eine neue Version bereitliegt"],
}

PALETTES = {
    "Neon": dict(bg="#0b0c0f", card="#14161a", ink="#f3f4ea", muted="#a9aea4", acc="#eaff00", acc2="#cfe200",
                 field="#1b1e23", head="#1b1e23", border="#2c3036", low="#3a1719", warn="#ffb84d", btn="#24282e",
                 on_acc="#0b0c0f"),                     # wie die Handy-App (docs/index.html)
    "Hell": dict(bg="#f4f5f7", card="#ffffff", ink="#1d2128", muted="#6b7280", acc="#e4572e", acc2="#c94420",
                 field="#ffffff", head="#e9ebef", border="#cfd4dc", low="#fde8e4", warn="#b45309", btn="#e9ebef"),
    "Dunkel": dict(bg="#16181d", card="#20232a", ink="#e6e8eb", muted="#9aa1ab", acc="#ff6b3d", acc2="#e0552a",
                   field="#262a32", head="#2a2e37", border="#3a404b", low="#4a2620", warn="#f5b14c", btn="#2a2e37"),
}

PAGES_URL = "https://3dbananen24-max.github.io/filament-manager/"     # Handy-App (GitHub Pages)

ICON_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAa4klEQVR4Xs2bCVTV1fbHz++CSgoqQoCaiqI54JiYpRaSoqA4JvpwSDTNKXPIoVKLFF9ZltqrKLPUl2VJSWqOmBOO5dRLyzQ1Z1QCh1SSe+/5r8/unvsuBE7VW/+91l3A5fc7v7332fu7h7N/lvrryIqPj7elpqZqpZSTZb29vdXhw4f9k5KSwo8dO9YwOzs7PCcnp1pubm5IXl5eaafT6WOz2ZTT6cy1LOuSn59fZokSJY6ULFlyf/369fcmJyfvDwsLy7Hb7YZLW3x8vJWamsr6POdPk/WnV1BuwR1G6JEjR4atW7cu5ujRo21ycnIaK6Uqenl5qbJly6q7775bBQQEqDJlyqiSJUsqrbXKzc1Vly5dUufPn1fnzp1TOTk58r1lWadKlSq1KywsbE1cXNyqadOmHfZQhpdL0X+JIu6I4uPjYUJIa12sffv23cqVK7dCKZXr5eWl69Wrp5988kn9xRdf6MzMTLvWmo/D9XFqne9jvrdzbVpamh46dKgODw/XrMWaAQEBK2JiYrrxLPNcTx7uhO7UArjPppSCae/o6OjEb775ZsTFixfrVq9eXfXu3Vv179/fXqlSJblu37591saNG9WuXbvUTz/9JDt99epV5XCI0Yir3HXXXWIdNWrUUBEREeqhhx5SdevWFXc6fvy4fu+997w//vhjdeTIEVWuXLl99erVm7Vhw4Z5lmXhH/87azAax6T79OnTLiQkZBcG0KRJE7106VKzy85PPvlEx8TE6PLly+sKFSroFi1a6EGDBukZM2boRYsW6Q0bNugtW7borVu36q+++kqDHa+//rp+4okndPPmzeUePnFxcXK9y1rsS5YssTdu3BjF6IoVK+5KSEhoB45Af9YaboW8uWjHjh0BERERczHNGjVqaJjCrDMzM/XAgQP13XffrWvVqqWfeeYZvW3bNp2bm4sAt0Xcg4LGjBmj7733Xh0UFCQucf78edZxpKWl2Xm2ZVm6fv36c+HJJYDw+HeQLDx27NjI8uXLH/b29tbPPvus+O3ly5d13759dZkyZXSnTp30+vXr/yCs3W7XTqdTfu7evVsHBATIjnvS9evXdV5enlxTkLCSDh066LJly+rHH39cX7lyRRQxbtw4R7FixXRwcPDhfv36Rf4dSsCPvTCzrl27DvHz87OHhobqHTt25MEBJo3gnTt31vv27XPzjbAI43A45AOdOHFChEOAkSNH6gYNGuDbetmyZXr//v1yDfeIvTudcp/529B//vMftyJmzpwpX8NLlSpVtI+Pjz0mJmaIZQm0gQt3inFuEuHx99jY2GTMLSoqypmbm+vIycnRTZs21VWrVtVr1qxxM4iARmAjCEKwuw888IBu1KiRLleunF63bp0+c+aMDgsLE39GgJ9++knuYY2CVsCant+tWrVKsxEPPvighpdr1645WrVqJflB8+bNk+H5r1CCNwgdFRU1g4X79u3L9jg3btyoS5curRMTE/Vvv/3m3jlPwY3wnkyD6gBar1699KhRo+SaY8eO6dGjR+vZs2cLbnz99dduZbIeluBJnooAJ/r06aP9/Pz0pk2b5JHwCK9Nmzad4QLHO8OEyMhIb0ypbdu2ySw4ePDg6zxh/vz52maz6XfeeSffrhckT2UsWbJEN2vWTCICwIhQ7BpWYXYcGjZsmL7nnnvEUnALQwUV63kPBC9Y57x58+RveIXnyMjIZJSALLcFiuaG+Pj4wSz02GOPwanzrbfekgcZk0eAgjsEGYaxju7duxOuBCuysrL08uXL9eHDh93CmfvNzwsXLuhZs2bJPdxrlFTYcwzOQLgEvKWkpIglwDO8x8bGIsOtK8HE0ieeeKLFXXfd5WjZsiWQ7Pzwww/FVwlNkGGsIBnwAqXJBKOjo/XFixcLva4geboLiuBegPLXX38t1B0MGV5wA3hcsGCBKCEyMtJerFgxR58+fVrcap5ARmHLyMjwDwwMPEYicuXKFQdCs/Dq1atvKrwRgsSnY8eOcj1KuXbtmjCK35pwBzgW/JhrzI6TCLGWMfvCLMFzQ1asWCG8kmBdvnzZgQxBQUHHkMmVvf6eNRVG7D4+06BBg/ksQnhhJ0qUKKHffPPNGwoPmZD10ksv6UqVKv1hh++UWOvVV191K6EoMpbwxhtvCM/kJ9u2bRNQrFOnznxkK5gtuuMk/0hNTXX07t07esGCBWvGjh1rf+WVV7ybNWum7rnnHrVo0SKVl5cnebsrzuYjqjfowoUL5PBq2bJlqmrVqur48ePq7NmzKjMzU128eFH9+uuv6tq1a+r69euKyo77WLNYsWJSHfr6+krVGBwcLJ/Q0FB16NAh1aVLF7Vv3z6pIqHCeIDgkbUeffRRqSwzMjLUqFGj7DNnzvROTExsM2/evHQjq6zjkoKfltbaq0KFCru9vLzCT5w44Zw9e7bX+PHj1ZkzZ2RRHmry7oKEMAjy9ttvq2HDhqmBAweKMviuePHicj+/lyhRwr2WEcLplPaBFEcohvKY9RCGDwp577331Lvvvgs2uZ9VGKFQ1mOdkJAQNWPGDJWYmOioVKmSzel07j9z5sx9lmUhvLiKKADU37hxoz02NrbfypUrP0hLS3O0adPGC21/8cUXqn379sKcK7n4A7lqd6nwqOIQnpr+ypUrIgD/R3Geu20sxpO4FsFdTRL5idKMVcyZM0dt3rxZlHgjKzC8Ll26VHXv3l0sb+nSpY7u3bt7tW7duv/atWvnGpll51mMGjs4OPi7wMDAGqSlw4YNs3333Xdq06ZNN9Q4ZHYQMw0LC1P16tWjE6QefPBBVb58eVWtWjUx3aLMtiCxHkxT+p4+fVpt3bpV1axZU+3evVudOnVKpaamyi1FWSNkLLJ58+aqadOm6vXXX3fWqlXLOnfu3KHs7Ox6lmWBDf+NjwMGDOiCHhYvXmzPzs7WFDt79uxxFzBFkYn5Z8+eFZNKTk7Ww4cPz3f5pEmTBMl//PFHWa9g/sAa5rtDhw6RwFBo5VuDxsrkyZPlGeQTUGEJkiFTfO3cuVMXL15cQnFqaiq9A8p0ZBXLt23cuNGJma1Zs2YIIYNd/Oc//ym717BhQ9mNokzfk/Bbo3l/f3+5D1Nct26dmjJlimrVqpX4sXEDfJS/33//fdktnoGF4D4+Pj6CO59//rmswVqsiYtAv/32W6H+70msx32NGzeWBsu0adNUt27dsEhymSFYD7ITE53p6emhmZmZkT179hTLmjt3rnr22WcL9dOiqFSpUqp06dIimPF7mNi5c6f48fbt28WdEAgB6BphzkePHqWxIvfAMK7D93v37lU//PCDrME9/J+1eQYKuhEGGELZfAByFI1sPXr0UJcvX4587bXXQpFdkoL333+/vda6+LBhwxzp6ekWqN2mTRtZ52a7bwCLRif+j9/yHeEOxitXriw7vHr1avmeaIBFEBYrVqzoDpVYHf/nO8IdCqhdu7aswVrwgXLuvfdeWmKirJthiuG9Xbt28vumTZusoUOHOizLKr5w4cL2ohF2Z8eOHTEwGhoaas2ePVt16NDBrfmbEQzCOEBFzAf9jx07Jr/z0M6dO6vWrVsLGLI2QiBslSpV2AkBO35HKSdPnlRvvfWWxP/Y2FgVFxcna7DWzz//LNey9tdff+1W/I0IBcEfMrLeO++8Q8/RIrfYv39/jChIa12mVKlSZyhtyVrBAVPsFNaZKUgm+4uPjxfg2r59u7TEatasKeuYdhggSR+Quj8pKUkfOHDAvdT333+vn3vuOektZGRkyLUQ97KGaYkBaLTIevfunS/zvBEZGSjCKleuLDLSvVJKnUlPTy+jpk+f3qJYsWLOjz/+WDo2gYGB+tKlS7JmUXm3J5lrKFqWLl0q/wLtx40bpx9++GHt7+8vlR3pLAKuXLlSmKLtbYgeAYhO+5wmB4yyETROiAiU0KZZ8tlnn+mIiIgio0BBnj2rTGQ7ffq0FEv4f1xcXAvv7du3N9JaWw8//LBj/fr1XpUqVVJ+fn7iYzeKs5BJgCAAyvgmfgrqkoWB3oAryUt0dLSkuzt27JA09bnnnhMzJWWmZd6pUydxl7Vr1wpQzp8/n36Eeuqpp+QZ8ERWaCJOYRhQ8Dv+5j7yEPAFIEZW4O348eONbOfPnw9HYP6Jb9WpU8f9sJuRWRwCmfFPCNAjC1yxYoWaOHGifI9wCM8JEL5nMsYBAwbI76wFJhBNuJbokJSUJNkctYMJgYAs1xiF3AqZRA1QRUY2mWiSlZUV7s1ZHQhORnjw4EHJnG6HjKVERkaqTz75RHYbBXDQgda/+eYb2e0nn3xS1saq0tPTZccBTAjLadKkiew+grJLMIil8D+sx6TIn376qVxnLPB2qFatWsIPsgYGBrIZ1WyXLl0KdilAqjaiwe2QyfHHjBkjgnECRBgFfdnBDz/8UKzrgQceINlS//jHP0Q5//rXvyQ0rly5UlyF68nbub9FixaqQoUK6qOPPpI1+B9rci1KGTlypLu+uB1CNsIvhALy8vKCbbm5uaXxK7SCCRpl3CzGGjJ5AEK+8cYb4rP79++XeE9ZTDFFGFuwYIF6/vnnJRTiEtxHmQ1ThCmUTwI2btw4URohEfPHJVmLOoDwTEUI88by+FlYYVUYcR8yIivWef369dJ8eYaePqBPiOIAArqVEOhJ5vrp06dLl5Z+vyfRSa5du7Z0bGhdccpDOONDM3Tz5s3SCK1Tp4787kk0PX19fd1NGfMsz1rgZnUBlJ6eLpEIWek0+fn5nfG+Ve3djAA2/PTpp5+WnQe5yeUBuZYtW4K8Aor9+vVTHKDGxMQIomNpYAGpKpayatUqAalffvlF0mes6sSJE9JgYR1T5RkLABQpl4OCgvJFpVshqUt+zzd+L2QwRRD3Ton7ATHc4Mcff5SGxGeffSamBwaQga1fv14U89VXX7nnAAiV9Bzo4kAICRYkJydL5Pj+++/le5PVma7PwoUL1eDBgyUq8DtAfKO+BbLhTpCroMolRf2WPjzVZf369aXvfycuYO4xicfnn3+uQ0JCbimZKkgme+SMkcTIkGmgQpwvkorgLnSsOTy9evWqXFMwGTLZ6ty5czUny8jKaXbp0qW/tfn6+p7NysoSrbBjJpabSupWCHM0ZTO7M3XqVKnw3nzzTTFxYjo7BIDhBhQ3nkTFiIlv2bJFkhwT9ogGgCAlLeELC+ND9CCkEkn4SWUJ7zRK+L/HFImQcXNko86AcDF/f/+z3j4+PkdAXK4jgztw4ICbt1uJBJ4mB3q/+OKLEkloXTVq1EjiPwUQHR1aZuQKo0aNkgSJSIDvE/NJxvg/m0H1RgmLUokEXEtRBXYgDMxzX0JCgpgyIRKsITyyBm7hmckaOZANPpCVNSpXrnyEsnc45/wnT560Y0oNGzYsMs8uSMa0qCFatmwp5kpNYYgu0MSJEyXH55SHg9Hq1avL0ThMcA/FE/cb4oSZYqVr1675ulHnzp2TjhA1xSOPPOI+bDE8rF27Vk6pqSE4dBWod50rmghBvfLpp5/qn3/+2c7xHrLbqlevvocLMjIyvEBZEJdYaRKcosigMclP/fr1ZbQFU2dXIECtY8eO6r777pMdZF1yBTI+duTxxx9X//73v+X+oUOHiom/8sor6qWXXmIGQXoLXEN0oc5gfGbSpElSFmMNRBGSIlOvYImAJu6yePFiN2iahiwdaiwdoNy8ebMXyqlVq9YeW3Jy8neWZZ2lAOFgkpx+27ZtsoDJoQuSER40p86eNWuWJDgwtGfPHnEF3IBW1PTp06UVFRUVJS4BEmOGKIWuE+ZPMsTcEMkQbTj6BdyDO3z55Zdi4uYMAYGHDx8u/o5Axr9RNKZPQ5ZU2pCRgX4FsgUHB2MtKPZsUlLSd7agoKCL/v7+Ozds2CAycxBC6CpKASYUsWB8fLwwCODRxpo8ebIIQ/t60KBB0oCgsIFJ0l/8nLiN8JwfsMvEb/IAc2CCsOziBx98IGsApKa/aMATZWBNhE0shPUJtQBgeHi4WCJkslQoLS1NchFkpE8ZFBS0E9ltLBYeHr4Kxo4ePcogk1q+fHmhrXBT/sIIaSkCYoqswU7TbyMNZjeI3SAuSQrCo32UhFVQKdLuBrk59UFoTBPl0QfkWtyEIgoLYS3uIbpA/M8cgJi/DfKTa2DuxvRNVEAmXI2uMwlXaGjoKimwWKBr167LKenffvttr1atWgEsEmogM8pmfker5PRomlMadufVV19VM2fOlMoNP6a+RxCiCv6LQCiCMHT//fdLXm+OzVDmhAkT5AiLjjRYAoMgPv4OLuFqZJYoQyD89yFKt/+jHASFsDJCKR/jHoReZAKUU1JSOP+83r17d2T+fd7P29vbGRAQsMbLy6v1qVOnnOPHj/fCxGHKhDnzUAAS00Wj7Cbf08LGpAEyBCLEIEDXrl3leuMCVHNUfPggCiRbdM0UimsAdJxBUh2yOyjClNR9+/ZVKSkp+QQ3vFE1givw8+233wr4sgFYHooinwCDpkyZ4ggJCWHT12ZlZbVxOBw2W2RkpLhBVFRUyunTpy0QFHAygMaOm948RAqLv4HmxvzwR8yTchfF8RNMoYmJecMEikEYFIJVAGAkOVyHq5CiAoRYAQpkJzlLAEOwGEAWfy+sS4XlYSUQ67MWz4XYFBIt8gqSsbNnz1rNmjVLQSZk50yQ9pC1cOHC5WvWrDk4YcKEGj/88INz0KBBNswOKzBmB9FRAanZVQOInoSp4RKYMpGADhCZXXZ2tvxEaAAJhCd8ksiAJQ0aNHCDFko253+GCsvxTYKDAk0CB87gbsYlRowYIWDq6+vrnDx5sq1s2bIHFy9evNyyLKZXHZgDjUcvy7KuR0REvHzgwAGLxiNCUI2RiZlKD4JxwMsAEUT4YgeI07S3MFUeyo7ii6ZBgqWBxFR8S5YskQ4N62BBRslYCqdDmLAn3eh8AiW66nw5U6CZAsET5wv0J0nQkK1FixYvIysyI7sgh8sKbKtXr15QpUqV0SNGjAjv1q2bA8AgxJnjcQi/gknPMprdQTEIwnEXMRwzJ/mh5DVNFkCMfJ/QRpUHwAGQKNAQboILgfwIQtMEzAFw2VnjdpCJ8ey+OS0iBSeV5n/wzmb4+Pg4Ro0aZQsJCdm3bNmyBZZlcSQo8wFmXIS+PlaRFx0dPRosYHSN/BozBajwKxblb7TsicIwyo6TiIABDETDECgOQptTHBSFVZnYjSIRnsSH9VEqxQ2WgSJdZ/vyfBTmKbwhMIGkiI4zzyER69Wrl4AmoMhPhjJ/+eUXq1OnTqOREVld8wH5yYzI1K1bV0Zktm7dmscZgY+Pj0x5QSdPnpSc2xxsMAnGgQUdoISEBOnpT5s2TY8fP14TUidMmCCTW+TxzAdiiswTUyPwP9zNDCuwLgcj1AyELEbpiiIzn8hcITOLDGVRylNfMM3GiAzDVZs3b5YRmYiIiPkovuCITL6BISa2nU6nLSUlZWRwcPDxLl264CIMRkoFBx5g5vgooYbKC//GzPmeB+D3hB0SHXbAZHiYL36KZeAeRBKuxSoIi88884z8pGHCuSR4Qa5A2kuFSRWJr5uUmOcSSbiW3AMLoXtEc4S+ItHF4XA4u3Xr5o0sSUlJIwl7rjda/mtBBYzAiXk89NBDOZ06dep14cIFZ/v27fX999/PzklIgkEAkpyb3J74T4ubooZYTqHC36S4uADZnAlNRAiiAdkaIZL7QXyyQdJoEx1M0YSyiCJ0mFiXyGDQndhPxonr8eFvAI/8hCKLJk+7du2wIme7du16xcXF5bhM//d5nBuRGZRs27atDEr27NlTBiUxc4YRzRHY1KlTxXxjY2P1U089JWUoH47EOIvr0qWLDEu88MILch742GOPiZvQFO3Xr5+4DQ3Pnj17Mpihe/TooT/66CMZo8VlXn75ZekqRUVFMf0p31NW01zlTRK6ThDjthx7wRv3wys839GgpCEzKhsVFSWjsgMGDJC5Vh7Ag/AziE4yNYQnMSbXunVr8XFm+hGclyU42KxWrZp0hrmfbjCYMGTIEFHYgAEDZEqUaXKUxCA0Z3mcJ3J4yvUvvvii1P6mxsfP6WEw0WLOG/v37+8elQWsb3tU1oPyDUv37NlThqV5CYLWN4yzK0x0GuVgFbwHQEODE2fAkzKbyQzAjbY0u8WuvfvuuzLszHUAKaAJOB48eFDeGsFfb0Q0SWhy0A/kfnhLSEgQ0GvWrNmfG5Z2kYzL43fR0dEyLt+yZUsn06PM3IDUCMMDFy5cKG+HsNNjx44VRAb1+/fvL6aM6aIIrqUbQ2eHPj0dIDPzwwkw5wdgDsOOkHmBgkap55sndJkQHEsjAjAVCm+uxO4vG5eX0IsSMKUOHToMKVmypB1BCJEwSIiDER7smtHNR3PmzBF/Z6fxf3ybYWkEZcfBCeYKnn76acECvsNFIEJdwRcm2GksjqNzc/iSkZGR52rm2Fu3bv2XvjCRzx34Y+DAgZEhISGH6SOOGTNGXplhDphdZ2fZEXy0qNZ0QSLuM4bLjnNfUYRS2rZtK/MGYIErD3CMHj3awXMDAwMPJyQk/C2vzPxBCenp6QG8qIRL4NOMn6EI5opHjBjB+zvyJgi/I1Rh0+I3I+Z8OaYjirAWGALe8AyetWjRInl1B8urXbv23Pnz59/RS1O3/U6NmbMl6Xn00UfbbdmyZcqpU6fuo0KcOHGiw3W6Y0tLS7OIx5SjJDvMAdEDoG6n80N9QF1B+kq6TAlMYkOPgDqAOgLsoexOTEzE/WSqg3bd1KlTvYj5QUFBu5s0aTJp5cqVK1jHcwb4Vum2FeABju4XJ1u1apW4a9cueXGSJIfO8MCBA+1Vq1aVhsuhQ4csymqUwQwCGSBCoxgzN0gGR/JEFwmhqRpd7xM5wYw5c+Z4kw2SXPn6+u6rW7furG3btv3vX5z0pIKvznbs2FFenbUsK5e4zDtARAXy/VOnTt3yq7MnTpyw07/nJUqGrXA1Xp1l7ejo6P8Xr856knlr3P3y9GuvvRb25Zdfxuzdu7dNdnZ2Y4fDUZGqzZTG5uVpXACiVW5enqas5ndXqSsvT9esWXPNI488smrmzJl/+cvTd+oChVGhr89nZWX5P//88+F79uxpeOHChfCrV69Wu3r1aojdbi9ts9l8XN1deX2+RIkSmSVLljxSrly5/TVq1Njbo0eP/Z07d/5bX5//P2uBxcV0cSE/AAAAAElFTkSuQmCC"


# ----------------------------------------------------------------- Speicher
def app_dir():
    if getattr(sys, "frozen", False):          # als .exe gebaut
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def documents_dir():
    """Echter „Dokumente“-Ordner (auch wenn Windows ihn z. B. nach OneDrive verschoben hat)."""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def data_dir():
    """Fester Ort für Daten, Backups & Co. – egal, wo die EXE liegt. So gehen beim Neu-Herunterladen
    der EXE (z. B. in den Download-Ordner) keine Spulen mehr „verloren“."""
    if getattr(sys, "frozen", False):
        return os.path.join(documents_dir(), "Filament-Manager")
    return app_dir()                            # beim Entwickeln: neben dem Skript


def find_old_data():
    """Nach der Installation: alte filament_data.json suchen (Downloads, Desktop, Dokumente und deren
    Unterordner) und die mit den meisten Spulen nehmen – bei Gleichstand die neueste."""
    home = os.path.expanduser("~")
    roots = [app_dir(), os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), documents_dir()]
    found = []
    for root in roots:
        dirs = [root]
        try:
            dirs += [os.path.join(root, x) for x in os.listdir(root) if os.path.isdir(os.path.join(root, x))]
        except Exception:
            pass
        for d in dirs:
            f = os.path.join(d, "filament_data.json")
            if os.path.isfile(f) and os.path.normcase(d) != os.path.normcase(data_dir()):
                try:
                    with open(f, encoding="utf-8") as fh:
                        n = len(json.load(fh).get("spools", []))
                    found.append((n, os.path.getmtime(f), f))
                except Exception:
                    pass
    found = [x for x in found if x[0] > 0]
    return max(found)[2] if found else None


def migrate_data():
    """Einmalig: Daten, die noch neben der EXE liegen, in den festen Ordner übernehmen."""
    import shutil
    new_dir = data_dir()
    if os.path.normcase(os.path.abspath(new_dir)) == os.path.normcase(os.path.abspath(app_dir())):
        return
    try:
        os.makedirs(new_dir, exist_ok=True)
        new = os.path.join(new_dir, "filament_data.json")
        old = os.path.join(app_dir(), "filament_data.json")
        if not os.path.exists(new) and not os.path.exists(old):
            old = find_old_data() or old
        if not os.path.exists(new) and os.path.exists(old):
            shutil.copy2(old, new)
            ob, nb = os.path.join(os.path.dirname(old), "Backups"), os.path.join(new_dir, "Backups")
            if os.path.isdir(ob) and not os.path.exists(nb):
                shutil.copytree(ob, nb)
    except Exception:
        pass


migrate_data()
DATA_FILE = os.path.join(data_dir(), "filament_data.json")


def asset(name):
    """Bilder liegen im Ordner 'assets' (in der EXE eingebettet)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


def load_image(name):
    try:
        return tk.PhotoImage(file=asset(name))
    except Exception:
        return None
INBOX = os.path.join(data_dir(), "Slicer-Eingang")          # hierhin legt der Slicer jeden Druck (Post-Processing)
INBOX_DONE = os.path.join(INBOX, "erledigt")


def today():
    return date.today().isoformat()


def now_ms():
    return int(time.time() * 1000)


def new_uid():
    return uuid.uuid4().hex[:16]


def _rec_hash(r):
    return json.dumps({k: v for k, v in r.items() if k not in ("mtime", "remaining_g")}, sort_keys=True, ensure_ascii=False)


def merge_docs(a, b):
    """Führt zwei Datenstände zusammen (PC + Handy). Pro Spule / Verlaufseintrag gewinnt die neuere Änderung,
    Löschungen werden beachtet. Muss exakt der Logik in docs/app.js entsprechen."""
    if not b:
        return copy.deepcopy(a)
    if not a:
        return copy.deepcopy(b)
    deleted = dict(a.get("deleted", {}))
    for k, v in b.get("deleted", {}).items():
        deleted[k] = max(deleted.get(k, 0), v)

    def merge_list(la, lb):
        m = {}
        for r in list(la) + list(lb):
            u = r.get("uid")
            if u and (u not in m or r.get("mtime", 0) > m[u].get("mtime", 0)):
                m[u] = r
        return [copy.deepcopy(r) for u, r in m.items() if deleted.get(u, 0) < r.get("mtime", 0)]

    spools = merge_list(a.get("spools", []), b.get("spools", []))
    history = merge_list(a.get("history", []), b.get("history", []))
    queue = merge_list(a.get("queue", []), b.get("queue", []))
    queue.sort(key=lambda q: (q.get("t", 0), q.get("uid", "")))
    orders = merge_list(a.get("orders", []), b.get("orders", []))
    orders.sort(key=lambda o: (o.get("t", 0), o.get("uid", "")))
    jobs = merge_list(a.get("jobs", []), b.get("jobs", []))
    jobs.sort(key=lambda o: (o.get("t", 0), o.get("uid", "")))
    newer = a if a.get("extra_mtime", 0) >= b.get("extra_mtime", 0) else b
    # doppelte Spulen-Nummern (auf zwei Geräten gleichzeitig angelegt) eindeutig machen
    spools.sort(key=lambda r: (r.get("id", 0), r.get("uid", "")))
    used, top_id = set(), max([r.get("id", 0) for r in spools], default=0)
    for r in spools:
        if r.get("id") in used:
            top_id += 1
            r["id"] = top_id
            for h in history:
                if h.get("spool_uid") == r["uid"]:
                    h["spool_id"] = top_id
        used.add(r.get("id"))
    spools.sort(key=lambda r: (r.get("id", 0), r.get("uid", "")))
    history.sort(key=lambda h: (-h.get("t", 0), h.get("uid", "")))
    return {"v": 1, "spools": spools, "history": history, "queue": queue, "orders": orders, "jobs": jobs, "deleted": deleted,
            "memory": copy.deepcopy(newer.get("memory", {})), "custom_brands": list(newer.get("custom_brands", [])),
            "min_stock": copy.deepcopy(newer.get("min_stock", [])),
            "fach_off": list(newer["fach_off"] if "fach_off" in newer else
                             (b if newer is a else a).get("fach_off", DEFAULT_SETTINGS["fach_off"])),
            "kallax_layout": newer.get("kallax_layout") or (b if newer is a else a).get("kallax_layout") or "quer",
            "inv": copy.deepcopy(newer.get("inv") or (b if newer is a else a).get("inv") or {}),
            "cfg": copy.deepcopy(newer.get("cfg") or (b if newer is a else a).get("cfg") or {}),
            "extra_mtime": max(a.get("extra_mtime", 0), b.get("extra_mtime", 0)),
            "next_id": max(a.get("next_id", 1), b.get("next_id", 1), top_id + 1)}


def recompute_rest(spools, history):
    """Restmenge = Stand beim letzten Wiegen/Anlegen minus alle Drucke danach (so geht beim Sync nichts verloren)."""
    for s in spools:
        used = sum(h.get("grams", 0) for h in history
                   if h.get("spool_uid") == s.get("uid") and h.get("t", 0) > s.get("base_time", 0))
        s["remaining_g"] = max(s.get("base_g", 0) - used, 0)


# ----------------------------------------------------------------- Mindestbestand
def rule_name(r):
    return " ".join(x for x in [r.get("brand", ""), r.get("material", ""), r.get("color", "")] if x)


def rule_match(r, s):
    return ((s.get("material", "").lower() == r.get("material", "").lower()) and
            (s.get("color_name", "").strip().lower() == r.get("color", "").strip().lower()) and
            (not r.get("brand") or s.get("brand", "").lower() == r["brand"].lower()))


def min_stock_status(store):
    """[(Regel, vorhandene Spulen, fehlende Spulen)] – zählt Spulen mit mehr als der Warnmenge."""
    low = store.settings["low_threshold_g"]
    out = []
    for r in store.settings.get("min_stock", []):
        have = sum(1 for s in store.spools if rule_match(r, s) and s.get("remaining_g", 0) > low)
        out.append((r, have, max(0, int(r.get("count", 1)) - have)))
    return out


# ----------------------------------------------------------------- Erfolge
def achievements(store):
    """(Titel, Beschreibung, erreicht, Fortschritt) – wird aus den Daten berechnet, nichts extra gespeichert."""
    h, sp = store.history, store.spools
    g = sum(x.get("grams", 0) for x in h)
    n = len(h)
    mats = {(x.get("material") or "").upper().split()[0] for x in h if x.get("material")}
    cols = {(store.by_uid(x.get("spool_uid")) or {}).get("color_name", "").lower() for x in h} - {""}
    longest = max([x.get("hours", 0) for x in h], default=0)
    alive = [s for s in sp if s.get("remaining_g", 0) > 0]
    cost = sum(hist_cost(x) for x in h)
    return [
        ("Erster Druck", "Einen Druck gebucht", n >= 1, f"{n}/1"),
        ("Fleißige Ente", "10 Drucke", n >= 10, f"{n}/10"),
        ("Druck-Maschine", "100 Drucke", n >= 100, f"{n}/100"),
        ("Erstes Kilo", "1 kg verdruckt", g >= 1000, fmt_g(g)),
        ("Fünf Kilo", "5 kg verdruckt", g >= 5000, fmt_g(g)),
        ("Zehn Kilo verdruckt", "10 kg verdruckt", g >= 10000, fmt_g(g)),
        ("Regenbogen", "5 verschiedene Farben", len(cols) >= 5, f"{len(cols)}/5"),
        ("Materialprofi", "3 verschiedene Materialien", len(mats) >= 3, f"{len(mats)}/3"),
        ("Nachtschicht", "Ein Druck über 10 Stunden", longest >= 10, fmt_h(longest) if longest else ""),
        ("Sammler", "10 Spulen im Lager", len(alive) >= 10, f"{len(alive)}/10"),
        ("Ordnung muss sein", "Alle Spulen im Regal einsortiert", len(alive) >= 3 and all(s.get("fach") for s in alive), ""),
        ("Spar-Ente", "Ø unter 1 € pro Druck (ab 10 Drucken)", n >= 10 and cost / n < 1, ""),
        ("Pechvogel", "Ersten Fehldruck erfasst", any(x.get("failed") for x in h), ""),
        ("Trockenmeister", "Eine Spule getrocknet", any(s.get("dried") for s in sp), ""),
    ]


# ----------------------------------------------------------------- Kallax-Regal (4 breit × 3 hoch oder 3 breit × 4 hoch)
KALLAX_LAYOUTS = {"quer": ("ABCD", 3), "hoch": ("ABC", 4)}
KALLAX_LAYOUT_NAMES = {"quer": "4 breit × 3 hoch", "hoch": "3 breit × 4 hoch"}
KALLAX_COLS, KALLAX_ROWS = KALLAX_LAYOUTS["quer"]
FAECHER = [f"{c}{r}" for r in range(1, KALLAX_ROWS + 1) for c in KALLAX_COLS]


def set_kallax(layout):
    """Regal-Ausrichtung umstellen. Spalten heißen A, B, C (, D), Reihen 1, 2, 3 (, 4) von oben."""
    global KALLAX_COLS, KALLAX_ROWS
    KALLAX_COLS, KALLAX_ROWS = KALLAX_LAYOUTS.get(layout, KALLAX_LAYOUTS["quer"])
    FAECHER[:] = [f"{c}{r}" for r in range(1, KALLAX_ROWS + 1) for c in KALLAX_COLS]


# Plätze direkt am Drucker: Kobra 4 (ACE Pro + Halter) und Bambu Lab P1S (AMS + Halter)
PRINTER_SLOTS = ["ACE 1", "ACE 2", "ACE 3", "ACE 4", "Halter", "AMS 1", "AMS 2", "AMS 3", "AMS 4", "P1S Halter"]


def is_printer_slot(f):
    return f in PRINTER_SLOTS


def slot_title(f):
    if f == "Halter":
        return "Spulenhalter am Kobra 4"
    if f == "P1S Halter":
        return "Spulenhalter am P1S"
    if is_printer_slot(f):
        return f"{'AMS (P1S)' if f.startswith('AMS') else 'ACE Pro'} – Fach {f[-1]}"
    return f"Fach {f}"


def place_spool(store, s, place):
    """Spule an einen Platz legen. Am Drucker passt nur eine Spule pro Platz –
    die Spule, die dort lag, kommt zurück in ihr altes Kallax-Fach (oder ein freies)."""
    old = s.get("fach", "")
    if place == old:
        return None
    if is_printer_slot(place) and old and not is_printer_slot(old):
        s["fach_prev"] = old
    s["fach"] = place
    back = None
    if is_printer_slot(place):
        for o in store.spools:
            if o is not s and o.get("fach") == place and o.get("remaining_g", 0) > 0:
                back = o
                prev = o.get("fach_prev", "")
                cap = int(store.settings.get("fach_capacity", 6))
                if prev in FAECHER and prev not in store.settings.get("fach_off", []) and len(fach_spools(store.spools, prev)) < cap:
                    o["fach"] = prev
                else:
                    o["fach"] = suggest_fach(store.spools, o.get("material"), cap, o, store.settings.get("fach_off")) or ""
    return back


def to_shelf(store, s):
    """Spule vom Drucker zurück ins Regal."""
    cap = int(store.settings.get("fach_capacity", 6))
    prev = s.get("fach_prev", "")
    if prev in FAECHER and prev not in store.settings.get("fach_off", []) and len(fach_spools(store.spools, prev)) < cap:
        s["fach"] = prev
    else:
        s["fach"] = suggest_fach(store.spools, s.get("material"), cap, s, store.settings.get("fach_off")) or ""
    return s["fach"]


def fach_spools(spools, fach):
    return [s for s in spools if s.get("fach") == fach and s.get("remaining_g", 0) > 0 and not s.get("ordered")]


def active_faecher(off):
    """Fächer, die als Lager genutzt werden (abgeschaltete sind ausgegraut)."""
    off = set(off or [])
    return [f for f in FAECHER if f not in off]


def suggest_fach(spools, material, capacity, exclude=None, off=None):
    """Freies Fach vorschlagen – am liebsten neben gleichem Material, sonst das leerste."""
    mat = (material or "").upper().split()[0] if material else ""
    best, best_score = None, None
    for f in active_faecher(off):
        inside = [s for s in fach_spools(spools, f) if s is not exclude]
        if len(inside) >= capacity:
            continue
        same = sum(1 for s in inside if mat and s.get("material", "").upper().startswith(mat))
        score = (-same if same else 1, len(inside), FAECHER.index(f))
        if best_score is None or score < best_score:
            best, best_score = f, score
    return best


class Store:
    def __init__(self, path):
        self.path = path
        self.spools, self.history, self.handled, self.queue, self.orders = [], [], [], [], []
        self.jobs = []                      # Druckaufträge (vom Handy)
        self.deleted, self.extra_mtime = {}, 0
        self.settings = copy.deepcopy(DEFAULT_SETTINGS)
        self.next_id = 1
        self._snap, self._snap_extra = {}, ""
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.spools = d.get("spools", [])
                self.history = d.get("history", [])
                self.queue = d.get("queue", [])
                self.orders = d.get("orders", [])
                self.jobs = d.get("jobs", [])
                self.handled = d.get("handled_files", [])
                self.deleted = d.get("deleted", {})
                self.extra_mtime = d.get("extra_mtime", 0)
                self.settings.update(d.get("settings", {}))
                self.next_id = d.get("next_id", max([s["id"] for s in self.spools], default=0) + 1)
            except Exception as e:
                messagebox.showerror(APP_NAME, f"Daten konnten nicht geladen werden:\n{e}")
        for k in ("sb_url", "sb_key"):
            if not self.settings.get(k):
                self.settings[k] = DEFAULT_SETTINGS[k]
        t = now_ms()
        for s in self.spools:                       # ältere Daten ergänzen
            s.setdefault("location", "")
            s.setdefault("dried", "")
            s.setdefault("sealed", False)
            s.setdefault("opened", "")
            s.setdefault("added", today())
            s.setdefault("uid", new_uid())
            s.setdefault("mtime", t)
            if "base_g" not in s:
                s["base_g"], s["base_time"] = s.get("remaining_g", 0), t
        by_id = {s["id"]: s["uid"] for s in self.spools}
        for h in self.history:
            h.setdefault("uid", new_uid())
            h.setdefault("mtime", t)
            if "t" not in h:
                try:
                    h["t"] = int(datetime.strptime(h.get("date", ""), "%Y-%m-%d %H:%M").timestamp() * 1000)
                except ValueError:
                    h["t"] = 0
                h["t"] = min(h["t"], t - 1)          # alte Einträge zählen nicht doppelt
            h.setdefault("spool_uid", by_id.get(h.get("spool_id"), ""))
        if not self.settings.get("neon_init"):      # neues Aussehen einmalig einschalten
            self.settings["neon_init"], self.settings["theme"] = True, "Neon"
        if not self.settings.get("label_init"):     # bestehende Spulen gelten als schon beschriftet
            self.settings["label_init"] = True
            for s in self.spools:
                s.setdefault("label_printed", "vorher")
        if not self.settings.get("maint_init"):     # Wartungsplan einmalig mit Standard-Aufgaben füllen
            self.settings["maint_init"] = True
            hrs = print_hours(self)
            self.settings["maintenance"] = [{"uid": new_uid(), "name": n, "every_h": e, "last_h": hrs, "last_date": ""}
                                            for n, e in DEFAULT_MAINT]
        if "memory" not in self.settings:          # Gedächtnis einmalig aus vorhandenen Spulen aufbauen
            self.settings["memory"] = {}
            for s in self.spools:
                remember(self, s)
        self.recompute()
        self.snapshot()

    # --- Änderungen erkennen (für den Sync)
    def _extra(self):
        return json.dumps([self.settings.get("memory", {}), self.settings.get("custom_brands", []),
                           self.settings.get("min_stock", []), self.settings.get("fach_off", []),
                           self.settings.get("kallax_layout", "quer"), inv_export(self.settings),
                           cfg_export(self.settings)], sort_keys=True)

    def snapshot(self):
        self._snap = {r["uid"]: _rec_hash(r) for r in self.spools + self.history + self.queue + self.orders + self.jobs}
        self._snap_extra = self._extra()

    def stamp(self):
        t, seen = now_ms(), set()
        for r in self.spools + self.history + self.queue + self.orders + self.jobs:
            r.setdefault("uid", new_uid())
            seen.add(r["uid"])
            if self._snap.get(r["uid"]) != _rec_hash(r):
                r["mtime"] = t
        for u in self._snap:
            if u not in seen:
                self.deleted[u] = t
        if self._extra() != self._snap_extra:
            self.extra_mtime = t
        self.snapshot()

    def recompute(self):
        recompute_rest(self.spools, self.history)

    def set_rest(self, s, grams):
        s["base_g"], s["base_time"], s["remaining_g"] = grams, now_ms(), grams

    def save(self):
        self.recompute()
        self.stamp()
        self.write()

    def write(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"spools": self.spools, "history": self.history, "queue": self.queue, "orders": self.orders,
                       "jobs": self.jobs, "handled_files": self.handled[-500:],
                       "deleted": self.deleted, "extra_mtime": self.extra_mtime,
                       "settings": self.settings, "next_id": self.next_id}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    # --- Sync-Dokument
    def doc(self):
        return copy.deepcopy({"v": 1, "spools": self.spools, "history": self.history, "queue": self.queue,
                              "orders": self.orders, "jobs": self.jobs, "deleted": self.deleted,
                              "memory": self.settings.get("memory", {}),
                              "custom_brands": self.settings.get("custom_brands", []),
                              "min_stock": self.settings.get("min_stock", []),
                              "fach_off": self.settings.get("fach_off", []),
                              "kallax_layout": self.settings.get("kallax_layout", "quer"),
                              "inv": inv_export(self.settings),
                              "cfg": cfg_export(self.settings),
                              "extra_mtime": self.extra_mtime, "next_id": self.next_id})

    def apply_doc(self, d):
        self.spools, self.history, self.queue = d["spools"], d["history"], d.get("queue", [])
        self.orders = d.get("orders", [])
        self.jobs = d.get("jobs", [])
        self.deleted, self.extra_mtime = d.get("deleted", {}), d.get("extra_mtime", 0)
        self.settings["memory"] = d.get("memory", {})
        self.settings["custom_brands"] = d.get("custom_brands", [])
        self.settings["min_stock"] = d.get("min_stock", [])
        self.settings["fach_off"] = d.get("fach_off", self.settings.get("fach_off", DEFAULT_SETTINGS["fach_off"]))
        self.settings["kallax_layout"] = d.get("kallax_layout") or self.settings.get("kallax_layout", "quer")
        set_kallax(self.settings["kallax_layout"])
        for k, v in (d.get("inv") or {}).items():
            if k in INV_KEYS:
                self.settings[INV_KEYS[k]] = v
        cfg = d.get("cfg") or {}
        if cfg.get("dry_days"):
            self.settings["dry_days_mat"] = cfg["dry_days"]
        if "flush_g" in cfg:
            self.settings["flush_g"] = cfg["flush_g"]
        if isinstance(cfg.get("learn"), dict):
            self.settings["learn"] = cfg["learn"]
        self.next_id = d.get("next_id", self.next_id)
        self.recompute()
        self.snapshot()
        self.write()

    def get(self, sid):
        return next((s for s in self.spools if s["id"] == sid), None)

    def by_uid(self, uid):
        return next((s for s in self.spools if s.get("uid") == uid), None)

    def new_id(self):
        i = max(self.next_id, max([s["id"] for s in self.spools], default=0) + 1)
        self.next_id = i + 1
        return i

    def locations(self):
        return sorted({s.get("location", "") for s in self.spools if s.get("location")} | {"im Drucker"})


# ----------------------------------------------------------------- Helfer
def num(text, default=None):
    try:
        return float(str(text).replace(",", ".").strip())
    except (ValueError, TypeError):
        return default


def html_esc(v):
    return (str(v or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def fmt_g(g):
    return f"{g:,.0f} g".replace(",", ".")


def fmt_eur(v):
    return f"{v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_h(h):
    m = round(h * 60)
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def spool_label(s):
    return " ".join(x for x in [f"#{s['id']}", s.get("brand", ""), s.get("material", ""), s.get("color_name", "")] if x)


def price_per_g(s):
    w = s.get("net_g") or 0
    return (s.get("price") or 0) / w if w else 0


def hist_cost(h):
    """Kosten eines Drucks: Material + Strom + Maschinenzeit."""
    return h.get("cost_material", 0) + h.get("cost_power", 0) + h.get("cost_machine", 0)


def machine_rate(settings):
    """€ pro Druckstunde für Maschine & Verschleiß – aus Kaufpreis ÷ Nutzungsdauer, sonst der eingetragene Wert."""
    p, life = num(settings.get("printer_price"), 0) or 0, num(settings.get("printer_life_h"), 0) or 0
    return p / life if p > 0 and life > 0 else (num(settings.get("sale_hourly"), 0) or 0)


def print_hours(store):
    return sum(h.get("hours", 0) or 0 for h in store.history) + (num(store.settings.get("printer_hours_offset"), 0) or 0)


def learn_key(s):
    return f"{(s or {}).get('brand', '')}|{(s or {}).get('material', '')}".lower()


def learn_factor(settings, s):
    """Gelernter Faktor echter Verbrauch ÷ Slicer für diese Marke + Material (1 = Slicer stimmt)."""
    x = settings.get("learn", {}).get(learn_key(s))
    return x["f"] if x and x.get("n", 0) >= 1 else 1.0


def learn_from_weigh(store, s, measured):
    """Nach dem Wiegen: vergleichen, was seit dem letzten Wiegen gebucht wurde, mit dem, was wirklich weg ist."""
    hist = [h for h in store.history if h.get("spool_uid") == s.get("uid") and h.get("t", 0) > s.get("base_time", 0)
            and h.get("slicer_g")]
    booked = sum(h["grams"] - h.get("flush_g", 0) for h in hist)
    if booked < 30:
        return None
    other = sum(h["grams"] for h in store.history if h.get("spool_uid") == s.get("uid")
                and h.get("t", 0) > s.get("base_time", 0) and not h.get("slicer_g"))
    real = s.get("base_g", 0) - measured - other - sum(h.get("flush_g", 0) for h in hist)
    ratio = real / booked
    if not 0.6 < ratio < 1.6:
        return None                                     # eher ein Tippfehler oder Spule falsch gewogen
    applied = booked / max(sum(h["slicer_g"] for h in hist), 0.1)
    est = applied * ratio                               # echter Verbrauch ÷ Slicer-Angabe
    L = store.settings.setdefault("learn", {})
    k = learn_key(s)
    old = L.get(k)
    f = est if not old else old["f"] * 0.5 + est * 0.5
    L[k] = {"f": round(f, 4), "n": (old or {}).get("n", 0) + 1, "d": today()}
    return f


def dry_limit(s, settings):
    m = (s.get("material") or "").upper()
    table = settings.get("dry_days_mat") or {}
    for k in sorted(table, key=len, reverse=True):
        if m.startswith(k.upper()):
            return int(num(table[k], 30) or 30)
    return settings["dry_days_sensitive"] if is_sensitive(s.get("material")) else settings["dry_days_normal"]


def stars(n):
    n = int(n or 0)
    return "★" * n + "☆" * (5 - n) if n else ""


# ----------------------------------------------------------------- Produktseite auslesen
COLOR_WORDS = [  # (Suchwörter, Name, Farbe)
    (("schwarz", "black"), "Schwarz", "#1b1b1b"), (("weiß", "weiss", "white"), "Weiß", "#f4f4f4"),
    (("grau", "grey", "gray"), "Grau", "#8a8a8a"), (("silber", "silver"), "Silber", "#c0c0c0"),
    (("gold",), "Gold", "#d4af37"), (("rot", "red"), "Rot", "#d32f2f"), (("blau", "blue"), "Blau", "#1e5bd8"),
    (("türkis", "turquoise", "cyan"), "Türkis", "#17b8b0"), (("grün", "gruen", "green"), "Grün", "#2e9b3a"),
    (("gelb", "yellow"), "Gelb", "#f5d000"), (("orange",), "Orange", "#f57c00"), (("lila", "violett", "purple", "violet"), "Lila", "#7b3fb5"),
    (("pink", "rosa"), "Pink", "#ec5fa8"), (("braun", "brown"), "Braun", "#6d4c35"), (("beige", "creme", "cream"), "Beige", "#e6d3b0"),
    (("transparent", "clear", "natur", "natural"), "Transparent", "#e8eef2"),
]


def _ld_products(html):
    out = []
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                t = x.get("@type")
                if t == "Product" or (isinstance(t, list) and "Product" in t):
                    out.append(x)
                stack.extend(v for v in x.values() if isinstance(v, (dict, list)))
            elif isinstance(x, list):
                stack.extend(x)
    return out


def guess_product(title, brands):
    """Marke, Material, Farbe und Gewicht aus einem Produktnamen erraten."""
    t = " " + re.sub(r"[^\w+.,ÄÖÜäöüß-]+", " ", title or "").lower() + " "
    d = {}
    b = [x for x in brands if re.search(r"(?<![\w])" + re.escape(x.lower()) + r"(?![\w])", t)]
    if b:
        d["brand"] = max(b, key=len)
    if re.search(r"\bpla\s*\+|\bpla plus\b|\bpla pro\b", t):
        d["material"] = "PLA+"
    else:
        m = [x for x in MATERIALS if x != "Sonstiges" and re.search(r"(?<![\w])" + re.escape(x.lower()) + r"(?![\w])", t)]
        if m:
            d["material"] = max(m, key=len)
        if d.get("material", "").startswith("PLA") and d["material"] == "PLA":
            for words, mat in ((("matt", "matte"), "PLA Matte"), (("silk", "seide", "seiden"), "PLA Silk"),
                               (("high speed", "hyper", "rapid", "hs"), "PLA High Speed"), (("glow", "leucht"), "PLA Glow")):
                if any(f" {w}" in t for w in words):
                    d["material"] = mat
                    break
    hits = [(t.find(f" {w}"), name, hx) for words, name, hx in COLOR_WORDS for w in words if f" {w}" in t]
    if hits:
        hits.sort()
        d["color_name"], d["color"] = hits[0][1], hits[0][2]
        if len({h[1] for h in hits}) >= 2 and any(w in t for w in ("dual", "zweifarb", "tri", "rainbow", "regenbogen", "gradient", "verlauf")):
            d["color2"] = next(h[2] for h in hits if h[1] != d["color_name"])
            d["color_name"] += "/" + next(h[1] for h in hits if h[1] != d["color_name"])
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*kg\b", t)
    if m:
        d["net_g"] = float(m.group(1).replace(",", ".")) * 1000
    else:
        m = re.search(r"\b(\d{3,4})\s*g\b", t)
        if m and 200 <= int(m.group(1)) <= 5000:
            d["net_g"] = float(m.group(1))
    return d


def product_from_url(url, brands):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                               "(KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept-Language": "de-DE,de;q=0.9"})
    with urllib.request.urlopen(req, timeout=15) as r:
        html = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "ignore")
    title, price, brand, color, ean = "", None, "", "", ""
    for p in _ld_products(html):
        title = title or str(p.get("name") or "")
        b = p.get("brand")
        brand = brand or (b.get("name", "") if isinstance(b, dict) else str(b or ""))
        color = color or str(p.get("color") or "")
        ean = ean or str(p.get("gtin13") or p.get("gtin") or p.get("ean") or "")
        offers = p.get("offers")
        for o in (offers if isinstance(offers, list) else [offers]):
            if isinstance(o, dict) and price is None:
                v = o.get("price") or o.get("lowPrice")
                if v is not None:
                    price = num(str(v))
    if not title:
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', html, re.I) or \
            re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
        title = m.group(1).strip() if m else ""
    if price is None:
        m = re.search(r'(?:product:price:amount|itemprop=["\']price)["\'][^>]*content=["\']([\d.,]+)', html, re.I)
        if m:
            price = num(m.group(1).replace(",", ".") if m.group(1).count(",") == 1 and "." not in m.group(1) else m.group(1).replace(",", ""))
    import html as _html
    title = _html.unescape(re.sub(r"\s+", " ", title))
    if not title and price is None:
        return None
    d = guess_product(f"{brand} {title} {color}", brands)
    if brand:
        known = next((b for b in brands if b.lower() == brand.lower()), None)
        d["brand"] = known or brand
    if price:
        d["price"] = round(price, 2)
    if len(re.sub(r"\D", "", ean)) >= 8:
        d["ean"] = re.sub(r"\D", "", ean)
    d["title"], d["shop_url"] = title, url
    return d


# ----------------------------------------------------------------- Verkaufen
def sale_price(settings, spool, grams, hours, more=()):
    """Preisvorschlag pro Stück: Filament + Strom + Fehldruck-Aufschlag + Druckstunden, dann Gewinnaufschlag.
    more: weitere Rollen [(spool, Gramm)] bei mehrfarbigen Drucken."""
    mat = grams * (price_per_g(spool) if spool else 0.02) + sum(g * (price_per_g(s) if s else 0.02) for s, g in more)
    power = hours * settings.get("printer_watts", 120) / 1000 * settings.get("power_price_kwh", 0.35)
    base = (mat + power) * (1 + settings.get("failure_markup_pct", 0) / 100)
    machine = hours * machine_rate(settings)
    total = (base + machine) * (1 + settings.get("sale_profit_pct", 0) / 100)
    return {"material": mat, "power": power, "machine": machine, "cost": base + machine,
            "price": round(total * 2 + 0.4999) / 2 if total > 0 else 0}     # auf 50 Cent aufrunden


INV_KEYS = {"name": "inv_name", "address": "inv_address", "contact": "inv_contact",
            "small": "inv_small_business", "profit": "sale_profit_pct", "hourly": "sale_hourly"}


def inv_export(settings):
    """Absender & Verkaufsrechner – wird mit dem Handy synchronisiert."""
    d = {k: settings.get(v, DEFAULT_SETTINGS[v]) for k, v in INV_KEYS.items()}
    d["hourly"] = round(machine_rate(settings), 4)
    return d


def cfg_export(settings):
    """Einstellungen, die auch die Handy-App braucht."""
    return {"dry_days": settings.get("dry_days_mat", {}), "flush_g": settings.get("flush_g", 0),
            "learn": settings.get("learn", {})}


def next_invoice_no(orders, counter=1, year=None):
    """Nächste freie Rechnungsnummer JJJJ-NNN – berücksichtigt auch Rechnungen vom Handy."""
    year = year or date.today().year
    used = [int(m.group(1)) for o in orders
            for m in [re.fullmatch(rf"{year}-(\d+)", str(o.get("invoice_no", "")))] if m]
    return f"{year}-{max([int(counter or 1)] + [u + 1 for u in used]):03d}"


def next_offer_no(orders, year=None):
    """Nächste Angebotsnummer A-JJJJ-NNN."""
    year = year or date.today().year
    used = [int(m.group(1)) for o in orders
            for m in [re.fullmatch(rf"A-{year}-(\d+)", str(o.get("offer_no", "")))] if m]
    return f"A-{year}-{max([1] + [u + 1 for u in used]):03d}"


def model_info_from_html(html):
    """Druckprofile aus einer Modellseite (MakerWorld: eingebettete Seitendaten) lesen.
    Ergebnis: {"title": …, "profiles": [{"name", "hours", "grams", "plates"}]} oder None."""
    import html as _html
    title, profiles = "", []
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try:
            data = json.loads(m.group(1))
        except ValueError:
            data = None
        found = []

        def walk(x, depth=0):
            if depth > 12 or found:
                return
            if isinstance(x, dict):
                inst = x.get("instances")
                if isinstance(inst, list) and any(isinstance(i, dict) and "prediction" in i for i in inst):
                    found.append(x)
                    return
                for v in x.values():
                    walk(v, depth + 1)
            elif isinstance(x, list):
                for v in x[:200]:
                    walk(v, depth + 1)
        walk(data)
        if found:
            design = found[0]
            title = str(design.get("title") or "")
            for i in design["instances"]:
                if not isinstance(i, dict):
                    continue
                g = float(i.get("weight") or 0)
                if not g:
                    g = sum(float(f.get("usedG") or f.get("used_g") or 0) for f in (i.get("instanceFilaments") or []) if isinstance(f, dict))
                plates = i.get("plates")
                profiles.append({"name": str(i.get("title") or "Profil"), "hours": float(i.get("prediction") or 0) / 3600,
                                 "grams": round(g, 1), "plates": len(plates) if isinstance(plates, list) else 0})
    if not title:
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', html, re.I)
        title = m.group(1) if m else ""
    title = _html.unescape(title).strip()
    if not profiles and not title:
        return None
    return {"title": title, "profiles": [p for p in profiles if p["hours"] or p["grams"]]}


def fetch_model_info(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                                             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                                               "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return model_info_from_html(r.read(3_000_000).decode("utf-8", "ignore"))


def order_parts(o):
    """Alle Rollen eines Auftrags: [(spool_uid, Gramm pro Stück)] – Hauptfarbe + weitere Farben/Rollen."""
    parts = []
    if o.get("spool_uid") or o.get("grams"):
        parts.append((o.get("spool_uid", ""), float(o.get("grams", 0) or 0)))
    for x in o.get("more") or []:
        if x.get("spool_uid") or x.get("grams"):
            parts.append((x.get("spool_uid", ""), float(x.get("grams", 0) or 0)))
    return parts


def order_grams(o):
    return sum(g for _, g in order_parts(o))


def order_needs(store):
    """{order_uid: (reicht?, fehlende Gramm)} – offene Aufträge der Reihe nach von der Spule abziehen."""
    left = {s["uid"]: s.get("remaining_g", 0) for s in store.spools}
    for q in store.queue:
        left[q["spool_uid"]] = left.get(q["spool_uid"], 0) - q.get("grams", 0)
    out = {}
    for o in store.orders:
        parts = [(u, g) for u, g in order_parts(o) if u]
        if o.get("status") not in ("Offen", "Druckt") or not parts or o.get("booked"):
            continue
        ok, miss = True, 0.0
        for u, g in parts:
            left[u] = left.get(u, 0) - g * max(o.get("qty", 1), 1)
            if left[u] < 0:
                ok, miss = False, miss - left[u]
        out[o["uid"]] = (ok, miss)
    return out


def order_lines(o):
    """Alle Rechnungspositionen eines Auftrags: [(Text, Menge, Einzelpreis)] – Hauptteil + weitere Teile."""
    lines = [(o.get("name") or "3D-Druck", max(o.get("qty", 1) or 1, 1), float(o.get("price", 0) or 0))]
    for x in o.get("extras") or []:
        if (x.get("name") or "").strip() or x.get("price"):
            lines.append((x.get("name") or "Teil", max(x.get("qty", 1) or 1, 1), float(x.get("price", 0) or 0)))
    return lines


def order_total(o):
    """Gesamtbetrag inkl. weiterer Teile, Versand und Rabatt."""
    t = sum(q * p for _, q, p in order_lines(o)) + float(o.get("shipping", 0) or 0) - float(o.get("discount", 0) or 0)
    return round(max(t, 0), 2)


def customers(store):
    """[(Name, Anzahl Aufträge, Summe, offen)] – aus den Aufträgen berechnet."""
    c = {}
    for o in store.orders:
        n = (o.get("customer") or "").strip() or "(ohne Name)"
        x = c.setdefault(n, [0, 0.0, 0.0, []])
        total = 0 if o.get("status") == "Angebot" else order_total(o)     # Angebote zählen noch nicht
        x[0] += 1
        x[1] += total
        if not o.get("paid"):
            x[2] += total
        x[3].append(o.get("name", ""))
    return sorted(((n, v[0], v[1], v[2], v[3]) for n, v in c.items()), key=lambda r: r[0].lower())


# ----------------------------------------------------------------- Backup & Updates
def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


def daily_backup(store):
    """Einmal pro Tag eine Kopie der Daten in den Ordner 'Backups' legen (die letzten N bleiben)."""
    st = store.settings
    if not st.get("backup_enabled", True) or st.get("backup_last") == today() or not os.path.exists(store.path):
        return None
    folder = os.path.join(data_dir(), "Backups")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, f"filament_data_{today()}.json")
    with open(store.path, "rb") as a, open(target, "wb") as b:
        b.write(a.read())
    old = sorted(x for x in os.listdir(folder) if x.startswith("filament_data_") and x.endswith(".json"))
    for x in old[:-max(int(st.get("backup_keep", 14)), 1)]:
        try:
            os.remove(os.path.join(folder, x))
        except OSError:
            pass
    st["backup_last"] = today()
    return target


def check_update():
    """Neueste Version auf GitHub → (Version, Download-URL der EXE) oder None."""
    req = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": APP_NAME})
    with urllib.request.urlopen(req, timeout=10) as r:
        d = json.loads(r.read().decode("utf-8"))
    m = re.search(r"(\d+(?:\.\d+)+)", d.get("name", ""))
    if not m:
        return None
    assets = d.get("assets", [])
    url = next((a["browser_download_url"] for a in assets if a.get("name", "").lower() == "filament-manager.exe"), "") or \
        next((a["browser_download_url"] for a in assets if a.get("name", "").lower().endswith(".exe") and "setup" not in a.get("name", "").lower()), "")
    return m.group(1), url


def bar(pct, width=12):
    pct = max(0, min(1, pct))
    full = round(pct * width)
    return "█" * full + "░" * (width - full) + f" {pct * 100:3.0f} %"


def is_sensitive(material):
    m = (material or "").upper()
    return any(m.startswith(x) for x in SENSITIVE)


def dry_status(s, settings):
    """(Tage seit trocken/geöffnet, überfällig?) – eingeschweißte Spulen zählen nicht."""
    if s.get("sealed"):
        return 0, False
    ref = s.get("dried") or s.get("opened") or s.get("added") or today()
    try:
        days = (date.today() - date.fromisoformat(ref)).days
    except ValueError:
        days = 0
    limit = dry_limit(s, settings)
    return days, days > limit and s.get("remaining_g", 0) > 0


def hex_rgb(h):
    h = (h or "").strip().lstrip("#")
    if len(h) >= 6:
        try:
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            pass
    return None


# ----------------------------------------------------------------- Slicer-Dateien lesen
def parse_duration(text):
    total = 0.0
    for n, unit in re.findall(r"(\d+(?:\.\d+)?)\s*([dhms])", text.lower()):
        total += float(n) * {"d": 24, "h": 1, "m": 1 / 60, "s": 1 / 3600}[unit]
    return total


def _sum_numbers(text):
    return sum(float(x) for x in re.findall(r"\d+(?:\.\d+)?", text))


def parse_gcode_text(t):
    """Liest Metadaten von PrusaSlicer, OrcaSlicer, Anycubic Slicer Next, Bambu Studio, Cura, Simplify3D."""
    r = {}
    m = re.search(r";\s*(?:total\s+)?filament (?:used|weight) \[g\]\s*[=:]\s*([\d.,\s]+)", t, re.I)
    if m:
        r["grams"] = _sum_numbers(m.group(1).replace(",", " "))
    m = re.search(r";\s*Plastic weight:\s*([\d.]+)\s*g", t, re.I) if "grams" not in r else None
    if m:
        r["grams"] = float(m.group(1))
    m = re.search(r";\s*filament used \[mm\]\s*[=:]\s*([\d.,\s]+)", t, re.I)
    if m:
        r["length_mm"] = _sum_numbers(m.group(1).replace(",", " "))
    else:
        m = re.search(r";\s*Filament used:\s*([\d.,\s]+)m", t, re.I)           # Cura (Meter)
        if m:
            r["length_mm"] = _sum_numbers(m.group(1).replace(",", " ")) * 1000
        else:
            m = re.search(r";\s*Filament length:\s*([\d.]+)\s*mm", t, re.I)    # Simplify3D
            if m:
                r["length_mm"] = float(m.group(1))

    for pat in (r";\s*total estimated time\s*[:=]\s*([^;\n]+)",
                r";\s*estimated printing time \(normal mode\)\s*=\s*([^\n]+)",
                r";\s*Build time:\s*([^\n]+)"):
        m = re.search(pat, t, re.I)
        if m:
            h = parse_duration(m.group(1).replace("hours", "h").replace("hour", "h").replace("minutes", "m").replace("minute", "m"))
            if h:
                r["hours"] = h
                break
    if "hours" not in r:
        m = re.search(r";\s*(?:PRINT\.)?TIME:\s*(\d+)", t)                       # Cura (Sekunden)
        if m:
            r["hours"] = int(m.group(1)) / 3600

    m = re.search(r";\s*total filament changes?\s*[=:]\s*(\d+)", t, re.I) or \
        re.search(r";\s*filament change times\s*[=:]\s*(\d+)", t, re.I)
    if m:
        r["changes"] = int(m.group(1))                                         # Farbwechsel (ACE Pro / AMS)
    m = re.search(r";\s*filament_type\s*=\s*([^\n;]+)", t, re.I)
    if m:
        r["material"] = m.group(1).strip()
    m = re.search(r";\s*filament_colou?r\s*=\s*(#[0-9a-fA-F]{6})", t, re.I)
    if m:
        r["color"] = m.group(1)
    m = re.search(r";\s*filament_density\s*=\s*([\d.]+)", t, re.I)
    if m and float(m.group(1)) > 0:
        r["density"] = float(m.group(1))
    m = re.search(r";\s*filament_diameter\s*=\s*([\d.]+)", t, re.I)
    if m:
        r["diameter"] = float(m.group(1))
    if re.search(r"OrcaSlicer|Anycubic", t):
        r["slicer"] = "Orca / Anycubic Slicer"
    elif "PrusaSlicer" in t:
        r["slicer"] = "PrusaSlicer"
    elif "BambuStudio" in t:
        r["slicer"] = "Bambu Studio"
    elif ";FLAVOR:" in t or "Cura" in t:
        r["slicer"] = "Cura"
    return r


def read_head_tail(f, head=262144, tail=524288):
    f.seek(0, 2)
    size = f.tell()
    f.seek(0)
    if size <= head + tail:
        return f.read().decode("utf-8", "ignore")
    a = f.read(head)
    f.seek(size - tail)
    return (a + b"\n" + f.read()).decode("utf-8", "ignore")


EST = {"infill": 0.15, "shell_mm": 1.2, "rate": 8, "overhead": 1.2}    # wie in der Handy-App


def mesh_stats(tris):
    """Volumen (mm³) und Oberfläche (mm²) aus Dreiecken [(ax,ay,az,bx,…,cz), …]."""
    vol = area = 0.0
    for ax, ay, az, bx, by, bz, cx, cy, cz in tris:
        vol += (ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)) / 6
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        area += math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2) / 2
    return abs(vol), area


def estimate_from_mesh(vol, area, density=1.24):
    """Schätzung ohne Slicer: Wände + 15 % Füllung → Gramm und ca. Druckzeit."""
    v = vol / 1000
    shell = min(v, area / 100 * EST["shell_mm"] / 10)
    used = shell + (v - shell) * EST["infill"]
    hours = used * 1000 / EST["rate"] / 3600 * EST["overhead"] + (0.1 if used > 0 else 0)
    return {"grams": round(used * density, 1), "hours": hours, "estimate": True}


def stl_tris(data):
    import struct
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if n and len(data) == 84 + n * 50:                                   # binäre STL
            return [struct.unpack_from("<9f", data, 84 + i * 50 + 12) for i in range(n)]
    pts = [tuple(map(float, m)) for m in re.findall(rb"vertex\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)", data)]
    if not pts:
        raise ValueError("STL-Datei konnte nicht gelesen werden")
    return [pts[i] + pts[i + 1] + pts[i + 2] for i in range(0, len(pts) - 2, 3)]


def model_tris(xml):
    """Dreiecke aus einer 3MF-Modelldatei (3D/3dmodel.model)."""
    out = []
    for mesh in re.split(r"<mesh[\s>]", xml)[1:]:
        v = [tuple(map(float, m)) for m in re.findall(r'<vertex\s+x="([-\d.eE+]+)"\s+y="([-\d.eE+]+)"\s+z="([-\d.eE+]+)"', mesh)]
        for a, b, c in re.findall(r'<triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"', mesh):
            a, b, c = int(a), int(b), int(c)
            if max(a, b, c) < len(v):
                out.append(v[a] + v[b] + v[c])
    return out


def estimate_stl(name, data):
    r = estimate_from_mesh(*mesh_stats(stl_tris(data)))
    r["name"] = re.sub(r"\.stl$", "", os.path.basename(name), flags=re.I)
    return r


def parse_slicer_files(path):
    """Eine Slicer-Datei oder ein ZIP-Ordner mit mehreren 3MF/G-Code-Dateien → Liste von Ergebnissen."""
    if path.lower().endswith(".stl"):
        with open(path, "rb") as f:
            return [estimate_stl(path, f.read())]
    if not path.lower().endswith(".zip"):
        return [parse_slicer_file(path)]
    import tempfile
    out, errs, est = [], [], []
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as tmp:
        for n in z.namelist():
            base = os.path.basename(n)
            if n.startswith("__MACOSX") or not base:
                continue
            if base.lower().endswith(".stl"):
                try:
                    est.append(estimate_stl(base, z.read(n)))
                except Exception as e:
                    errs.append(f"{base}: {e}")
                continue
            if not re.search(r"\.(3mf|gcode|gco|g)$", base, re.I):
                continue
            dest = os.path.join(tmp, f"{len(out) + len(errs)}_{base}")
            with z.open(n) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
            try:
                r = parse_slicer_file(dest)
                r["name"] = re.sub(r"^\d+_", "", r["name"], count=1)
                out.append(r)
            except Exception as e:
                errs.append(f"{base}: {e}")
    res = out or est                          # echte Slicer-Daten haben Vorrang vor Schätzungen
    if not res:
        raise ValueError(errs[0] if errs else "Im ZIP wurde keine 3MF-, G-Code- oder STL-Datei gefunden.")
    return res


def slicer_filaments(gcode="", info_xml="", single=False):
    """Verbrauch pro Filament/Farbe: [{"material", "color", "grams"}] – aus 3MF slice_info bzw. G-Code-Kopf.
    Nur bei mehreren Farben (single=True: auch eine einzelne)."""
    out = {}
    for attrs in re.findall(r"<filament\b([^>]*)>", info_xml or ""):
        a = dict(re.findall(r'(\w+)="([^"]*)"', attrs))
        g = float(a.get("used_g") or 0)
        if g <= 0:
            continue
        k = a.get("id") or str(len(out))
        x = out.setdefault(k, {"material": a.get("type", ""), "color": a.get("color", "")[:7], "grams": 0.0})
        x["grams"] += g
    if not out and gcode:
        m = re.search(r";\s*(?:total\s+)?filament used \[g\]\s*[=:]\s*([^\n]+)", gcode, re.I)
        vals = [float(v) for v in re.findall(r"[\d.]+", m.group(1))] if m else []
        cm = re.search(r";\s*(?:filament_colour|extruder_colour)\s*=\s*([^\n]+)", gcode, re.I)
        cols = re.findall(r"#[0-9A-Fa-f]{6}", cm.group(1)) if cm else []
        tm = re.search(r";\s*filament_type\s*=\s*([^\n]+)", gcode, re.I)
        types = [t.strip() for t in re.split(r"[;,]", tm.group(1))] if tm else []
        for i, g in enumerate(vals):
            if g > 0:
                out[str(i)] = {"material": types[i] if i < len(types) else "", "color": cols[i] if i < len(cols) else "", "grams": g}
    lst = sorted(out.values(), key=lambda x: -x["grams"])
    for x in lst:
        x["grams"] = round(x["grams"], 1)
    return lst if len(lst) > 1 or single else []


def set_file_filaments(r, fil):
    """Benutzte Farben in die Datei-Infos übernehmen. Bei nur einer: deren Farbe statt der ersten eingestellten."""
    if len(fil) > 1:
        r["filaments"] = fil
    elif fil:
        for k in ("color", "material"):
            if fil[0].get(k):
                r[k] = fil[0][k]


def match_filaments(spools, filaments):
    """Jeder Farbe aus der Slicer-Datei die passendste Rolle zuordnen (jede Rolle höchstens einmal)."""
    used, out = set(), []
    for f in filaments:
        s = suggest_spool([x for x in spools if x.get("uid") not in used], f)
        if s:
            used.add(s.get("uid"))
        out.append((s, f))
    return out


def parse_slicer_file(path):
    r = {}
    if path.lower().endswith(".3mf"):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            gc = [n for n in names if n.lower().endswith(".gcode")]
            gtext = ""
            if gc:
                with z.open(gc[0]) as f:
                    gtext = f.read().decode("utf-8", "ignore")
                r = parse_gcode_text(gtext)
            info = next((n for n in names if n.lower().endswith("slice_info.config")), None)
            if info:
                x = z.read(info).decode("utf-8", "ignore")
                w = sum(float(v) for v in re.findall(r'key="weight"\s+value="([\d.]+)"', x))   # alle Platten
                if w > 0:
                    r.setdefault("grams", w)
                pr = sum(int(v) for v in re.findall(r'key="prediction"\s+value="(\d+)"', x))
                if pr:
                    r.setdefault("hours", pr / 3600)
                m = re.search(r'<filament[^>]*type="([^"]+)"', x)
                if m:
                    r.setdefault("material", m.group(1))
                m = re.search(r'<filament[^>]*color="(#[0-9A-Fa-f]{6})', x)
                if m:
                    r.setdefault("color", m.group(1))
            fil = slicer_filaments(gtext[:400000] + gtext[-400000:], z.read(info).decode("utf-8", "ignore") if info else "", True)
            set_file_filaments(r, fil)
            if not gc and not info:
                tris = [t for n in names if n.lower().endswith(".model") for t in model_tris(z.read(n).decode("utf-8", "ignore"))]
                if tris:                       # Projekt-3MF ohne Druckdaten → aus dem Modell schätzen
                    r = estimate_from_mesh(*mesh_stats(tris))
                    r["name"] = re.sub(r"\.3mf$", "", os.path.basename(path), flags=re.I)
                    return r
                raise ValueError("Diese 3MF-Datei ist nicht gesliced (Projektdatei ohne Druckdaten).\n"
                                 "Bitte zuerst slicen und als G-Code bzw. „gesliced 3MF“ exportieren.")
    else:
        with open(path, "rb") as f:
            txt = read_head_tail(f)
        r = parse_gcode_text(txt)
        set_file_filaments(r, slicer_filaments(txt, single=True))

    if "grams" not in r and r.get("length_mm"):           # Länge → Gramm umrechnen
        d = r.get("diameter", 1.75)
        dens = r.get("density") or DENSITY.get((r.get("material") or "PLA").upper().split()[0], 1.24)
        r["grams"] = r["length_mm"] / 10 * 3.14159265 * (d / 20) ** 2 * dens
    if not r.get("grams"):
        raise ValueError("In der Datei wurde kein Filamentverbrauch gefunden.")
    name = os.path.basename(path)
    for ext in (".gcode.3mf", ".3mf", ".gcode", ".gco", ".g"):
        if name.lower().endswith(ext):
            name = name[: -len(ext)]
            break
    r["name"] = re.sub(r"^\d{8}-\d{6}__", "", name)
    return r


def suggest_spool(spools, info, fallback=None):
    """Passende Spule zu Material + Farbe aus der Slicer-Datei finden."""
    best, score_best = fallback, 0
    want = hex_rgb(info.get("color"))
    mat = (info.get("material") or "").upper().split()[0] if info.get("material") else ""
    for s in spools:
        if s.get("remaining_g", 0) <= 0:
            continue
        sc = 0
        if mat and (s.get("material", "").upper().startswith(mat)):
            sc += 3
        have = hex_rgb(s.get("color"))
        if want and have:
            dist = sum((a - b) ** 2 for a, b in zip(want, have)) ** 0.5
            sc += 4 if dist < 40 else 2 if dist < 90 else 0
        if "drucker" in s.get("location", "").lower():
            sc += 1
        if is_printer_slot(s.get("fach", "")):
            sc += 2            # steckt gerade am Drucker → sehr wahrscheinlich die benutzte Spule
        if s.get("remaining_g", 0) >= info.get("grams", 0):
            sc += 0.5
        if s.get("sealed"):
            sc -= 2.5          # lieber eine schon offene Spule aufbrauchen
        if sc > score_best:
            best, score_best = s, sc
    return best


# ----------------------------------------------------------------- Slicer-Import (Post-Processing)
def import_command():
    """Befehl, den man im Slicer unter Post-Processing-Skripte einträgt."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --import;'
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return f'"{w if os.path.exists(w) else exe}" "{os.path.abspath(__file__)}" --import;'


def run_import(argv):
    """Wird vom Slicer bei jedem Export / Senden aufgerufen: kopiert den G-Code in den Eingangs-Ordner.
    Verändert den G-Code nicht und beendet sich immer ohne Fehler, damit der Slicer nie blockiert."""
    try:
        src = argv[-1]
        if not os.path.isfile(src):
            return
        out = os.environ.get("SLIC3R_PP_OUTPUT_NAME") or src
        name = re.sub(r'[<>:"/\\|?*]', "_", os.path.basename(out)) or "druck.gcode"
        if not name.lower().endswith(SLICER_EXT):
            name += ".gcode"
        os.makedirs(INBOX, exist_ok=True)
        dst = os.path.join(INBOX, datetime.now().strftime("%Y%m%d-%H%M%S") + "__" + name)
        with open(src, "rb") as fi, open(dst + ".part", "wb") as fo:
            while True:
                chunk = fi.read(1 << 20)
                if not chunk:
                    break
                fo.write(chunk)
        os.replace(dst + ".part", dst)
    except Exception as e:
        try:
            os.makedirs(INBOX, exist_ok=True)
            with open(os.path.join(INBOX, "import_fehler.log"), "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {argv!r}  {e}\n")
        except Exception:
            pass


# ----------------------------------------------------------------- Cloud (Supabase)
class Cloud:
    """Minimaler Supabase-Client: Anmeldung per E-Mail/Passwort, ein Datensatz pro Benutzer."""

    def __init__(self, settings):
        self.st = settings

    def _req(self, method, path, body=None, auth=True, headers=None):
        url = self.st["sb_url"].rstrip("/") + path
        h = {"apikey": self.st["sb_key"], "Content-Type": "application/json"}
        if auth:
            h["Authorization"] = "Bearer " + self.st["sb_access"]
        h.update(headers or {})
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read())
                msg = j.get("msg") or j.get("message") or j.get("error_description")
            except Exception:
                msg = None
            if e.code in (400, 401) and path.startswith("/auth"):
                raise RuntimeError("E-Mail oder Passwort falsch – oder E-Mail noch nicht bestätigt.")
            raise RuntimeError(f"Cloud-Fehler {e.code}" + (f": {msg}" if msg else ""))

    def _take(self, r):
        self.st["sb_access"] = r["access_token"]
        self.st["sb_refresh"] = r["refresh_token"]
        self.st["sb_exp"] = int(time.time()) + int(r.get("expires_in", 3600))
        self.st["sb_uid"] = r.get("user", {}).get("id", self.st.get("sb_uid", ""))

    def login(self, email, password):
        self._take(self._req("POST", "/auth/v1/token?grant_type=password",
                             {"email": email, "password": password}, auth=False))
        self.st["sb_email"] = email

    def ensure(self):
        if not self.st.get("sb_refresh"):
            raise RuntimeError("Nicht angemeldet.")
        if time.time() > self.st.get("sb_exp", 0) - 60:
            self._take(self._req("POST", "/auth/v1/token?grant_type=refresh_token",
                                 {"refresh_token": self.st["sb_refresh"]}, auth=False))

    def pull(self):
        self.ensure()
        rows = self._req("GET", "/rest/v1/filament_sync?select=data")
        return rows[0]["data"] if rows else None

    def push(self, doc):
        self.ensure()
        self._req("POST", "/rest/v1/filament_sync?on_conflict=user_id",
                  {"user_id": self.st["sb_uid"], "data": doc},
                  headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    # --- Dateien an Aufträgen (Supabase Storage, Bucket „auftraege“, Ordner = eigene Benutzer-ID)
    BUCKET = "auftraege"

    def _raw(self, method, path, data=None, ctype="application/octet-stream", extra=None):
        self.ensure()
        h = {"apikey": self.st["sb_key"], "Authorization": "Bearer " + self.st["sb_access"], "Content-Type": ctype}
        h.update(extra or {})
        req = urllib.request.Request(self.st["sb_url"].rstrip("/") + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")
            if e.code in (400, 404) and "ucket" in body:
                raise RuntimeError("Der Datei-Speicher ist in Supabase noch nicht eingerichtet (SQL aus supabase_dateien.sql ausführen).")
            if e.code == 413 or "too large" in body.lower():
                raise RuntimeError("Datei ist zu groß (max. 50 MB).")
            raise RuntimeError(f"Cloud-Fehler {e.code}: {body[:120]}")

    def file_path(self, order_uid, name):
        return f"{self.st['sb_uid']}/{order_uid}/{name}"

    def upload(self, order_uid, local):
        name = safe_filename(os.path.basename(local))
        p = self.file_path(order_uid, name)
        with open(local, "rb") as f:
            data = f.read()
        self._raw("POST", f"/storage/v1/object/{self.BUCKET}/{urllib.parse.quote(p)}", data, extra={"x-upsert": "true"})
        return {"name": name, "path": p, "size": len(data), "date": today()}

    def download(self, path):
        return self._raw("GET", f"/storage/v1/object/authenticated/{self.BUCKET}/{urllib.parse.quote(path)}")

    def remove(self, path):
        self._raw("DELETE", f"/storage/v1/object/{self.BUCKET}", json.dumps({"prefixes": [path]}).encode(), "application/json")


def open_path(p):
    """Datei mit dem passenden Programm öffnen (3MF → Slicer)."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(p)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", p])
        else:
            subprocess.Popen(["xdg-open", p])
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Datei konnte nicht geöffnet werden:\n{e}")


def safe_filename(n):
    n = re.sub(r"[^\w .()\-]", "_", n, flags=re.UNICODE).strip() or "Datei"
    return n[-120:]


def handy_link(settings):
    return (PAGES_URL + "#u=" + urllib.parse.quote(settings.get("sb_url", ""), safe="") +
            "&k=" + urllib.parse.quote(settings.get("sb_key", ""), safe=""))


# ----------------------------------------------------------------- Home Assistant
def ha_push(settings, spools, done):
    url = settings.get("ha_url", "").rstrip("/")
    token = settings.get("ha_token", "").strip()
    if not url or not token:
        done(False, "Home Assistant: URL oder Token fehlt (Einstellungen).")
        return

    def post(entity, state, attrs):
        body = json.dumps({"state": state, "attributes": attrs}).encode("utf-8")
        req = urllib.request.Request(f"{url}/api/states/{entity}", data=body, method="POST",
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as r:
            r.read()

    def run():
        try:
            total = 0
            for s in spools:
                rest = round(s.get("remaining_g", 0))
                total += rest
                days, overdue = dry_status(s, settings)
                post(f"sensor.filament_spule_{s['id']}", rest, {
                    "unit_of_measurement": "g", "state_class": "measurement",
                    "friendly_name": f"Filament {spool_label(s)}", "icon": "mdi:printer-3d-nozzle",
                    "material": s.get("material", ""), "farbe": s.get("color_name", ""),
                    "hersteller": s.get("brand", ""), "lagerort": s.get("location", ""),
                    "prozent": round(100 * rest / (s.get("net_g") or 1)),
                    "trocken_seit_tagen": days, "trocknen_faellig": overdue,
                    "eingeschweisst": bool(s.get("sealed")), "fach": s.get("fach", "")})
            post("sensor.filament_gesamt", total, {
                "unit_of_measurement": "g", "state_class": "measurement",
                "friendly_name": "Filament gesamt", "icon": "mdi:printer-3d", "spulen": len(spools)})
            done(True, f"Home Assistant aktualisiert ({len(spools)} Spulen, {fmt_g(total)} gesamt).")
        except urllib.error.HTTPError as e:
            done(False, "Home Assistant: " + ("Token ungültig (401)." if e.code == 401 else f"HTTP-Fehler {e.code}."))
        except Exception as e:
            done(False, f"Home Assistant nicht erreichbar: {e}")

    threading.Thread(target=run, daemon=True).start()


def dark_titlebar(win, dark):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        v = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v)) == 0:
                break
    except Exception:
        pass


# ----------------------------------------------------------------- Eingabe Stunden + Minuten
class DurationEntry(ttk.Frame):
    """Druckdauer als zwei Felder: [ 1 ] h  [ 20 ] min"""

    def __init__(self, parent, hours=0.0, on_change=None):
        super().__init__(parent)
        self.vh, self.vm = tk.StringVar(), tk.StringVar()
        self.set_hours(hours)
        ttk.Spinbox(self, from_=0, to=999, textvariable=self.vh, width=5).pack(side="left")
        ttk.Label(self, text=" h   ").pack(side="left")
        ttk.Spinbox(self, from_=0, to=59, textvariable=self.vm, width=5, wrap=True).pack(side="left")
        ttk.Label(self, text=" min").pack(side="left")
        if on_change:
            for v in (self.vh, self.vm):
                v.trace_add("write", lambda *_: on_change())

    def hours(self):
        return (num(self.vh.get(), 0) or 0) + (num(self.vm.get(), 0) or 0) / 60

    def set_hours(self, h):
        m = round((h or 0) * 60)
        self.vh.set(str(m // 60) if m else "")
        self.vm.set(str(m % 60) if m else "")


class SearchCombo(ttk.Combobox):
    """Auswahlliste, in die man auch tippen kann – die Liste filtert sich beim Tippen."""

    def __init__(self, parent, values, **kw):
        super().__init__(parent, values=values, **kw)
        self.all_values = list(values)
        self.bind("<KeyRelease>", self._filter)

    def _filter(self, e):
        if e.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        t = self.get().strip().lower()
        hits = [v for v in self.all_values if t in v.lower()] if t else self.all_values
        hits.sort(key=lambda v: (not v.lower().startswith(t), self.all_values.index(v)))
        self["values"] = hits or self.all_values


def all_brands(store):
    used = {s.get("brand", "") for s in store.spools}
    extra = set(store.settings.get("custom_brands", []))
    return by_usage(sorted({b for b in set(BRANDS) | used | extra if b}, key=str.lower), store, "brand")


# ----------------------------------------------------------------- Gedächtnis: was oft benutzt wird
def remember(store, sp):
    """Merkt sich Marke, Material, Lagerort, Preis, Gewichte und Farben einer gespeicherten Spule."""
    mem = store.settings.setdefault("memory", {})

    def inc(group, key, value=None):
        if key in ("", None):
            return
        g = mem.setdefault(group, {})
        if value is None:
            g[key] = g.get(key, 0) + 1
        else:
            sub = g.setdefault(key, {})
            sub[value] = sub.get(value, 0) + 1

    b, m = sp.get("brand", ""), sp.get("material", "")
    inc("brand", b)
    inc("material", m)
    inc("location", sp.get("location", ""))
    if sp.get("price"):
        inc("price", f"{b}|{m}", f"{sp['price']:g}")
        inc("price", b, f"{sp['price']:g}")
        inc("price", "*", f"{sp['price']:g}")
    for grp, field in (("empty", "empty_g"), ("net", "net_g"), ("diameter", "diameter")):
        if sp.get(field):
            inc(grp, b, f"{sp[field]:g}")
            inc(grp, "*", f"{sp[field]:g}")
    if sp.get("color_name") and sp.get("color"):
        mem.setdefault("color", {})[sp["color_name"].strip().lower()] = sp["color"]
    if sp.get("shop_url"):
        shop = mem.setdefault("shop", {})
        shop[f"{b}|{m}|{sp.get('color_name', '')}".lower()] = sp["shop_url"]
        shop[f"{b}|{m}".lower()] = sp["shop_url"]
    for grp, field in (("tn", "temp_nozzle"), ("tb", "temp_bed")):
        if sp.get(field):
            inc(grp, f"{b}|{m}", f"{sp[field]:g}")
            inc(grp, m, f"{sp[field]:g}")


def top(store, group, key=None):
    """Am häufigsten benutzter Wert (oder None)."""
    g = store.settings.get("memory", {}).get(group, {})
    if key is not None:
        g = g.get(key, {})
    return max(g, key=g.get) if g else None


def by_usage(values, store, group):
    """Oft benutzte Einträge nach oben, Rest in der alten Reihenfolge."""
    counts = store.settings.get("memory", {}).get(group, {})
    return sorted(values, key=lambda v: -counts.get(v, 0))


# ----------------------------------------------------------------- Dialoge

def invoice_html(st, o, spool, kind="Rechnung"):
    """Einfache Rechnung (oder Angebot) als HTML – im Browser drucken oder als PDF speichern."""
    offer = kind == "Angebot"
    lines = order_lines(o)
    desc = html_esc(lines[0][0])
    if spool:
        desc += f"<br><small>{html_esc(spool.get('material', ''))} · {html_esc(spool.get('color_name', ''))}</small>"
    sender = "<br>".join(html_esc(x) for x in [st.get("inv_name", "")] + st.get("inv_address", "").split(",") if x.strip())
    contact = html_esc(st.get("inv_contact", ""))
    tax = ("<p>Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</p>" if st.get("inv_small_business") else "")
    paid = (f"<p class='paid'>Bezahlt am {html_esc(o.get('paid_date', ''))} – vielen Dank!</p>" if o.get("paid") else
            "<p>Bitte überweise den Betrag innerhalb von 14 Tagen.</p>")
    if offer:
        paid = "<p>Dieses Angebot gilt 14 Tage. Ich freue mich auf deine Zusage!</p>"
        if o.get("hours"):
            paid = f"<p class='muted'>Geschätzte Druckzeit: {fmt_h(o['hours'] * max(o.get('qty', 1), 1))}</p>" + paid
    if o.get("link"):
        paid = f"<p class='muted'>Modell: {html_esc(o['link'])}</p>" + paid
    no = o.get("offer_no" if offer else "invoice_no", "")
    rows = "".join(f"<tr><td>{desc if i == 0 else html_esc(n)}</td><td>{q}</td><td>{fmt_eur(p)}</td><td>{fmt_eur(q * p)}</td></tr>"
                   for i, (n, q, p) in enumerate(lines))
    if o.get("shipping"):
        rows += f"<tr><td>Versand</td><td></td><td></td><td>{fmt_eur(float(o['shipping']))}</td></tr>"
    if o.get("discount"):
        rows += f"<tr><td>Rabatt</td><td></td><td></td><td>−{fmt_eur(float(o['discount']))}</td></tr>"
    d = o.get("offer_date" if offer else "invoice_date", today())
    try:
        d = date.fromisoformat(d).strftime("%d.%m.%Y")
    except ValueError:
        pass
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>{kind} {html_esc(no)}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;color:#1d2128;max-width:720px;margin:40px auto;padding:0 24px}}
h1{{font-size:28px;margin:32px 0 4px}}.top{{display:flex;justify-content:space-between}}.muted{{color:#6b7280}}
table{{width:100%;border-collapse:collapse;margin:28px 0}}th,td{{padding:10px 8px;border-bottom:1px solid #e5e7eb;text-align:left}}
th:nth-child(n+2),td:nth-child(n+2){{text-align:right}}tfoot td{{font-weight:700;font-size:18px;border:0}}
.paid{{color:#15803d;font-weight:600}}@media print{{body{{margin:0}}}}</style></head><body>
<div class="top"><div>{sender}<br><span class="muted">{contact}</span></div><div class="muted">🦆 druck.ente</div></div>
<p style="margin-top:36px">An:<br><b>{html_esc(o.get('customer', ''))}</b></p>
<h1>{kind}</h1><div class="muted">Nr. {html_esc(no)} · {d}</div>
<table><thead><tr><th>Beschreibung</th><th>Menge</th><th>Einzelpreis</th><th>Gesamt</th></tr></thead>
<tbody>{rows}</tbody>
<tfoot><tr><td colspan="3">Gesamtbetrag</td><td>{fmt_eur(order_total(o))}</td></tr></tfoot></table>
{tax}{paid}</body></html>"""

class Dialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.app = parent
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.configure(bg=parent.pal["bg"])
        dark_titlebar(self, parent.store.settings["theme"] != "Hell")
        self.result = None
        self.body = ttk.Frame(self, padding=16)
        self.body.pack(fill="both", expand=True)
        self.row = 0
        self.bind("<Escape>", lambda e: self.destroy())

    def field(self, label, value="", width=30, widget=None):
        ttk.Label(self.body, text=label).grid(row=self.row, column=0, sticky="w", pady=4, padx=(0, 12))
        if widget is None:
            var = tk.StringVar(value=str(value))
            widget = ttk.Entry(self.body, textvariable=var, width=width)
            widget.var = var
        widget.grid(row=self.row, column=1, sticky="ew", pady=4)
        self.row += 1
        return widget

    def buttons(self, ok_text="Speichern"):
        f = ttk.Frame(self.body)
        f.grid(row=self.row, column=0, columnspan=3, sticky="e", pady=(14, 0))
        ttk.Button(f, text="Abbrechen", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(f, text=ok_text, style="Accent.TButton", command=self.ok).pack(side="right")
        self.bind("<Return>", lambda e: self.ok())

    def show(self):
        self.update_idletasks()
        p = self.master
        x = p.winfo_rootx() + (p.winfo_width() - self.winfo_width()) // 2
        y = p.winfo_rooty() + (p.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.lift()
        self.focus_force()
        self.wait_window()
        return self.result

    def ok(self):
        raise NotImplementedError


class SpoolDialog(Dialog):
    def __init__(self, parent, spool=None):
        super().__init__(parent, "Spule bearbeiten" if spool else "Neue Spule")
        st = self.store = parent.store
        if spool is None:                 # neue Spule: mit dem vorbelegen, was du am häufigsten nimmst
            b = top(st, "brand") or "Anycubic"
            m = top(st, "material") or "PLA"
            s = {"brand": b, "material": m, "color_name": "", "color": "#888888",
                 "net_g": num(top(st, "net", b) or top(st, "net", "*"), 1000),
                 "empty_g": num(top(st, "empty", b) or top(st, "empty", "*"), 150),
                 "price": num(top(st, "price", f"{b}|{m}") or top(st, "price", b) or top(st, "price", "*"), 18.99),
                 "diameter": num(top(st, "diameter", b) or top(st, "diameter", "*"), 1.75),
                 "note": "", "location": top(st, "location") or "", "dried": ""}
            s["remaining_g"] = s["net_g"]
        else:
            s = spool
        self.is_new = spool is None
        bc = SearchCombo(self.body, all_brands(parent.store), width=28)
        bc.set(s.get("brand", ""))
        bc.var = bc                       # .var.get() wie bei den anderen Feldern
        self.e_brand = self.field("Marke / Hersteller", widget=bc)
        cb = SearchCombo(self.body, by_usage(MATERIALS, st, "material"), width=28)
        cb.set(s.get("material", "PLA"))
        self.e_mat = self.field("Material", widget=cb)
        self.e_cname = self.field("Farbe (Name)", s.get("color_name", ""))

        self.color = s.get("color", "#888888")
        cf = ttk.Frame(self.body)
        self.swatch = tk.Label(cf, width=4, bg=self.color, relief="solid", bd=1)
        self.swatch.pack(side="left")
        ttk.Button(cf, text="Farbe wählen …", command=self.pick).pack(side="left", padx=8)
        self.color2 = s.get("color2", "")
        self.swatch2 = tk.Label(cf, width=4, bg=self.color2 or self.app.pal["card"], relief="solid", bd=1)
        self.swatch2.pack(side="left")
        ttk.Button(cf, text="2. Farbe …", command=self.pick2).pack(side="left", padx=(6, 2))
        ttk.Button(cf, text="✕", width=3, command=self.clear2).pack(side="left")
        self.field("Farbmuster", widget=cf)

        lc = ttk.Combobox(self.body, values=by_usage(parent.store.locations(), st, "location"), width=28)
        lc.set(s.get("location", ""))
        self.e_loc = self.field("Lagerort", widget=lc)
        self.e_net = self.field("Netto-Gewicht neu (g)", f"{s.get('net_g', 1000):g}")
        self.e_rest = self.field("Restmenge (g)", f"{s.get('remaining_g', 1000):g}")
        self.e_empty = self.field("Leerspule wiegt (g)", f"{s.get('empty_g', 150):g}")
        self.e_price = self.field("Preis pro Spule (€)", f"{s.get('price', 0):g}".replace(".", ","))
        self.e_dia = self.field("Durchmesser (mm)", f"{s.get('diameter', 1.75):g}".replace(".", ","))
        self.sealed = tk.BooleanVar(value=s.get("sealed", self.is_new))
        self.field("Verpackung", widget=ttk.Checkbutton(self.body, text="Noch eingeschweißt (ungeöffnet)", variable=self.sealed))
        tf = ttk.Frame(self.body)
        b0, m0 = s.get("brand", ""), s.get("material", "")
        tn0 = s.get("temp_nozzle") or num(top(st, "tn", f"{b0}|{m0}") or top(st, "tn", m0), 0) or ""
        tb0 = s.get("temp_bed") or num(top(st, "tb", f"{b0}|{m0}") or top(st, "tb", m0), 0) or ""
        self.v_tn, self.v_tb = tk.StringVar(value=f"{tn0:g}" if tn0 else ""), tk.StringVar(value=f"{tb0:g}" if tb0 else "")
        ttk.Entry(tf, textvariable=self.v_tn, width=6).pack(side="left")
        ttk.Label(tf, text=" °C Düse    ").pack(side="left")
        ttk.Entry(tf, textvariable=self.v_tb, width=6).pack(side="left")
        ttk.Label(tf, text=" °C Bett").pack(side="left")
        self.field("Drucktemperatur", widget=tf)
        ff = ttk.Frame(self.body)
        fvals = active_faecher(st.settings.get("fach_off")) + PRINTER_SLOTS
        if s.get("fach") and s["fach"] not in fvals:
            fvals = fvals + [s["fach"]]
        self.c_fach = ttk.Combobox(ff, values=["–"] + fvals, width=8, state="readonly")
        self.c_fach.set(s.get("fach") or "–")
        self.c_fach.pack(side="left")
        ttk.Button(ff, text="Fach vorschlagen", command=self.suggest).pack(side="left", padx=8)
        self.fach_hint = ttk.Label(ff, text="", style="Muted.TLabel")
        self.fach_hint.pack(side="left")
        self.field("Fach (Kallax oder Drucker)", widget=ff)
        self.editing = spool
        if self.is_new and not s.get("fach"):
            self.after(50, self.suggest)
        self.e_dried = self.field("Zuletzt getrocknet (JJJJ-MM-TT)", s.get("dried", ""))
        self.e_note = self.field("Notiz", s.get("note", ""))
        sf = ttk.Frame(self.body)
        self.v_shop = tk.StringVar(value=s.get("shop_url", ""))
        ttk.Entry(sf, textvariable=self.v_shop, width=34).pack(side="left")
        ttk.Button(sf, text="Daten aus Link", command=self.from_link).pack(side="left", padx=(6, 0))
        self.field("Shop-/Produkt-Link", widget=sf)
        rf = ttk.Frame(self.body)
        self.c_rate = ttk.Combobox(rf, values=["–", "★", "★★", "★★★", "★★★★", "★★★★★"], state="readonly", width=8)
        self.c_rate.set("★" * int(s.get("rating") or 0) or "–")
        self.c_rate.pack(side="left")
        ttk.Label(rf, text="   Barcode (EAN)").pack(side="left")
        self.v_ean = tk.StringVar(value=s.get("ean", ""))
        e_ean = ttk.Entry(rf, textvariable=self.v_ean, width=16)
        e_ean.pack(side="left", padx=6)
        e_ean.bind("<FocusOut>", lambda e: self.from_ean())
        e_ean.bind("<Return>", lambda e: (self.from_ean(), "break")[1])
        self.field("Bewertung", widget=rf)
        self.ordered = tk.BooleanVar(value=bool(s.get("ordered")))
        self.field("Bestellung", widget=ttk.Checkbutton(self.body, text="Bestellt – noch unterwegs", variable=self.ordered))
        if self.is_new:
            self.e_net.var.trace_add("write", lambda *_: self.e_rest.var.set(self.e_net.var.get()))
        ttk.Label(self.body, text="Vorschläge kommen aus deinen bisherigen Spulen – Oft benutztes steht oben in den Listen.",
                  style="Muted.TLabel").grid(row=self.row, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.row += 1
        self.buttons()
        # merken, welche Werte noch "automatisch" sind – nur die werden beim Markenwechsel angepasst
        self.auto = {"price": self.e_price.var.get(), "empty": self.e_empty.var.get(),
                     "net": self.e_net.var.get(), "dia": self.e_dia.var.get()}
        self.auto_color = self.color
        for w in (self.e_brand, self.e_mat):
            w.bind("<<ComboboxSelected>>", lambda e: self.apply_memory(), add="+")
            w.bind("<FocusOut>", lambda e: self.apply_memory(), add="+")
        self.e_cname.bind("<KeyRelease>", lambda e: self.apply_color())
        self.e_cname.bind("<FocusOut>", lambda e: self.apply_color(), add="+")
        self.e_cname.focus_set()

    def suggest(self):
        st = self.store
        f = suggest_fach(st.spools, self.e_mat.get(), int(st.settings.get("fach_capacity", 6)), self.editing,
                         st.settings.get("fach_off"))
        if f:
            self.c_fach.set(f)
            n = len(fach_spools(st.spools, f))
            self.fach_hint.config(text=f"frei · {n} Spule(n) drin")
        else:
            self.fach_hint.config(text="alle Fächer voll")

    def apply_memory(self):
        st, b, m = self.store, self.e_brand.get().strip(), self.e_mat.get().strip()
        fmt = lambda v: v.replace(".", ",") if v else None
        for key, entry, val in (
                ("price", self.e_price, fmt(top(st, "price", f"{b}|{m}") or top(st, "price", b))),
                ("empty", self.e_empty, top(st, "empty", b)),
                ("net", self.e_net, top(st, "net", b)),
                ("dia", self.e_dia, fmt(top(st, "diameter", b)))):
            if val and entry.var.get() == self.auto[key] and val != self.auto[key]:
                entry.var.set(val)
                self.auto[key] = val

    def apply_color(self):
        c = self.store.settings.get("memory", {}).get("color", {}).get(self.e_cname.var.get().strip().lower())
        if c and self.color == self.auto_color:
            self.color = self.auto_color = c
            self.swatch.config(bg=c)

    def pick(self):
        c = colorchooser.askcolor(color=self.color, parent=self)[1]
        if c:
            self.color = c
            self.swatch.config(bg=c)

    def pick2(self):
        c = colorchooser.askcolor(color=self.color2 or self.color, parent=self, title="Zweite Farbe (Dual / Verlauf)")[1]
        if c:
            self.color2 = c
            self.swatch2.config(bg=c)

    def clear2(self):
        self.color2 = ""
        self.swatch2.config(bg=self.app.pal["card"])

    def fill(self, d, msg):
        """Gefundene Daten in die Felder übernehmen (nur was gefunden wurde)."""
        if d.get("brand"):
            self.e_brand.set(d["brand"])
        if d.get("material"):
            self.e_mat.set(d["material"])
        if d.get("color_name"):
            self.e_cname.var.set(d["color_name"])
            self.apply_color()
        if d.get("color"):
            self.color = d["color"]
            self.swatch.config(bg=self.color)
        if d.get("color2"):
            self.color2 = d["color2"]
            self.swatch2.config(bg=self.color2)
        for key, entry in (("net_g", self.e_net), ("empty_g", self.e_empty), ("price", self.e_price)):
            if d.get(key):
                entry.var.set(f"{d[key]:g}".replace(".", ","))
        if d.get("temp_nozzle") and not self.v_tn.get():
            self.v_tn.set(f"{d['temp_nozzle']:g}")
        if d.get("temp_bed") and not self.v_tb.get():
            self.v_tb.set(f"{d['temp_bed']:g}")
        if d.get("shop_url") and not self.v_shop.get().strip():
            self.v_shop.set(d["shop_url"])
        if d.get("ean") and not self.v_ean.get().strip():
            self.v_ean.set(d["ean"])
            self._ean_done = d["ean"]
        self.apply_memory()
        messagebox.showinfo(APP_NAME, msg, parent=self)

    def from_ean(self):
        code = re.sub(r"\D", "", self.v_ean.get())
        if not self.is_new or len(code) < 8 or getattr(self, "_ean_done", "") == code:
            return
        self._ean_done = code
        same = [x for x in self.store.spools if re.sub(r"\D", "", x.get("ean", "")) == code]
        if same:
            x = same[-1]
            self.fill({k: x.get(k) for k in ("brand", "material", "color_name", "color", "color2", "net_g", "empty_g", "price",
                                              "temp_nozzle", "temp_bed", "shop_url")},
                      f"Diesen Barcode kenne ich: {spool_label(x)}.\nAlle Werte sind übernommen – bitte kurz prüfen.")

    def from_link(self):
        url = self.v_shop.get().strip()
        if not url.lower().startswith("http"):
            messagebox.showinfo(APP_NAME, "Bitte zuerst den Link zur Produktseite einfügen (beginnt mit https://).", parent=self)
            return
        self.config(cursor="watch")
        self.update()
        err = ""
        try:
            d = product_from_url(url, all_brands(self.store))
        except Exception as e:
            d, err = None, f":\n{e}"
        self.config(cursor="")
        if not d:
            messagebox.showwarning(APP_NAME, "Die Seite ließ sich nicht auslesen" + (err or ".") +
                                   "\n\nManche Shops (z. B. Amazon) sperren das – dann bitte die Werte von Hand eintragen.", parent=self)
            return
        found = ", ".join(k for k, v in (("Marke", d.get("brand")), ("Material", d.get("material")), ("Farbe", d.get("color_name")),
                                         ("Gewicht", d.get("net_g")), ("Preis", d.get("price"))) if v)
        self.fill(d, f"Aus dem Link übernommen: {found or 'leider nichts Brauchbares'}.\n\n„{d.get('title', '')[:90]}“\n\nBitte kurz prüfen.")

    def ok(self):
        net, rest = num(self.e_net.var.get()), num(self.e_rest.var.get())
        empty, price = num(self.e_empty.var.get(), 0), num(self.e_price.var.get(), 0)
        dried = self.e_dried.var.get().strip()
        if not net or net <= 0 or rest is None or rest < 0:
            messagebox.showwarning(APP_NAME, "Bitte gültige Gewichte eingeben.", parent=self)
            return
        if dried:
            try:
                date.fromisoformat(dried)
            except ValueError:
                messagebox.showwarning(APP_NAME, "Datum bitte als JJJJ-MM-TT, z. B. 2026-12-05.", parent=self)
                return
        brand = self.e_brand.get().strip()
        cust = self.app.store.settings.setdefault("custom_brands", [])
        if brand and brand.lower() not in {b.lower() for b in BRANDS + cust}:
            cust.append(brand)            # neue Marke für das nächste Mal merken
        self.result = {"brand": brand, "material": self.e_mat.get().strip(),
                       "color_name": self.e_cname.var.get().strip(), "color": self.color,
                       "location": self.e_loc.get().strip(), "net_g": net, "remaining_g": rest,
                       "empty_g": empty, "price": price, "diameter": num(self.e_dia.var.get(), 1.75),
                       "dried": dried, "note": self.e_note.var.get().strip(), "sealed": self.sealed.get(),
                       "temp_nozzle": num(self.v_tn.get(), 0) or 0, "temp_bed": num(self.v_tb.get(), 0) or 0,
                       "fach": "" if self.c_fach.get() == "–" else self.c_fach.get(),
                       "shop_url": self.v_shop.get().strip(), "ordered": self.ordered.get(),
                       "color2": self.color2, "rating": len(self.c_rate.get().replace("–", "")),
                       "ean": re.sub(r"\D", "", self.v_ean.get())}
        if self.result["ordered"]:
            self.result["sealed"] = True
        self.destroy()


class UseDialog(Dialog):
    """Verbrauch buchen – manuell oder aus einer Slicer-Datei."""

    def __init__(self, parent, spool, info=None, title="Verbrauch buchen"):
        super().__init__(parent, title)
        self.settings = parent.store.settings
        self.file_info, self.main_g = {}, None
        self.spools = [s for s in parent.store.spools if s.get("remaining_g", 0) > 0 and not s.get("ordered")] or list(parent.store.spools)
        if spool and spool not in self.spools:
            self.spools.insert(0, spool)

        top = ttk.Frame(self.body)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ttk.Button(top, text="Aus Slicer-Datei laden …", style="Accent.TButton", command=self.load_file).pack(side="left")
        self.src = ttk.Label(top, text="  .gcode oder .3mf", style="Muted.TLabel")
        self.src.pack(side="left")
        self.row = 1

        self.cb = ttk.Combobox(self.body, state="readonly", width=40, values=[self.label(s) for s in self.spools])
        self.field("Spule", widget=self.cb)
        if spool in self.spools:
            self.cb.current(self.spools.index(spool))
        elif self.spools:
            self.cb.current(0)
        self.cb.bind("<<ComboboxSelected>>", self.update_info)
        self.e_name = self.field("Druck / Modell", "")
        self.e_g = self.field("Verbrauch (g)", "")
        self.multi = ttk.Frame(self.body)                # weitere Farben (nur bei mehrfarbigen Slicer-Dateien)
        self.multi.grid(row=self.row, column=0, columnspan=2, sticky="ew")
        self.multi.grid_remove()
        self.row += 1
        self.more = []                                   # [(Combobox, StringVar Gramm, Slicer-Gramm)]
        self.e_h = self.field("Druckzeit", widget=DurationEntry(self.body, 0, self.update_info))
        self.e_flush = self.field("Spülabfall Farbwechsel (g)", "0", width=8)
        self.e_flush.grid(sticky="w")
        self.e_flush.var.trace_add("write", self.update_info)
        self.v_learn = tk.BooleanVar(value=True)
        self.cb_learn = ttk.Checkbutton(self.body, text="", variable=self.v_learn, command=self.update_info)
        self.field("", widget=self.cb_learn)
        self.cb_learn.grid_remove()
        projects = sorted({h.get("project", "") for h in parent.store.history if h.get("project")}, key=str.lower)
        self.c_proj = ttk.Combobox(self.body, values=projects, width=38)
        self.field("Projekt (optional)", widget=self.c_proj)
        ff = ttk.Frame(self.body)
        self.v_fail, self.v_pct = tk.BooleanVar(value=False), tk.StringVar(value="50")
        ttk.Checkbutton(ff, text="Fehldruck / abgebrochen bei", variable=self.v_fail,
                        command=self.update_info).pack(side="left")
        ttk.Entry(ff, textvariable=self.v_pct, width=5).pack(side="left", padx=4)
        ttk.Label(ff, text="%   Grund:").pack(side="left")
        self.c_reason = ttk.Combobox(ff, values=FAIL_REASONS, width=22)
        self.c_reason.pack(side="left", padx=4)
        self.v_pct.trace_add("write", self.update_info)
        self.field("", widget=ff)
        self.info = ttk.Label(self.body, text="", style="Muted.TLabel", justify="left")
        self.info.grid(row=self.row, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.row += 1
        self.e_g.var.trace_add("write", self.update_info)
        self.buttons("Buchen")
        self.e_name.focus_set()
        if info:
            self.apply(info)

    @staticmethod
    def label(s):
        loc = f" · {s['location']}" if s.get("location") else ""
        seal = " · eingeschweißt" if s.get("sealed") else ""
        return f"{spool_label(s)}  ({fmt_g(s.get('remaining_g', 0))}{loc}{seal})"

    def spool(self):
        i = self.cb.current()
        return self.spools[i] if 0 <= i < len(self.spools) else None

    def load_file(self):
        p = filedialog.askopenfilename(parent=self, title="Slicer-Datei wählen",
                                       initialdir=self.settings.get("watch_folder") or None,
                                       filetypes=[("Slicer-Dateien", "*.gcode *.gco *.g *.3mf"), ("Alle Dateien", "*.*")])
        if not p:
            return
        try:
            info = parse_slicer_file(p)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Datei konnte nicht gelesen werden:\n{e}", parent=self)
            return
        info["path"] = p
        self.apply(info, suggest=True)

    def apply(self, info, suggest=True):
        self.file_info = info
        self.e_name.var.set(info.get("name", ""))
        self.e_g.var.set(f"{info['grams']:.1f}".replace(".", ","))
        if info.get("hours"):
            self.e_h.set_hours(info["hours"])
        fg = num(self.settings.get("flush_g"), 0) or 0
        if info.get("changes") and fg:
            self.e_flush.var.set(f"{info['changes'] * fg:g}".replace(".", ","))
        if suggest and self.spools:
            s = suggest_spool(self.spools, info, self.spool())
            if s in self.spools:
                self.cb.current(self.spools.index(s))
        self.set_filaments(info.get("filaments") or [], info["grams"])
        parts = [info.get("slicer") or "Slicer-Datei"]
        if info.get("material"):
            parts.append(info["material"])
        if self.more:
            parts.append(f"{len(self.more) + 1} Farben erkannt")
        self.src.config(text="  ✓ " + " · ".join(parts))
        if info.get("color") and not self.more:
            self.src.config(text=self.src.cget("text") + f" · {info['color']}")
        self.update_info()

    def set_filaments(self, fil, total):
        """Mehrfarbig: jede Farbe bekommt ihre eigene Spule und ihre eigenen Gramm (größte Menge oben)."""
        for w in self.multi.winfo_children():
            w.destroy()
        self.more, self.main_g = [], None
        if len(fil) < 2 or not self.spools:
            self.multi.grid_remove()
            return
        k = max(total / sum(f["grams"] for f in fil), 1)          # Rest (z. B. Reinigungsturm) anteilig verteilen
        pairs = match_filaments(self.spools, fil)
        main, f0 = pairs[0]
        if main in self.spools:
            self.cb.current(self.spools.index(main))
        self.main_g = round(f0["grams"] * k, 1)
        self.file_info = dict(self.file_info, material=f0.get("material") or self.file_info.get("material", ""))
        self.e_g.var.set(f"{self.main_g:.1f}".replace(".", ","))
        ttk.Label(self.multi, text="Weitere Farben in diesem Druck – werden einzeln abgezogen:",
                  style="Muted.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(4, 2))
        for i, (s, f) in enumerate(pairs[1:], 1):
            g = round(f["grams"] * k, 1)
            sw = tk.Label(self.multi, width=2, bg=f["color"] if hex_rgb(f.get("color")) else "#888888", relief="solid", bd=1)
            sw.grid(row=i, column=0, padx=(0, 8), pady=3)
            cb = ttk.Combobox(self.multi, state="readonly", width=46, values=[self.label(x) for x in self.spools])
            if s in self.spools:
                cb.current(self.spools.index(s))
            cb.grid(row=i, column=1, sticky="ew")
            cb.bind("<<ComboboxSelected>>", self.update_info)
            v = tk.StringVar(value=f"{g:.1f}".replace(".", ","))
            v.trace_add("write", self.update_info)
            ttk.Entry(self.multi, textvariable=v, width=8).grid(row=i, column=2, padx=(8, 4))
            ttk.Label(self.multi, text="g").grid(row=i, column=3)
            self.more.append((cb, v, g))
        self.multi.grid()

    def more_parts(self):
        """Weitere Farben: [(Spule oder None, Gramm, Slicer-Gramm oder None)] inkl. Korrektur und Fehldruck-Anteil."""
        pct = max(0, min(100, num(self.v_pct.get(), 100) or 0)) / 100 if self.v_fail.get() else 1
        out = []
        for cb, v, g0 in self.more:
            g = num(v.get(), 0) or 0
            if g <= 0:
                continue
            i = cb.current()
            s = self.spools[i] if 0 <= i < len(self.spools) else None
            f = learn_factor(self.settings, s) if s and self.file_info.get("path") and self.v_learn.get() else 1.0
            out.append((s, g * f * pct, round(g0 * pct, 2) if self.file_info.get("path") and abs(g - g0) < 0.06 else None))
        return out

    def factor(self):
        """Gelernte Korrektur nur für Werte aus der Slicer-Datei."""
        s, fi = self.spool(), self.file_info
        if not fi.get("path") or not s:
            return 1.0
        return learn_factor(self.settings, s) if self.v_learn.get() else 1.0

    def calc(self):
        g = num(self.e_g.var.get(), 0) or 0
        h = self.e_h.hours()
        g *= self.factor()
        flush = max(num(self.e_flush.var.get(), 0) or 0, 0)
        if getattr(self, "v_fail", None) and self.v_fail.get():          # nur der gedruckte Anteil zählt
            pct = max(0, min(100, num(self.v_pct.get(), 100) or 0)) / 100
            g, h, flush = g * pct, h * pct, flush * pct
        g += flush
        s = self.spool()
        mat = g * price_per_g(s) if s else 0
        power = h * self.settings["printer_watts"] / 1000 * self.settings["power_price_kwh"]
        machine = h * machine_rate(self.settings)
        return g, h, mat, power, machine, flush

    def update_info(self, *_):
        s = self.spool()
        if not s:
            self.info.config(text="Keine Spule vorhanden – bitte zuerst eine anlegen.")
            return
        f = learn_factor(self.settings, s) if self.file_info.get("path") else 1.0
        if abs(f - 1) >= 0.005:
            self.cb_learn.config(text=f"Gelernte Korrektur nutzen: echter Verbrauch bei {s.get('brand', '')} {s.get('material', '')} "
                                      f"ist {abs(f - 1) * 100:.0f} % {'höher' if f > 1 else 'niedriger'} als der Slicer sagt")
            self.cb_learn.grid()
        else:
            self.cb_learn.grid_remove()
        g, h, mat, power, machine, flush = self.calc()
        rest = s["remaining_g"] - g
        lines = [f"Material {fmt_eur(mat)} + Strom {fmt_eur(power)} + Maschine {fmt_eur(machine)} = {fmt_eur(mat + power + machine)}",
                 f"Es werden {fmt_g(g)} abgezogen" + (f" (davon {fmt_g(flush)} Spülabfall)" if flush else "") +
                 f" · danach Rest {fmt_g(max(rest, 0))}" + ("   ⚠ reicht nicht!" if rest < 0 else "")]
        if self.more:
            lines[1] = f"{spool_label(s)}: " + lines[1]
            left, extra = {s["uid"]: rest}, 0
            for s2, g2, _ in self.more_parts():
                if not s2:
                    lines.append(f"⚠ Für {fmt_g(g2)} ist noch keine Spule gewählt.")
                    continue
                left[s2["uid"]] = left.get(s2["uid"], s2["remaining_g"]) - g2
                extra += g2 * price_per_g(s2)
                r2 = left[s2["uid"]]
                lines.append(f"{spool_label(s2)}: Es werden {fmt_g(g2)} abgezogen · danach Rest {fmt_g(max(r2, 0))}" +
                             ("   ⚠ reicht nicht!" if r2 < 0 else ""))
            lines[0] = (f"Material {fmt_eur(mat + extra)} + Strom {fmt_eur(power)} + Maschine {fmt_eur(machine)} = "
                        f"{fmt_eur(mat + extra + power + machine)}")
        if getattr(self, "v_fail", None) and self.v_fail.get():
            lines.insert(0, "Fehldruck – es zählt nur der gedruckte Anteil.")
        if s.get("sealed"):
            lines.append("Diese Spule ist noch eingeschweißt – sie wird beim Buchen als geöffnet markiert.")
        fm = (self.file_info.get("material") or "").upper().split()
        if fm and not s.get("material", "").upper().startswith(fm[0]):
            lines.append(f"⚠ Slicer sagt {self.file_info['material']}, Spule ist {s.get('material')}.")
        self.info.config(text="\n".join(lines))

    def ok(self):
        s = self.spool()
        g, h, mat, power, machine, flush = self.calc()
        if not s:
            return
        if g <= 0:
            messagebox.showwarning(APP_NAME, "Bitte den Verbrauch in Gramm eingeben.", parent=self)
            return
        more = self.more_parts()
        if any(not x[0] for x in more):
            messagebox.showwarning(APP_NAME, "Bitte für jede Farbe eine Spule auswählen (oder die Gramm auf 0 setzen).", parent=self)
            return
        failed = bool(self.v_fail.get())
        pct = (max(0, min(100, num(self.v_pct.get(), 100) or 0)) if failed else 100)
        self.result = {"spool": s, "name": self.e_name.var.get().strip() or "Druck", "grams": g, "hours": h,
                       "cost_material": round(mat, 4), "cost_power": round(power, 4), "cost_machine": round(machine, 4),
                       "failed": failed, "pct": pct, "file": self.file_info.get("path", "")}
        if flush:
            self.result["flush_g"] = round(flush, 2)
        if self.c_proj.get().strip():
            self.result["project"] = self.c_proj.get().strip()
        if failed and self.c_reason.get().strip():
            self.result["fail_reason"] = self.c_reason.get().strip()
        fi = self.file_info
        sg = self.main_g if self.more else fi.get("grams")
        if fi.get("path") and sg and abs((num(self.e_g.var.get(), 0) or 0) - round(sg, 1)) < 0.06:
            self.result["slicer_g"] = round(sg * pct / 100, 2)               # für „Slicer gegen Waage“
        if more:                                                             # weitere Farben: eigene Buchungen
            self.result["more"] = [dict({"spool": s2, "grams": g2, "cost_material": round(g2 * price_per_g(s2), 4)},
                                        **({"slicer_g": sl} if sl else {})) for s2, g2, sl in more]
        self.destroy()


class WeighDialog(Dialog):
    def __init__(self, parent, spool):
        super().__init__(parent, "Nachwiegen")
        self.spool = spool
        ttk.Label(self.body, text=spool_label(spool), style="H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.row = 1
        self.e_scale = self.field("Waage zeigt (g, mit Spule)", "")
        self.e_empty = self.field("Leerspule wiegt (g)", f"{spool.get('empty_g', 150):g}")
        self.info = ttk.Label(self.body, text="", style="Muted.TLabel")
        self.info.grid(row=self.row, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.row += 1
        for e in (self.e_scale, self.e_empty):
            e.var.trace_add("write", self.update_info)
        self.buttons("Übernehmen")
        self.e_scale.focus_set()

    def update_info(self, *_):
        sc, em = num(self.e_scale.var.get()), num(self.e_empty.var.get(), 0)
        if sc is not None:
            self.info.config(text=f"Neue Restmenge: {fmt_g(max(sc - em, 0))}  (bisher {fmt_g(self.spool['remaining_g'])})")

    def ok(self):
        sc, em = num(self.e_scale.var.get()), num(self.e_empty.var.get(), 0)
        if sc is None:
            messagebox.showwarning(APP_NAME, "Bitte das Gewicht von der Waage eingeben.", parent=self)
            return
        self.result = {"remaining_g": max(sc - em, 0), "empty_g": em}
        self.destroy()

def rgb_dist(a, b):
    try:
        a, b = a.lstrip("#"), b.lstrip("#")
        return math.sqrt(sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (0, 2, 4)))
    except Exception:
        return 999


class PrintDialog(Dialog):
    """Geslicte Datei direkt an den Drucker schicken (Anycubic-Cloud) – mit ACE-Fach je Farbe."""

    def __init__(self, app, path, title_hint=""):
        super().__init__(app, "Druck starten")
        self.app, self.path, self.printers, self.result = app, path, [], None
        self.name, self.data = drucker.prepare(path)
        self.mats = drucker.materials(self.data)
        st = app.store
        ttk.Label(self.body, text=f"🖨 {title_hint or os.path.basename(path)}", style="H2.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        self.row = 1
        self.cb_pr = ttk.Combobox(self.body, state="readonly", width=40, values=["Lade Drucker aus der Anycubic-Cloud …"])
        self.cb_pr.current(0)
        self.cb_pr.bind("<<ComboboxSelected>>", lambda e: self.fill_slots())
        self.field("Drucker", widget=self.cb_pr)
        self.slot_cbs = []
        names = [f"ACE Fach {i + 1}" for i in range(4)]
        if self.mats:
            ttk.Label(self.body, text="Welche Farbe kommt aus welchem ACE-Fach?").grid(row=self.row, column=0, columnspan=3, sticky="w", pady=(10, 2))
            self.row += 1
            for i, m in enumerate(self.mats):
                fr = ttk.Frame(self.body)
                sw = tk.Label(fr, width=2, bg=m["color"] or "#888888", relief="solid", bd=1)
                sw.pack(side="left")
                ttk.Label(fr, text=f"  {m['material']}  {fmt_g(m['grams'])}").pack(side="left")
                cb = ttk.Combobox(self.body, state="readonly", width=16, values=names)
                cb.current(min(i, 3))
                ttk.Label(self.body, text=f"Farbe {i + 1}").grid(row=self.row, column=0, sticky="w")
                fr.grid(row=self.row, column=1, sticky="w")
                cb.grid(row=self.row, column=2, sticky="w", padx=(8, 0))
                self.row += 1
                self.slot_cbs.append(cb)
            self.prefill_from_store()
        else:
            ttk.Label(self.body, text="Die Datei enthält keine Farb-Infos (nur mit Anycubic Slicer Next geslicte Dateien).\n"
                                      "Mit ACE Pro geht das Starten deshalb evtl. nicht.", style="Muted.TLabel",
                      justify="left").grid(row=self.row, column=0, columnspan=3, sticky="w", pady=(8, 0))
            self.row += 1
        self.info = ttk.Label(self.body, text="", style="Muted.TLabel", justify="left")
        self.info.grid(row=self.row, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.row += 1
        self.buttons("🖨 Druck starten")
        self.load_printers()

    def prefill_from_store(self):
        """Vorschlag aus dem Lager: welche Spule liegt in welchem ACE-Fach (Farbe/Material passend)."""
        ace = {int(x["fach"][-1]) - 1: x for x in self.app.store.spools if x.get("fach", "").startswith("ACE ") and x.get("remaining_g", 0) > 0}
        used = set()
        for cb, m in zip(self.slot_cbs, self.mats):
            best = min((k for k in ace if k not in used), default=None,
                       key=lambda k: rgb_dist(ace[k].get("color", ""), m["color"]) +
                       (0 if (ace[k].get("material") or "").upper().startswith((m["material"] or "?").upper()) else 60))
            if best is not None:
                cb.current(best)
                used.add(best)

    def fill_slots(self):
        """Mit den echten ACE-Daten des Druckers abgleichen (was ist geladen, welche Farbe)."""
        p = self.sel_printer()
        if not p:
            return
        lines = [f"{p['name']} ({p['model']}): " + ("online" if p["online"] else "OFFLINE") + (", beschäftigt" if p["busy"] else "")]
        if p["ace"] and self.slot_cbs:
            used = set()
            for cb, m in zip(self.slot_cbs, self.mats):
                cand = [a for a in p["ace"] if a["loaded"] and a["index"] not in used]
                if cand:
                    a = min(cand, key=lambda a: rgb_dist(a["color"], m["color"]) +
                            (0 if a["material"].upper().startswith((m["material"] or "?").upper()) else 60))
                    cb.current(a["index"])
                    used.add(a["index"])
            lines.append("ACE: " + ", ".join(f"{a['index'] + 1}: {a['material'] or '–'}" + ("" if a["loaded"] else " (leer)") for a in p["ace"]))
        self.info.config(text="\n".join(lines))

    def sel_printer(self):
        i = self.cb_pr.current()
        return self.printers[i] if 0 <= i < len(self.printers) else None

    def load_printers(self):
        token = self.app.store.settings.get("ac_token", "")

        def run():
            try:
                ps, err = drucker.Drucker(token).printers(), ""
            except Exception as e:
                ps, err = [], str(e)
            self.app.call_main(lambda: self.got_printers(ps, err))
        threading.Thread(target=run, daemon=True).start()

    def got_printers(self, ps, err):
        if not self.winfo_exists():
            return
        self.printers = ps
        if not ps:
            self.cb_pr.config(values=["(kein Drucker gefunden)"])
            self.cb_pr.current(0)
            self.info.config(text=err or "In deinem Anycubic-Konto wurde kein Drucker gefunden.")
            return
        self.cb_pr.config(values=[f"{p['name']} – {'online' if p['online'] else 'offline'}" for p in ps])
        want = self.app.store.settings.get("ac_printer")
        self.cb_pr.current(next((i for i, p in enumerate(ps) if p["id"] == want), 0))
        self.fill_slots()

    def ok(self):
        p = self.sel_printer()
        if not p:
            messagebox.showinfo(APP_NAME, "Es ist noch kein Drucker ausgewählt.", parent=self)
            return
        slots = [cb.current() for cb in self.slot_cbs] if self.slot_cbs else None
        if slots and len(set(slots)) < len(slots) and not messagebox.askyesno(
                APP_NAME, "Zwei Farben sind demselben ACE-Fach zugeordnet. Trotzdem drucken?", parent=self):
            return
        if not messagebox.askyesno(APP_NAME, f"Druck „{self.name}“ jetzt auf {p['name']} starten?\n\n"
                                   "Bitte vorher prüfen: Druckplatte frei und sauber.", parent=self):
            return
        self.app.store.settings["ac_printer"] = p["id"]
        self.info.config(text="Lade Datei hoch und starte den Druck …")
        self.config(cursor="watch")
        token = self.app.store.settings.get("ac_token", "")

        def run():
            try:
                drucker.Drucker(token).start(p["id"], self.name, self.data, slots)
                err = ""
            except Exception as e:
                err = str(e) or e.__class__.__name__
            self.app.call_main(lambda: self.done(p, err))
        threading.Thread(target=run, daemon=True).start()

    def done(self, p, err):
        if not self.winfo_exists():
            return
        self.config(cursor="")
        if err:
            self.info.config(text="⚠ " + err)
            messagebox.showerror(APP_NAME, f"Der Druck konnte nicht gestartet werden:\n\n{err}", parent=self)
            return
        self.result = {"printer": p["name"], "file": self.name}
        self.destroy()


class OrderDialog(Dialog):
    """Auftrag für jemand anderen – mit Farbwunsch-Check und Preisvorschlag (Verkaufsrechner)."""

    def __init__(self, parent, order=None):
        super().__init__(parent, "Auftrag bearbeiten" if order else "Neuer Auftrag")
        st = self.store = parent.store
        o = order or {"customer": "", "name": "", "spool_uid": "", "grams": 0, "hours": 0, "qty": 1, "price": 0,
                      "status": "Offen", "paid": False, "note": ""}
        self.order = order
        names = [c[0] for c in customers(st) if c[0] != "(ohne Name)"]
        cc = SearchCombo(self.body, names, width=34)
        cc.set(o.get("customer", ""))
        self.e_cust = self.field("Kunde", widget=cc)
        self.e_name = self.field("Was wird gedruckt?", o.get("name", ""), 36)
        lf = ttk.Frame(self.body)
        self.v_link = tk.StringVar(value=o.get("link", ""))
        ttk.Entry(lf, textvariable=self.v_link, width=26).pack(side="left")
        ttk.Button(lf, text="Werte holen", command=self.load_link).pack(side="left", padx=(6, 0))
        self.field("Modell-Link (z. B. MakerWorld)", widget=lf)
        self.spools = sorted([x for x in st.spools if x.get("remaining_g", 0) > 0 or x.get("uid") == o.get("spool_uid")],
                             key=lambda x: (x.get("color_name", "").lower(), x["id"]))
        self.cb = ttk.Combobox(self.body, state="readonly", width=40,
                               values=["(noch offen)"] + [f"{spool_label(x)} – {fmt_g(x['remaining_g'])}" +
                                                          (" (unterwegs)" if x.get("ordered") else "") for x in self.spools])
        cur = next((i for i, x in enumerate(self.spools) if x.get("uid") == o.get("spool_uid")), -1)
        self.cb.current(cur + 1)
        self.field("Farbwunsch / Spule", widget=self.cb)
        tf = ttk.Frame(self.body)
        ttk.Button(tf, text="Gramm & Zeit aus Slicer-Datei …", command=self.load_file).pack(side="left")
        self.v_attach = tk.BooleanVar(value=True)
        ttk.Checkbutton(tf, text="Datei am Auftrag speichern", variable=self.v_attach).pack(side="left", padx=(8, 0))
        self.field("", widget=tf)
        self.e_g = self.field("Filament pro Stück (g)", f"{o.get('grams', 0):g}".replace(".", ","), 10)
        # weitere Farben / Rollen (mehrfarbige Drucke)
        self.more_box = ttk.Frame(self.body)
        self.more_rows = []
        self.field("Weitere Farben / Rollen", widget=self.more_box)
        ttk.Button(self.more_box, text="+ weitere Rolle", command=lambda: self.add_more()).grid(row=99, column=0, sticky="w", pady=(2, 0))
        for x in o.get("more") or []:
            self.add_more(x.get("spool_uid"), x.get("grams", 0))
        self.e_h = self.field("Druckzeit pro Stück", widget=DurationEntry(self.body, o.get("hours", 0), self.update_info))
        self.e_qty = self.field("Stückzahl", f"{o.get('qty', 1):g}", 10)
        pf = ttk.Frame(self.body)
        self.v_price = tk.StringVar(value=f"{o.get('price', 0):.2f}".replace(".", ",") if o.get("price") else "")
        ttk.Entry(pf, textvariable=self.v_price, width=10).pack(side="left")
        ttk.Label(pf, text=" € pro Stück  ").pack(side="left")
        ttk.Button(pf, text="Preis vorschlagen", command=self.suggest_price).pack(side="left")
        self.field("Preis", widget=pf)
        sc = ttk.Combobox(self.body, values=ORDER_STATUS, state="readonly", width=12)
        sc.set(o.get("status", "Offen"))
        self.c_status = self.field("Stand", widget=sc)
        self.v_paid = tk.BooleanVar(value=bool(o.get("paid")))
        self.field("Bezahlt", widget=ttk.Checkbutton(self.body, text="Schon bezahlt", variable=self.v_paid))
        self.e_note = self.field("Notiz", o.get("note", ""), 36)
        # Dateien am Auftrag (Cloud)
        self.files = [dict(f) for f in o.get("files") or []]
        self.files_add, self.files_del = [], []
        ff = ttk.Frame(self.body)
        self.lb_files = tk.Listbox(ff, width=34, height=3, activestyle="none")
        self.lb_files.grid(row=0, column=0, rowspan=3, sticky="w")
        ttk.Button(ff, text="Anhängen …", command=self.file_add).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ttk.Button(ff, text="Öffnen", command=self.file_open).grid(row=1, column=1, sticky="ew", padx=(6, 0))
        ttk.Button(ff, text="Entfernen", command=self.file_remove).grid(row=2, column=1, sticky="ew", padx=(6, 0))
        self.lb_files.bind("<Double-1>", lambda e: self.file_open())
        self.field("Dateien (Slicer, 3MF …)", widget=ff)
        self.show_files()
        self.info = ttk.Label(self.body, text="", style="Muted.TLabel", justify="left")
        self.info.grid(row=self.row, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.row += 1
        for v in (self.e_g.var, self.e_qty.var, self.v_price):
            v.trace_add("write", self.update_info)
        self.cb.bind("<<ComboboxSelected>>", self.update_info)
        self.buttons()
        self.update_info()
        (self.e_cust if not o.get("customer") else self.e_name).focus_set()

    def spool(self):
        i = self.cb.current()
        return self.spools[i - 1] if i > 0 else None

    # --- weitere Rollen
    def spool_names(self):
        return ["(noch offen)"] + [f"{spool_label(x)} – {fmt_g(x['remaining_g'])}" for x in self.spools]

    def add_more(self, uid=None, grams=0):
        r = len(self.more_rows)
        cb = ttk.Combobox(self.more_box, state="readonly", width=30, values=self.spool_names())
        idx = next((i for i, x in enumerate(self.spools) if x.get("uid") == uid), -1)
        if uid and idx < 0:
            sp = self.store.by_uid(uid)
            if sp:
                self.spools.append(sp)
                cb.config(values=self.spool_names())
                idx = len(self.spools) - 1
        cb.current(idx + 1)
        var = tk.StringVar(value=f"{grams:g}".replace(".", ",") if grams else "")
        e = ttk.Entry(self.more_box, textvariable=var, width=7)
        lab = ttk.Label(self.more_box, text="g")
        row = {"cb": cb, "var": var}
        btn = ttk.Button(self.more_box, text="✕", width=3, command=lambda: self.del_more(row))
        row["w"] = (cb, e, lab, btn)
        for c, w in enumerate(row["w"]):
            w.grid(row=r, column=c, sticky="w", padx=(0 if c == 0 else 4, 0), pady=1)
        cb.bind("<<ComboboxSelected>>", self.update_info)
        var.trace_add("write", self.update_info)
        self.more_rows.append(row)
        self.update_info()

    def del_more(self, row):
        for w in row["w"]:
            w.destroy()
        self.more_rows.remove(row)
        for r, x in enumerate(self.more_rows):
            for c, w in enumerate(x["w"]):
                w.grid(row=r, column=c)
        self.update_info()

    def more_values(self):
        out = []
        for x in self.more_rows:
            i = x["cb"].current()
            sp = self.spools[i - 1] if i > 0 else None
            g = num(x["var"].get(), 0) or 0
            if sp or g:
                out.append((sp, g))
        return out

    def set_filaments(self, fil):
        """Mehrfarbige Slicer-Datei: Hauptfarbe oben, weitere Farben als zusätzliche Rollen."""
        for row in list(self.more_rows):
            self.del_more(row)
        pairs = match_filaments([x for x in self.spools if x.get("remaining_g", 0) > 0], fil)
        main, f0 = pairs[0]
        if main in self.spools:
            self.cb.current(self.spools.index(main) + 1)
        self.e_g.var.set(f"{f0['grams']:.1f}".replace(".", ","))
        for sp, f in pairs[1:]:
            self.add_more(sp.get("uid") if sp else None, f["grams"])

    # --- Dateien
    def show_files(self):
        self.lb_files.delete(0, "end")
        for f in self.files:
            self.lb_files.insert("end", f"☁ {f['name']}" if f.get("path") else f["name"])
        for pth in self.files_add:
            self.lb_files.insert("end", f"⇡ {os.path.basename(pth)} (wird beim Speichern hochgeladen)")

    def file_add(self, path=None):
        path = path or filedialog.askopenfilename(parent=self, title="Datei an den Auftrag hängen",
                                                  initialdir=self.store.settings.get("watch_folder") or None)
        if path and path not in self.files_add:
            if os.path.getsize(path) > 50 * 1024 * 1024:
                messagebox.showwarning(APP_NAME, "Die Datei ist größer als 50 MB – das passt nicht in den Cloud-Speicher.", parent=self)
                return
            self.files_add.append(path)
            self.show_files()

    def file_sel(self):
        sel = self.lb_files.curselection()
        return sel[0] if sel else None

    def file_open(self):
        i = self.file_sel()
        if i is None:
            return
        if i >= len(self.files):
            open_path(self.files_add[i - len(self.files)])
            return
        self.app.order_file_open(self.files[i], parent=self)

    def file_remove(self):
        i = self.file_sel()
        if i is None:
            return
        if i >= len(self.files):
            self.files_add.pop(i - len(self.files))
        elif messagebox.askyesno(APP_NAME, f"„{self.files[i]['name']}“ vom Auftrag entfernen?", parent=self):
            self.files_del.append(self.files.pop(i))
        self.show_files()

    def load_file(self):
        p = filedialog.askopenfilename(parent=self, title="Slicer-Datei wählen",
                                       initialdir=self.store.settings.get("watch_folder") or None,
                                       filetypes=[("Slicer-Dateien / STL / ZIP", "*.gcode *.gco *.g *.3mf *.stl *.zip"), ("Alle Dateien", "*.*")])
        if not p:
            return
        try:
            infos = parse_slicer_files(p)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Datei konnte nicht gelesen werden:\n{e}", parent=self)
            return
        info = infos[0]
        if len(infos) > 1:
            total = {"name": "", "grams": sum(x.get("grams", 0) for x in infos), "hours": sum(x.get("hours", 0) for x in infos),
                     "estimate": any(x.get("estimate") for x in infos)}
            choices = [total] + infos
            d = Dialog(self.app, "Welche Datei?")
            lb = tk.Listbox(d.body, width=60, height=min(len(choices), 12), activestyle="none")
            lb.insert("end", f"Alle {len(infos)} Teile zusammen  –  {fmt_h(total['hours'])}, {total['grams']:.0f} g")
            for x in infos:
                lb.insert("end", f"{x.get('name', '')}  –  {fmt_h(x.get('hours', 0))}, {x.get('grams', 0):.0f} g")
            lb.selection_set(0)
            lb.grid(row=0, column=0, columnspan=2)
            d.row = 1
            d.ok = lambda: (setattr(d, "result", lb.curselection()[0] if lb.curselection() else 0), d.destroy())
            d.buttons("Übernehmen")
            r = d.show()
            self.grab_set()
            if r is None:
                return
            info = choices[r]
        self.e_g.var.set(f"{info['grams']:.1f}".replace(".", ","))
        if info.get("hours"):
            self.e_h.set_hours(info["hours"])
        if info.get("estimate") or any(x.get("estimate") for x in infos):
            messagebox.showinfo(APP_NAME, f"Schätzung aus dem Modell: ca. {fmt_g(info['grams'])} und ca. {fmt_h(info['hours'])}.\n\n"
                                "Gerechnet mit 15 % Füllung und 3 Wänden – genauer wird's mit einer geslicten 3MF.", parent=self)
        if not self.e_name.var.get().strip() and info.get("name"):
            self.e_name.var.set(info.get("name", ""))
        if info.get("filaments") and len(infos) == 1:
            self.set_filaments(info["filaments"])
        elif self.cb.current() <= 0:
            s = suggest_spool(self.spools, info)
            if s in self.spools:
                self.cb.current(self.spools.index(s) + 1)
        if self.v_attach.get():
            self.file_add(p)
        self.update_info()

    def load_link(self):
        url = self.v_link.get().strip()
        if not re.match(r"https?://", url):
            messagebox.showinfo(APP_NAME, "Bitte einen Link einfügen, der mit http beginnt.", parent=self)
            return
        self.config(cursor="watch")
        self.update()
        try:
            info = fetch_model_info(url)
        except Exception as e:
            info, err = None, str(e)
        else:
            err = ""
        finally:
            self.config(cursor="")
        if not info or not info["profiles"]:
            if info and info["title"] and not self.e_name.var.get().strip():
                self.e_name.var.set(info["title"])
            messagebox.showinfo(APP_NAME, "Druckzeit und Gramm konnten aus dem Link nicht gelesen werden" +
                                (f" ({err})" if err else "") + ".\n\nSo geht's sicher: Auf der Modellseite das Druckprofil als 3MF "
                                "herunterladen und hier „Gramm & Zeit aus Slicer-Datei …“ wählen.", parent=self)
            return
        prof = info["profiles"]
        p = prof[0]
        if len(prof) > 1:
            d = Dialog(self.app, "Druckprofil wählen")
            lb = tk.Listbox(d.body, width=60, height=min(len(prof), 10), activestyle="none")
            for x in prof:
                lb.insert("end", f"{x['name']}  –  {fmt_h(x['hours'])}" + (f", {x['grams']:g} g" if x["grams"] else "") +
                          (f", {x['plates']} Platten" if x["plates"] > 1 else ""))
            lb.selection_set(0)
            lb.grid(row=0, column=0, columnspan=2)
            d.row = 1
            d.ok = lambda: (setattr(d, "result", lb.curselection()[0] if lb.curselection() else 0), d.destroy())
            d.buttons()
            r = d.show()
            self.grab_set()
            if r is None:
                return
            p = prof[r]
        if not self.e_name.var.get().strip():
            self.e_name.var.set(info["title"] or p["name"])
        if p["grams"]:
            self.e_g.var.set(f"{p['grams']:.1f}".replace(".", ","))
        if p["hours"]:
            self.e_h.set_hours(p["hours"])
        self.update_info()
        if not p["grams"]:
            messagebox.showinfo(APP_NAME, "Druckzeit übernommen – die Gramm stehen nicht auf der Seite. "
                                          "Bitte selbst eintragen oder die 3MF-Datei laden.", parent=self)

    def calc(self):
        return sale_price(self.store.settings, self.spool(), num(self.e_g.var.get(), 0) or 0, self.e_h.hours(),
                          self.more_values() if hasattr(self, "more_rows") else ())

    def suggest_price(self):
        c = self.calc()
        self.v_price.set(f"{c['price']:.2f}".replace(".", ","))

    def update_info(self, *_):
        if not hasattr(self, "info"):
            return
        sp, g, qty = self.spool(), num(self.e_g.var.get(), 0) or 0, max(num(self.e_qty.var.get(), 1) or 1, 1)
        c = self.calc()
        lines = []
        for k, (sp_, g_) in enumerate([(sp, g)] + (self.more_values() if hasattr(self, "more_rows") else [])):
            if not sp_:
                continue
            other = sum(gg * max(o.get("qty", 1), 1) for o in self.store.orders
                        if o is not self.order and o.get("status") in ("Offen", "Druckt") and not o.get("booked")
                        for uu, gg in order_parts(o) if uu == sp_["uid"])
            left = sp_.get("remaining_g", 0) - other - g_ * qty
            lines.append(("✓ " if left >= 0 else "⚠ ") + (f"{sp_.get('color_name') or spool_label(sp_)}: " if k or self.more_rows else "") +
                         ("Farbe da – " if left >= 0 else "Reicht nicht – ") +
                         f"braucht {fmt_g(g_ * qty)}, auf der Spule {fmt_g(sp_.get('remaining_g', 0))}" +
                         (f", andere Aufträge {fmt_g(other)}" if other else "") +
                         ("" if left >= 0 else f" → fehlen {fmt_g(-left)}"))
        if not lines:
            lines.append("Noch keine Spule gewählt – dann wird mit 20 €/kg gerechnet.")
        lines.append(f"Kosten pro Stück: Filament {fmt_eur(c['material'])} · Strom {fmt_eur(c['power'])} · "
                     f"Druckstunden {fmt_eur(c['machine'])} → {fmt_eur(c['cost'])}")
        price = num(self.v_price.get(), 0) or 0
        lines.append(f"Vorschlag: {fmt_eur(c['price'])} pro Stück" +
                     (f" · gesamt {fmt_eur(price * qty)}, Gewinn {fmt_eur((price - c['cost']) * qty)}" if price else ""))
        self.info.config(text="\n".join(lines))

    def ok(self):
        if not self.e_cust.get().strip() and not self.e_name.var.get().strip():
            messagebox.showwarning(APP_NAME, "Bitte mindestens Kunde oder Druck eintragen.", parent=self)
            return
        sp = self.spool()
        self.result = {"customer": self.e_cust.get().strip(), "name": self.e_name.var.get().strip(),
                       "spool_uid": sp["uid"] if sp else "", "grams": num(self.e_g.var.get(), 0) or 0,
                       "hours": self.e_h.hours(), "qty": max(int(num(self.e_qty.var.get(), 1) or 1), 1),
                       "price": num(self.v_price.get(), 0) or 0, "status": self.c_status.get(),
                       "paid": self.v_paid.get(), "note": self.e_note.var.get().strip(), "link": self.v_link.get().strip(),
                       "more": [{"spool_uid": s_["uid"] if s_ else "", "grams": g_} for s_, g_ in self.more_values()],
                       "files": self.files, "_files_add": list(self.files_add), "_files_del": list(self.files_del)}
        self.destroy()


# ----------------------------------------------------------------- Hauptfenster
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.k = max(1.0, self.winfo_fpixels("1i") / 96)     # Windows-Vergrößerung (125 %, 150 % …)
        self.geometry(f"{round(1400 * self.k)}x{round(860 * self.k)}")
        self.minsize(round(1000 * self.k), round(620 * self.k))
        self.gross_starten()
        self.maler = oberflaeche.Maler()
        self._schriften = {}
        self.store = Store(DATA_FILE)
        set_kallax(self.store.settings.get("kallax_layout", "quer"))
        self.swatches = {}
        self._mainq = queue.Queue()          # Ergebnisse aus Hintergrund-Threads → Oberfläche
        self.after(150, self._drain)
        self.set_icon()
        if not self.store.settings.get("ui5"):               # neues Aussehen einmalig einschalten, danach frei wählbar
            self.store.settings.update(ui5=True, theme="Neon")
        self.apply_theme(initial=True)

        self.menue = oberflaeche.Menue(self)
        self.menue.pack(side="left", fill="y")
        self.nb = ttk.Notebook(self, style="Menue.TNotebook")
        self.nb.pack(fill="both", expand=True)
        self.build_stock()
        self.build_regal()
        self.build_plan()
        self.build_orders()
        self.build_models()
        self.build_history()
        self.build_stats()
        self.build_insights()
        self.build_calc()
        self.build_settings()
        self.menue.fuellen()
        self.nb.bind("<<NotebookTabChanged>>", lambda e: (self.draw_stats(), self.draw_regal()), add="+")

        self.status = ttk.Label(self, text=f"Daten: {DATA_FILE}", style="Status.TLabel", anchor="w")
        self.status.pack(fill="x", padx=10, pady=(6, 0))
        self._ach_cache = (0, [])
        self.duck = Duck(self, self)
        self.duck.cv.pack_configure(before=self.nb)
        self.protocol("WM_DELETE_WINDOW", lambda: self.duck.goodbye(self.destroy))

        self.refresh()
        st = self.store.settings
        if st.get("ha_auto_sync"):
            self.after(800, self.sync_ha)
        if st.get("start_warning"):
            self.after(600, self.start_warning)
        self.schedule_sync(1200)
        self.watch_seen, self.watch_sizes, self.watch_queue = None, {}, []
        self.inbox_queued, self.recent_prints = set(), {}
        self.after(1500, self.watch_tick)
        self.after(3000, self.run_backup)
        self.after(6000, self.advent_hint)
        self.after(4000, self.update_check)
        self.after(3500, self.whats_new)

    # ---------- Neue Oberfläche
    def gross_starten(self):
        try:
            if sys.platform == "win32":
                self.state("zoomed")
            else:
                self.attributes("-zoomed", True)
        except tk.TclError:
            pass

    def textbreite(self, text, schrift):
        if schrift not in self._schriften:
            self._schriften[schrift] = tkfont.Font(font=schrift)
        return self._schriften[schrift].measure(text)

    def kuerzen(self, text, schrift, breite):
        """Text mit … abschneiden, wenn er nicht in die Breite passt."""
        if self.textbreite(text, schrift) <= breite:
            return text
        while text and self.textbreite(text + "…", schrift) > breite:
            text = text[:-1]
        return text.rstrip() + "…"

    def fm_kurz(self, s):
        return f"{s.get('material', '')} {s.get('color_name', '')}".strip() or spool_label(s)

    def advent_zeit(self):
        return date.today().month == 12 and date.today().day <= 26

    def lager_liste(self, an):
        """Zwischen den großen Kacheln und der alten Liste umschalten."""
        self.lager_ist_liste = an
        if an:
            self.lager.pack_forget()
            self.liste.pack(fill="both", expand=True)
        else:
            self.liste.pack_forget()
            self.lager.pack(fill="both", expand=True)
            self.lager.aktualisieren()

    def markiert(self):
        """Ausgewählte Spulen – aus der Liste oder die angeklickte Kachel."""
        if not self.lager_ist_liste:
            s = self.lager.gewaehlt()
            return [s] if s else []
        return [s for s in (self.store.get(int(i)) for i in self.tv.selection()) if s]

    # ---------- Optik
    def set_icon(self):
        try:
            self._icon = tk.PhotoImage(data=ICON_PNG_B64)
            self.iconphoto(True, self._icon)
        except tk.TclError:
            pass
        ico = os.path.join(app_dir(), "filament.ico")
        if sys.platform == "win32" and os.path.exists(ico):
            try:
                self.iconbitmap(default=ico)
            except tk.TclError:
                pass

    def apply_theme(self, initial=False):
        theme = self.store.settings.get("theme", "Hell")
        p = self.pal = PALETTES.get(theme, PALETTES["Hell"])
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        self.configure(bg=p["bg"])
        base = ("Segoe UI", 11)
        st.configure(".", background=p["bg"], foreground=p["ink"], font=base, bordercolor=p["border"],
                     lightcolor=p["border"], darkcolor=p["border"], troughcolor=p["bg"],
                     fieldbackground=p["field"], insertcolor=p["ink"], selectbackground=p["acc"],
                     selectforeground=p.get("on_acc", "#ffffff"))
        st.configure("TFrame", background=p["bg"])
        st.configure("Card.TFrame", background=p["card"])
        st.configure("TLabel", background=p["bg"], foreground=p["ink"])
        st.configure("TNotebook", background=p["bg"], borderwidth=0)
        st.layout("Menue.TNotebook", [("Notebook.client", {"sticky": "nswe"})])
        st.layout("Menue.TNotebook.Tab", [])                  # Reiter oben weg – dafür gibt es das Menü links
        st.configure("Menue.TNotebook", background=p["bg"], borderwidth=0, tabmargins=0)
        st.configure("TNotebook.Tab", padding=(16, 8), font=("Segoe UI", 10, "bold"), background=p["head"], foreground=p["muted"])
        st.map("TNotebook.Tab", background=[("selected", p["card"])], foreground=[("selected", p["acc"])])
        st.configure("TButton", padding=(9, 8), width=-4, background=p["btn"], foreground=p["ink"])
        st.map("TButton", background=[("active", p["border"])])
        st.configure("Accent.TButton", background=p["acc"], foreground=p.get("on_acc", "#ffffff"))
        st.map("Accent.TButton", background=[("active", p["acc2"])])
        st.configure("TEntry", fieldbackground=p["field"], foreground=p["ink"])
        st.configure("TCombobox", fieldbackground=p["field"], foreground=p["ink"], background=p["btn"], arrowcolor=p["ink"])
        st.map("TCombobox", fieldbackground=[("readonly", p["field"])], foreground=[("readonly", p["ink"])],
               selectbackground=[("readonly", p["field"])], selectforeground=[("readonly", p["ink"])])
        st.configure("TCheckbutton", background=p["bg"], foreground=p["ink"], indicatorbackground=p["field"])
        st.map("TCheckbutton", background=[("active", p["bg"])])
        st.configure("TScrollbar", background=p["btn"], arrowcolor=p["ink"])
        st.map("TScrollbar", background=[("disabled", p["bg"]), ("active", p["border"])], arrowcolor=[("disabled", p["bg"])])
        st.configure("Treeview", rowheight=round(34 * self.k), font=base, fieldbackground=p["card"], background=p["card"], foreground=p["ink"])
        st.map("Treeview", background=[("selected", p["acc"])], foreground=[("selected", p.get("on_acc", "#ffffff"))])
        st.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(6, 6), background=p["head"], foreground=p["ink"])
        st.map("Treeview.Heading", background=[("active", p["border"])])
        st.configure("H1.TLabel", font=("Segoe UI", 20, "bold"))
        st.configure("H2.TLabel", font=("Segoe UI", 12, "bold"))
        st.configure("Big.TLabel", font=("Segoe UI", 34, "bold"), foreground=p["acc"], background=p["card"])
        st.configure("Stat.TLabel", font=("Segoe UI", 22, "bold"), background=p["card"])
        st.configure("CardText.TLabel", background=p["card"])
        st.configure("CardMuted.TLabel", background=p["card"], foreground=p["muted"])
        st.configure("Muted.TLabel", foreground=p["muted"])
        st.configure("Warn.TLabel", foreground=p["warn"])
        st.configure("Status.TLabel", foreground=p["muted"], font=("Segoe UI", 9))
        self.option_add("*TCombobox*Listbox.background", p["field"])
        self.option_add("*TCombobox*Listbox.foreground", p["ink"])
        self.option_add("*TCombobox*Listbox.selectBackground", p["acc"])
        self.option_add("*TCombobox*Listbox.selectForeground", p.get("on_acc", "#ffffff"))
        dark_titlebar(self, theme != "Hell")
        if not initial:
            if hasattr(self, "lbl_logo"):
                self.lbl_logo.configure(image=self.theme_logo())
            for tv in (self.tv, self.htv):
                tv.tag_configure("low", background=p["low"])
                tv.tag_configure("empty", foreground=p["muted"])
                tv.tag_configure("dry", foreground=p["warn"])
            self.menue.zeigen()
            self.lager.farben()
            self.draw_stats()
            if hasattr(self, "settings_canvas"):
                self.settings_canvas.configure(bg=p["bg"])
            self.place_watermark()
            if hasattr(self, "s_brands"):
                self.s_brands.configure(bg=p["field"], fg=p["ink"], insertbackground=p["ink"])
            if hasattr(self, "duck"):
                self.duck.cv.configure(bg=p["bg"])

    def call_main(self, fn, *args):
        """Thread-sicher: fn wird im Haupt-Thread ausgeführt."""
        self._mainq.put((fn, args))

    def _drain(self):
        try:
            while True:
                fn, args = self._mainq.get_nowait()
                try:
                    fn(*args)
                except Exception as e:
                    self.set_status(f"Fehler: {e}")
        except queue.Empty:
            pass
        self.after(150, self._drain)

    def set_status(self, text):
        self.status.config(text=text)

    def persist(self):
        self.store.save()
        self.refresh()
        if self.store.settings.get("ha_auto_sync"):
            self.sync_ha()
        self.schedule_sync(1500)

    # ---------- Cloud-Sync
    def schedule_sync(self, ms=1500):
        st = self.store.settings
        if not (st.get("sync_enabled") and st.get("sb_refresh")):
            return
        if getattr(self, "_sync_job", None):
            self.after_cancel(self._sync_job)
        self._sync_job = self.after(ms, self.sync_now)

    def sync_now(self, manual=False):
        self._sync_job = None
        st = self.store.settings
        if not st.get("sb_refresh"):
            if manual:
                messagebox.showinfo(APP_NAME, "Bitte zuerst unter Einstellungen bei der Cloud anmelden.")
            return
        if getattr(self, "_syncing", False):
            self.schedule_sync(3000)
            return
        self._syncing = True
        local = self.store.doc()
        cloud = Cloud(dict(st))

        def run():
            try:
                remote = cloud.pull()
                merged = merge_docs(local, remote)
                if remote is None or json.dumps(merged, sort_keys=True) != json.dumps(remote, sort_keys=True):
                    cloud.push(merged)
                self.call_main(self._sync_done, merged, cloud.st, None)
            except Exception as e:
                self.call_main(self._sync_done, None, cloud.st, e)

        threading.Thread(target=run, daemon=True).start()

    def _sync_done(self, merged, cst, err):
        self._syncing = False
        st = self.store.settings
        for k in ("sb_access", "sb_refresh", "sb_exp", "sb_uid"):
            st[k] = cst.get(k, st.get(k))
        if err:
            self.set_sync_status(f"✗ Sync fehlgeschlagen: {err}")
        else:
            current = self.store.doc()
            final = merge_docs(current, merged)       # Änderungen während des Syncs behalten
            before = json.dumps(current, sort_keys=True)
            self.store.apply_doc(final)
            if json.dumps(final, sort_keys=True) != before:
                self.refresh()
                if st.get("ha_auto_sync"):
                    self.sync_ha()
            if json.dumps(final, sort_keys=True) != json.dumps(merged, sort_keys=True):
                self.schedule_sync(1000)
            self.set_sync_status(f"✓ Synchronisiert um {datetime.now():%H:%M:%S}")
            self.after(200, self.process_jobs)
        self.store.write()
        if st.get("sync_enabled"):
            if getattr(self, "_poll_job", None):
                self.after_cancel(self._poll_job)
            self._poll_job = self.after(30000, self.sync_now)

    def set_sync_status(self, text):
        if hasattr(self, "lbl_sync"):
            self.lbl_sync.config(text=text)
        self.set_status(text)

    def swatch(self, color, color2=""):
        key = f"{color}|{color2}"
        if key not in self.swatches:
            img = tk.PhotoImage(width=18, height=18)
            img.put("#555555", to=(0, 0, 18, 18))
            try:
                img.put(color, to=(1, 1, 17, 17))
            except tk.TclError:
                img.put("#888888", to=(1, 1, 17, 17))
            if color2:                                  # zweifarbig: untere rechte Hälfte in der 2. Farbe
                try:
                    for y in range(1, 17):
                        img.put(color2, to=(max(1, 17 - y), y, 17, y + 1))
                except tk.TclError:
                    pass
            self.swatches[key] = img
        return self.swatches[key]

    def make_tree(self, parent, cols, heads, widths, right=(), tree=False):
        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True)
        tv = ttk.Treeview(wrap, columns=cols, show="tree headings" if tree else "headings", selectmode="browse")
        if tree:
            tv.column("#0", width=44, stretch=False, anchor="center")
        for c, h, w in zip(cols, heads, widths):
            if tree:
                tv.heading(c, text=h, command=lambda c=c: self.sort_by(c))
            else:
                tv.heading(c, text=h)
            tv.column(c, width=round(w * 1.2 * self.k), anchor="e" if c in right else "w", stretch=c in ("notiz", "druck"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        tv.tag_configure("low", background=self.pal["low"])
        tv.tag_configure("empty", foreground=self.pal["muted"])
        tv.tag_configure("dry", foreground=self.pal["warn"])
        tv.tag_configure("sealed", font=("Segoe UI", 10, "italic"))
        tv.tag_configure("ordered", foreground=self.pal["muted"], font=("Segoe UI", 10, "italic"))
        return tv

    # ---------- Tab: Lager
    def build_stock(self):
        tab = ttk.Frame(self.nb)
        self.nb.add(tab, text="Lager")
        self.tab_lager = tab
        self.lager_ist_liste = False
        f = self.liste = ttk.Frame(tab, padding=12)            # alte Liste, über „Mehr …“ erreichbar
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.img_logos = {"Neon": load_image("logo_neon.png")}
        self.img_logo = load_image("logo_klein.png")
        if self.img_logo:
            self.lbl_logo = ttk.Label(top, image=self.theme_logo())
            self.lbl_logo.pack(side="left", padx=(0, 12))
        head_txt = ttk.Frame(top)
        head_txt.pack(side="left")
        self.lbl_summary = ttk.Label(head_txt, text="", style="H1.TLabel")
        self.lbl_summary.pack(anchor="w")
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self.refresh())
        ttk.Button(top, text="CSV-Export", command=self.export_csv).pack(side="right", padx=(10, 0))
        ttk.Button(top, text="Fehlende Etiketten", command=self.qr_missing).pack(side="right", padx=(10, 0))
        ttk.Button(top, text="QR-Etiketten", command=lambda: self.qr_labels()).pack(side="right", padx=(10, 0))
        ttk.Button(top, text="Musterplättchen", command=self.make_swatches).pack(side="right", padx=(10, 0))
        if self.advent_zeit():
            ttk.Button(top, text="🎄 Adventskalender", command=self.advent_dialog).pack(side="right", padx=(10, 0))
        ttk.Button(top, text="Import", command=self.import_csv).pack(side="right", padx=(10, 0))
        ttk.Entry(top, textvariable=self.search, width=22).pack(side="right")
        ttk.Label(top, text="Suchen:").pack(side="right", padx=6)
        self.lbl_sub = ttk.Label(head_txt, text="", style="Muted.TLabel")
        self.lbl_sub.pack(anchor="w")
        ttk.Frame(f, height=10).pack(fill="x")

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(0, 8))
        ttk.Button(btns, text="← Kacheln", command=lambda: self.lager_liste(False)).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="+ Neue Spule", style="Accent.TButton", command=self.add_spool).pack(side="left")
        ttk.Button(btns, text="Verbrauch", command=self.use_spool).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="Slicer-Datei …", command=self.use_from_file).pack(side="left", padx=6)
        ttk.Button(btns, text="Nachwiegen", command=self.weigh_spool).pack(side="left")
        ttk.Button(btns, text="Getrocknet", command=self.mark_dried).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="Eingeschweißt ⇄ offen", command=self.toggle_sealed).pack(side="left", padx=6)
        ttk.Button(btns, text="Bearbeiten", command=self.edit_spool).pack(side="left")
        ttk.Button(btns, text="Duplizieren", command=self.dup_spool).pack(side="left", padx=6)
        ttk.Button(btns, text="Löschen", command=self.del_spool).pack(side="left")

        cols = ("id", "farbe", "material", "hersteller", "fach", "ort", "rest", "fuellung", "trocken", "temp", "preis", "bew", "notiz")
        heads = ("#", "Farbe", "Material", "Hersteller", "Fach", "Lagerort", "Rest", "Füllstand", "Trocken seit", "°C", "€/kg", "Bewertung", "Notiz")
        widths = (36, 105, 80, 90, 44, 90, 70, 175, 115, 70, 52, 78, 90)
        self.tv = self.make_tree(f, cols, heads, widths, right=("id", "rest", "preis"), tree=True)
        self.tv.configure(selectmode="extended")
        self.tv.bind("<Button-3>", self.stock_menu)
        self.wm_imgs = {"Hell": load_image("wasserzeichen_hell.png"), "Dunkel": load_image("wasserzeichen_dunkel.png")}
        self.wm = tk.Label(self.tv.master, bd=0, highlightthickness=0, cursor="arrow")
        self.wm.bind("<Button-1>", lambda e: self.tv.selection_set(()))
        self.tv.bind("<Configure>", lambda e: self.after_idle(self.place_watermark), add="+")
        self.tv.bind("<Double-1>", lambda e: self.use_spool())
        self.sort_key, self.sort_rev = "id", False
        ttk.Label(f, text="Rot = fast leer · Orange = trocknen fällig · Kursiv = eingeschweißt · Doppelklick = buchen · Rechtsklick = alle Aktionen · Strg+Klick = mehrere",
                  style="Muted.TLabel").pack(anchor="w", pady=(6, 0))
        self.lager = oberflaeche.Lager(self, tab, sys.modules[__name__])
        self.lager.pack(fill="both", expand=True)

    def theme_logo(self):
        return self.img_logos.get(self.store.settings.get("theme")) or self.img_logo

    def place_watermark(self):
        """Logo blass im freien Bereich der Spulenliste – verschwindet, wenn die Liste voll ist."""
        if not hasattr(self, "wm"):
            return
        img = self.wm_imgs.get(self.store.settings.get("theme", "Hell"))
        if not img:
            self.wm.place_forget()
            return
        self.wm.configure(image=img, bg=self.pal["card"])
        rows = len(self.tv.get_children())
        free = self.tv.winfo_height() - 34 - rows * round(34 * self.k)
        if free < img.height() + 24:                       # wenig Platz → halbe Größe
            key = (self.store.settings.get("theme", "Hell"), "klein")
            if key not in self.wm_imgs:
                self.wm_imgs[key] = img.subsample(2)
            img = self.wm_imgs[key]
            self.wm.configure(image=img)
        if free > img.height() + 24 and self.tv.winfo_width() > img.width() + 40:
            self.wm.place(in_=self.tv, relx=0.5, rely=1.0, y=-(free - img.height()) // 2, anchor="s")
        else:
            self.wm.place_forget()

    def sort_by(self, col):
        self.sort_rev = not self.sort_rev if self.sort_key == col else False
        self.sort_key = col
        self.refresh()

    def current(self):
        if not self.lager_ist_liste:
            return self.lager.gewaehlt()
        sel = self.tv.selection()
        return self.store.get(int(sel[0])) if sel else None

    def selected(self):
        s = self.current()
        if not s:
            messagebox.showinfo(APP_NAME, "Bitte zuerst eine Spule auswählen.")
        return s

    def add_spool(self):
        r = SpoolDialog(self).show()
        if r:
            rest = r.pop("remaining_g")
            r.update(id=self.store.new_id(), added=today(), uid=new_uid())
            self.store.set_rest(r, rest)
            place, r["fach"] = r.get("fach", ""), ""
            self.store.spools.append(r)
            back = place_spool(self.store, r, place)
            remember(self.store, r)
            self.persist()
            self.set_status(f"Spule {spool_label(r)} angelegt.")
            if r.get("ordered"):
                self.duck.say("Bestellt! Ich sag Bescheid, wenn du sie als angekommen markierst. 📦", 5)
            elif is_printer_slot(r.get("fach", "")):
                self.duck.say(f"Die neue Spule steckt jetzt im {slot_title(r['fach'])}. 🦆" +
                              (f" {spool_label(back)} hab ich zurück in Fach {back.get('fach') or '?'} gelegt." if back else ""), 6)
            elif r.get("fach"):
                self.duck.say(f"Ab ins Fach {r['fach']} mit der neuen Spule! 🦆", 5)

    def edit_spool(self):
        s = self.selected()
        if s:
            r = SpoolDialog(self, s).show()
            if r:
                if s.get("sealed") and not r["sealed"]:
                    r["opened"] = today()
                if s.get("ordered") and not r["ordered"]:
                    r["added"] = today()          # gerade angekommen
                changed = any(s.get(k) != r.get(k) for k in ("brand", "material", "price", "location", "color_name", "color", "temp_nozzle", "temp_bed", "shop_url"))
                rest = r.pop("remaining_g")
                place = r.pop("fach", s.get("fach", ""))
                s.update(r)
                back = place_spool(self.store, s, place)
                if abs(rest - s.get("remaining_g", 0)) > 0.05:
                    self.store.set_rest(s, rest)
                if changed:
                    remember(self.store, s)
                self.persist()
                if back:
                    self.set_status(f"{spool_label(back)} war am Drucker – liegt jetzt wieder in Fach {back.get('fach') or '(ohne Fach)'}.")

    def dup_spool(self):
        s = self.selected()
        if s:
            c = dict(s, id=self.store.new_id(), added=today(), dried="", location="", sealed=True, opened="",
                     uid=new_uid())
            self.store.set_rest(c, s["net_g"])
            self.store.spools.append(c)
            remember(self.store, c)
            self.persist()
            self.set_status(f"Neue volle, eingeschweißte Spule {spool_label(c)} angelegt.")

    def del_spool(self):
        s = self.selected()
        if s and messagebox.askyesno(APP_NAME, f"Spule {spool_label(s)} wirklich löschen?"):
            self.store.spools.remove(s)
            self.persist()

    def toggle_sealed(self):
        sel = self.markiert()
        sel = [s for s in sel if s]
        if not sel:
            messagebox.showinfo(APP_NAME, "Bitte zuerst eine oder mehrere Spulen auswählen (Strg/Shift + Klick).")
            return
        make_sealed = not all(s.get("sealed") for s in sel)
        for s in sel:
            if make_sealed:
                s["sealed"] = True
            elif s.get("sealed"):
                s["sealed"], s["opened"] = False, today()
        self.persist()
        what = "als eingeschweißt markiert" if make_sealed else "als geöffnet markiert (Trocknungs-Uhr läuft ab heute)"
        self.set_status(f"{len(sel)} Spule(n) {what}.")

    def mark_dried(self):
        s = self.selected()
        if s:
            s["dried"] = today()
            self.persist()
            self.set_status(f"{spool_label(s)} als heute getrocknet markiert.")

    def book(self, r):
        more = r.pop("more", [])
        base = {k: r[k] for k in ("name", "failed", "pct", "file", "project", "fail_reason") if k in r}
        self.book_one(r)
        for m in more:                    # weitere Farben desselben Drucks – Zeit und Strom nur einmal rechnen
            self.book_one(dict(base, hours=0, cost_power=0, cost_machine=0, **m))
        if more:
            self.set_status(f"„{r['name']}“ gebucht: " + " + ".join(f"{fmt_g(x['grams'])} {x['spool']}" for x in self.store.history[len(more)::-1]))

    def book_one(self, r):
        s = r.pop("spool")
        if s.get("sealed"):
            s["sealed"], s["opened"] = False, today()
        r.update(spool_id=s["id"], spool_uid=s["uid"], spool=spool_label(s), material=s.get("material", ""),
                 date=datetime.now().strftime("%Y-%m-%d %H:%M"), t=now_ms(), uid=new_uid())
        self.store.history.insert(0, r)
        self.store.recompute()
        if r.get("file"):
            self.store.handled.append(os.path.normcase(r["file"]))
        self.persist()
        self.set_status(f"{fmt_g(r['grams'])} von {spool_label(s)} gebucht · Rest {fmt_g(s['remaining_g'])}.")
        if 0 < s["remaining_g"] < self.store.settings["low_threshold_g"]:
            messagebox.showwarning(APP_NAME, f"{spool_label(s)} ist fast leer: nur noch {fmt_g(s['remaining_g'])}.")

    def use_spool(self, info=None):
        if not self.store.spools:
            messagebox.showinfo(APP_NAME, "Leg zuerst eine Spule an.")
            return
        r = UseDialog(self, self.current(), info).show()
        if r:
            self.book(r)

    def use_from_file(self):
        if not self.store.spools:
            messagebox.showinfo(APP_NAME, "Leg zuerst eine Spule an.")
            return
        p = filedialog.askopenfilename(title="Slicer-Datei wählen", initialdir=self.store.settings.get("watch_folder") or None,
                                       filetypes=[("Slicer-Dateien", "*.gcode *.gco *.g *.3mf"), ("Alle Dateien", "*.*")])
        if not p:
            return
        try:
            info = parse_slicer_file(p)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Datei konnte nicht gelesen werden:\n{e}")
            return
        info["path"] = p
        self.use_spool(info)

    def weigh_spool(self):
        s = self.selected()
        if s:
            r = WeighDialog(self, s).show()
            if r:
                s["empty_g"] = r["empty_g"]
                f = learn_from_weigh(self.store, s, r["remaining_g"])
                self.store.set_rest(s, r["remaining_g"])
                self.persist()
                msg = f"{spool_label(s)}: Rest auf {fmt_g(s['remaining_g'])} gesetzt."
                if f:
                    msg += (f" Gelernt: {s.get('brand', '')} {s.get('material', '')} verbraucht etwa "
                            f"{abs(f - 1) * 100:.0f} % {'mehr' if f >= 1 else 'weniger'} als der Slicer sagt.")
                    self.duck.say(f"Ich hab was gelernt! Bei {s.get('brand', '')} {s.get('material', '')} rechne ich ab jetzt genauer. 🦆⚖️", 6)
                self.set_status(msg)

    CSV_COLS = ["Marke", "Material", "Farbe", "Farbcode", "Netto g", "Rest g", "Preis €", "Leerspule g",
                "Düse °C", "Bett °C", "Eingeschweißt", "Fach", "Lagerort", "Notiz"]

    def export_csv(self):
        p = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="filament_lager.csv", filetypes=[("CSV", "*.csv")])
        if not p:
            return
        de = lambda v: f"{v or 0:g}".replace(".", ",")
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(self.CSV_COLS)
            for s in sorted(self.store.spools, key=lambda x: x["id"]):
                w.writerow([s.get("brand", ""), s.get("material", ""), s.get("color_name", ""), s.get("color", ""),
                            de(s.get("net_g")), de(round(s.get("remaining_g", 0))), de(s.get("price")), de(s.get("empty_g")),
                            de(s.get("temp_nozzle")), de(s.get("temp_bed")), "ja" if s.get("sealed") else "nein",
                            s.get("fach", ""), s.get("location", ""), s.get("note", "")])
        self.set_status(f"Exportiert: {p}")

    def import_csv(self, path=None):
        """Spulen aus einer CSV-Datei übernehmen (z. B. eine Bestellung). Spalten wie beim Export."""
        p = path or filedialog.askopenfilename(title="Spulen importieren", filetypes=[("CSV", "*.csv"), ("Alle Dateien", "*.*")])
        if not p:
            return 0
        try:
            raw = open(p, encoding="utf-8-sig").read()
            delim = ";" if raw.count(";") >= raw.count(",") else ","
            rows = list(csv.DictReader(raw.splitlines(), delimiter=delim))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Datei konnte nicht gelesen werden:\n{e}")
            return 0

        def col(r, *names):
            for k, v in r.items():
                kk = (k or "").strip().lower()
                if any(kk.startswith(n) for n in names):
                    return (v or "").strip()
            return ""
        st, cap, made = self.store, int(self.store.settings.get("fach_capacity", 6)), []
        for r in rows:
            mat, name = col(r, "material"), col(r, "farbe", "color")
            if not (mat or name):
                continue
            net = num(col(r, "netto"), 1000) or 1000
            sp = {"brand": col(r, "marke", "hersteller", "brand"), "material": mat or "PLA", "color_name": name,
                  "color": col(r, "farbcode", "hex") or (st.settings.get("memory", {}).get("color", {}).get(name.lower()) or "#888888"),
                  "net_g": net, "price": num(col(r, "preis"), 0) or 0, "empty_g": num(col(r, "leer"), 150) or 150,
                  "temp_nozzle": num(col(r, "düse", "duese", "nozzle"), 0) or 0, "temp_bed": num(col(r, "bett", "bed"), 0) or 0,
                  "sealed": col(r, "eingeschwei", "versiegelt").lower() in ("ja", "j", "yes", "1", "x", "true"),
                  "fach": next((x for x in PRINTER_SLOTS if x.upper() == col(r, "fach").upper()), col(r, "fach").upper()), "location": col(r, "lagerort", "ort"), "note": col(r, "notiz"),
                  "diameter": 1.75, "dried": "", "opened": "", "added": today(), "id": st.new_id(), "uid": new_uid()}
            if sp["fach"] not in FAECHER and sp["fach"] not in [x.upper() for x in PRINTER_SLOTS]:
                sp["fach"] = suggest_fach(st.spools + made, sp["material"], cap, off=st.settings.get("fach_off")) or ""
            st.set_rest(sp, num(col(r, "rest"), net) if col(r, "rest") else net)
            made.append(sp)
        if not made:
            messagebox.showinfo(APP_NAME, "In der Datei wurden keine Spulen gefunden.")
            return 0
        if path is None and not messagebox.askyesno(APP_NAME, f"{len(made)} Spulen importieren?\n\n" +
                                                    "\n".join(f"• {spool_label(x)}" + (f" → Fach {x['fach']}" if x["fach"] else "") for x in made[:12])
                                                    + ("\n…" if len(made) > 12 else "")):
            return 0
        for sp in made:
            st.spools.append(sp)
            remember(st, sp)
        self.persist()
        self.set_status(f"{len(made)} Spulen importiert.")
        return len(made)

    # ---------- Start-Warnung
    def start_warning(self):
        st = self.store.settings
        if not st.get("start_warning"):
            return
        low = [s for s in self.store.spools if 0 < s["remaining_g"] < st["low_threshold_g"]]
        dry = [(s, dry_status(s, st)[0]) for s in self.store.spools if dry_status(s, st)[1]]
        maint = self.maint_due()
        if not low and not dry and not maint:
            return
        lines = []
        if low:
            lines.append("Fast leer:")
            lines += [f"   • {spool_label(s)} – nur noch {fmt_g(s['remaining_g'])}" for s in low[:8]]
        if dry:
            lines.append("\nTrocknen fällig:")
            lines += [f"   • {spool_label(s)} – seit {d} Tagen" for s, d in dry[:8]]
        if maint:
            lines.append("\nWartung fällig (Reiter „Auswertung“):")
            lines += [f"   • {m['name']}" for m in maint[:6]]
        lines.append("\n(Abschalten unter Einstellungen)")
        messagebox.showwarning(APP_NAME, "\n".join(lines))

    # ---------- Ordner-Wächter
    def list_slicer_files(self, folder):
        out = {}
        try:
            for e in os.scandir(folder):
                if e.is_file() and e.name.lower().endswith(SLICER_EXT):
                    out[os.path.normcase(e.path)] = (e.path, e.stat().st_size)
        except OSError:
            pass
        return out

    def watch_tick(self):
        try:
            st = self.store.settings
            folder = st.get("watch_folder", "")
            if st.get("ha_books"):                       # Home Assistant bucht schon → nichts anbieten, nur aufräumen
                self.watch_seen, self.watch_queue = None, []
                for path, _ in self.list_slicer_files(INBOX).values():
                    self.finish_file(path)
                return
            if st.get("watch_enabled") and folder and os.path.isdir(folder):
                files = self.list_slicer_files(folder)
                if self.watch_seen is None or self.watch_seen[0] != folder:
                    self.watch_seen = (folder, set(files))           # vorhandene Dateien ignorieren
                else:
                    seen = self.watch_seen[1]
                    for key, (path, size) in files.items():
                        if key in seen or key in self.store.handled:
                            continue
                        if self.watch_sizes.get(key) == size and size > 0:   # fertig geschrieben
                            seen.add(key)
                            self.watch_queue.append(path)
                        else:
                            self.watch_sizes[key] = size
            for key, (path, size) in sorted(self.list_slicer_files(INBOX).items()):   # Drucke direkt vom Slicer
                if key not in self.inbox_queued:
                    self.inbox_queued.add(key)
                    self.watch_queue.append(path)
            if self.watch_queue and not str(self.tk.call("grab", "current")) and self.store.spools:
                self.watch_prompt(self.watch_queue.pop(0))
        finally:
            self.after(3000, self.watch_tick)

    def finish_file(self, path):
        """Datei als erledigt markieren (Eingangs-Dateien werden nach 'erledigt' verschoben)."""
        if os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(os.path.abspath(INBOX)):
            try:
                os.makedirs(INBOX_DONE, exist_ok=True)
                os.replace(path, os.path.join(INBOX_DONE, os.path.basename(path)))
            except OSError:
                pass
        else:
            self.store.handled.append(os.path.normcase(path))
            self.store.save()

    def watch_prompt(self, path):
        if not os.path.exists(path):
            return
        try:
            info = parse_slicer_file(path)
        except Exception as e:
            self.set_status(f"Neue Datei {os.path.basename(path)} konnte nicht gelesen werden: {e}")
            self.finish_file(path)
            return
        info["path"] = path
        key = (info.get("name", ""), round(info["grams"], 1))     # gleicher Druck über Export UND Slicer-Eingang?
        now = time.time()
        if now - self.recent_prints.get(key, 0) < 900:
            self.finish_file(path)
            return
        self.recent_prints[key] = now
        self.deiconify()
        self.lift()
        hint = f"Neuer Druck erkannt: {fmt_g(info['grams'])}" + (f", {fmt_h(info['hours'])}" if info.get("hours") else "")
        self.set_status(hint)
        r = UseDialog(self, None, info, title=hint + " – auf welche Spule buchen?").show()
        if r:
            r["file"] = ""
            r["live"] = True                      # kommt direkt vom Slicer → Druck läuft gerade an
            self.book(r)
            if r.get("hours"):
                self.duck.say(f"Los geht's! „{r.get('name', 'Dein Druck')}“ läuft – ich tanz so lange auf dem Balken mit. 💃", 7)
        self.finish_file(path)


    # ---------- Tab: Regal (Kallax 4 × 3)
    def build_regal(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Regal")
        self.tab_regal = f
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Kallax-Regal & Drucker", style="H2.TLabel").pack(side="left")
        self.rg_q = tk.StringVar()
        self.rg_q.trace_add("write", lambda *_: self.draw_regal())
        ttk.Entry(top, textvariable=self.rg_q, width=26).pack(side="right")
        ttk.Label(top, text="Wo ist meine Spule?  ").pack(side="right")
        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        self.rg_cv = tk.Canvas(body, highlightthickness=0, bd=0)
        self.rg_cv.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.rg_cv.bind("<Configure>", lambda e: self.draw_regal())
        self.rg_cv.bind("<Button-1>", self.regal_click)
        side = ttk.Frame(body, style="Card.TFrame", padding=14)
        side.grid(row=0, column=1, sticky="nsew")
        self.rg_title = ttk.Label(side, text="Fach antippen", style="Stat.TLabel")
        self.rg_title.pack(anchor="w")
        self.rg_info = ttk.Label(side, text="", style="CardMuted.TLabel", justify="left")
        self.rg_info.pack(anchor="w", pady=(2, 8))
        self.rg_list = ttk.Treeview(side, columns=("s", "r"), show="tree headings", height=8, selectmode="browse")
        self.rg_list.heading("s", text="Spule")
        self.rg_list.heading("r", text="Rest")
        self.rg_list.column("#0", width=40, stretch=False)
        self.rg_list.column("s", width=200)
        self.rg_list.column("r", width=70, anchor="e")
        self.rg_list.pack(fill="both", expand=True)
        self.rg_list.bind("<Double-1>", lambda e: self.regal_open())
        bf = ttk.Frame(side, style="Card.TFrame")
        bf.pack(fill="x", pady=(8, 0))
        ttk.Button(bf, text="Bearbeiten", command=self.regal_open).pack(side="left")
        ttk.Button(bf, text="Spule hierher legen …", command=self.regal_move).pack(side="left", padx=6)
        self.rg_toggle = ttk.Button(bf, text="Fach abschalten", command=self.regal_toggle)
        self.rg_toggle.pack(side="left")
        self.rg_sel, self.rg_cells = None, {}

    def regal_click(self, e):
        for f, (x0, y0, x1, y1) in self.rg_cells.items():
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                self.rg_sel = f
                self.draw_regal()
                return

    def regal_toggle(self):
        if not self.rg_sel:
            messagebox.showinfo(APP_NAME, "Bitte zuerst links ein Fach anklicken.")
            return
        if is_printer_slot(self.rg_sel):                 # am Drucker: Spule zurück ins Regal
            inside = fach_spools(self.store.spools, self.rg_sel)
            if not inside:
                self.set_status(f"{slot_title(self.rg_sel)} ist schon leer.")
                return
            f = to_shelf(self.store, inside[0])
            self.persist()
            self.set_status(f"{spool_label(inside[0])} liegt wieder im Regal" + (f" – Fach {f}." if f else " (kein Fach frei)."))
            return
        off = list(self.store.settings.get("fach_off", []))
        if self.rg_sel in off:
            off.remove(self.rg_sel)
        else:
            off.append(self.rg_sel)
        # Fächer, die es in der aktuellen Regal-Ausrichtung nicht gibt (z. B. D3 bei „3 breit × 4 hoch“), ans Ende –
        # vorher ist das Sortieren daran abgestürzt und der Knopf hat scheinbar nichts gemacht.
        self.store.settings["fach_off"] = sorted(off, key=lambda f: (FAECHER.index(f) if f in FAECHER else 99, f))
        self.persist()
        self.set_status(f"Fach {self.rg_sel} " + ("abgeschaltet – wird nicht mehr als Lager genutzt." if self.rg_sel in off
                                                   else "wird wieder als Lager genutzt."))

    def regal_open(self):
        sel = self.rg_list.selection()
        s = self.store.by_uid(sel[0]) if sel else None
        if s:
            self.tv.selection_set(str(s["id"]))
            self.edit_spool()

    def regal_move(self):
        if not self.rg_sel:
            messagebox.showinfo(APP_NAME, "Bitte zuerst links ein Fach anklicken.")
            return
        if self.rg_sel in self.store.settings.get("fach_off", []):
            messagebox.showinfo(APP_NAME, f"Fach {self.rg_sel} ist abgeschaltet. Erst „Fach wieder nutzen“ klicken.")
            return
        d = Dialog(self, f"Spule in {slot_title(self.rg_sel)} legen" if is_printer_slot(self.rg_sel) else f"Spule in Fach {self.rg_sel} legen")
        cands = [s for s in self.store.spools if s.get("remaining_g", 0) > 0 and s.get("fach") != self.rg_sel and not s.get("ordered")]
        if is_printer_slot(self.rg_sel):                 # am Drucker zuerst die passenden Fächer nicht verstecken: alle zeigen
            cands.sort(key=lambda s: (s.get("color_name", "").lower(), s["id"]))
            busy = fach_spools(self.store.spools, self.rg_sel)
            if busy:
                ttk.Label(d.body, text=f"Gerade drin: {spool_label(busy[0])} – die kommt zurück ins Regal.",
                          style="Muted.TLabel").grid(row=d.row, column=0, columnspan=2, sticky="w", pady=(0, 6))
                d.row += 1
        cb = ttk.Combobox(d.body, state="readonly", width=44,
                          values=[f"{spool_label(s)}  ({s.get('fach') or 'ohne Fach'})" for s in cands])
        d.field("Spule", widget=cb)

        def ok():
            i = cb.current()
            if 0 <= i < len(cands):
                d.back = place_spool(self.store, cands[i], self.rg_sel)
                d.result = True
            d.destroy()
        d.ok = ok
        d.back = None
        d.buttons("Hierher legen")
        if d.show():
            self.persist()
            if d.back:
                self.set_status(f"{spool_label(d.back)} liegt wieder im Regal – Fach {d.back.get('fach') or '(ohne Fach)'}.")

    def draw_regal(self):
        if not hasattr(self, "rg_cv"):
            return
        p, cv, st = self.pal, self.rg_cv, self.store
        cv.configure(bg=p["bg"])
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 100 or H < 100:
            return
        cap = int(st.settings.get("fach_capacity", 6))
        off = set(st.settings.get("fach_off", []))
        q = self.rg_q.get().strip().lower()
        hits = {s.get("fach") for s in st.spools if q and s.get("remaining_g", 0) > 0 and
                q in f"{spool_label(s)} {s.get('note', '')}".lower()}
        pad, frame = 10, 14
        PW = max(180, min(290, W * 0.34))               # Platz rechts für den Drucker
        KW = W - PW - 16
        nc, nr = len(KALLAX_COLS), KALLAX_ROWS
        cw = (KW - 2 * frame - pad * (nc - 1)) / nc
        ch = (H - 2 * frame - pad * (nr - 1) - 18) / nr
        cv.create_rectangle(2, 2, KW - 2, H - 20, fill="#f2efe9" if p is PALETTES["Hell"] else "#2a2723", outline="")
        self.rg_cells = {}
        self.draw_printer(cv, KW + 16, 2, W - 2, H - 20, q, hits)
        for ri in range(KALLAX_ROWS):
            for ci, col in enumerate(KALLAX_COLS):
                f = f"{col}{ri + 1}"
                x0 = frame + ci * (cw + pad)
                y0 = frame + ri * (ch + pad)
                x1, y1 = x0 + cw, y0 + ch
                self.rg_cells[f] = (x0, y0, x1, y1)
                inside = fach_spools(st.spools, f)
                hit = f in hits
                outline = p["acc"] if (hit or f == self.rg_sel) else p["border"]
                if f in off:                                   # abgeschaltet: ausgegraut
                    cv.create_rectangle(x0, y0, x1, y1, fill=p["bg"], outline=outline if f == self.rg_sel else p["border"],
                                        width=3 if f == self.rg_sel else 1, stipple="gray50")
                    cv.create_text(x0 + 8, y0 + 6, text=f, anchor="nw", fill=p["border"], font=("Segoe UI", 10, "bold"))
                    cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="nicht genutzt" + (f"\n⚠ {len(inside)} Spule(n) drin" if inside else ""),
                                   fill=p["warn"] if inside else p["muted"], font=("Segoe UI", 9), justify="center")
                    continue
                cv.create_rectangle(x0, y0, x1, y1, fill=p["card"], outline=outline, width=4 if hit else (3 if f == self.rg_sel else 1))
                cv.create_text(x0 + 8, y0 + 6, text=f, anchor="nw", fill=p["muted"], font=("Segoe UI", 10, "bold"))
                n = len(inside)
                cv.create_text(x1 - 8, y0 + 6, text=f"{n}/{cap}", anchor="ne", fill=p["warn"] if n >= cap else p["muted"], font=("Segoe UI", 9))
                r = max(8, min(cw / 7, ch / 5))
                per_row = max(1, int((cw - 16) // (2 * r + 6)))
                for k, sp in enumerate(inside):
                    cx = x0 + 10 + r + (k % per_row) * (2 * r + 6)
                    cy = y0 + 30 + r + (k // per_row) * (2 * r + 6)
                    if cy + r > y1 - 12:
                        break
                    dim = q and not (q in f"{spool_label(sp)} {sp.get('note', '')}".lower())
                    cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=sp.get("color", "#888"),
                                   outline=p["border"] if dim else p["ink"], width=1 if dim else 2,
                                   stipple="gray25" if dim else "")
                    cv.create_oval(cx - r / 3, cy - r / 3, cx + r / 3, cy + r / 3, fill=p["card"], outline="")
                bw = (cw - 16) * min(1, n / cap)
                cv.create_rectangle(x0 + 8, y1 - 9, x1 - 8, y1 - 5, fill=p["border"], outline="")
                if bw:
                    cv.create_rectangle(x0 + 8, y1 - 9, x0 + 8 + bw, y1 - 5, fill=p["warn"] if n >= cap else p["acc"], outline="")
        loose = [s for s in st.spools if s.get("remaining_g", 0) > 0 and s.get("fach") not in FAECHER
                 and not is_printer_slot(s.get("fach", ""))]
        msg = f"{len(loose)} Spule(n) ohne Fach" if loose else "Alle Spulen haben ein Fach"
        msg += f"   ·   {len(FAECHER) - len(off)} von {len(FAECHER)} Fächern als Lager genutzt"
        if q:
            msg = (f"Gefunden in: {', '.join(sorted(h for h in hits if h))}" if any(hits) else "Nicht im Regal gefunden") + "   ·   " + msg
        cv.create_text(6, H - 4, text=msg, anchor="sw", fill=p["muted"], font=("Segoe UI", 9))
        # Seitenleiste
        self.rg_list.delete(*self.rg_list.get_children())
        if self.rg_sel and is_printer_slot(self.rg_sel):
            inside = fach_spools(st.spools, self.rg_sel)
            self.rg_title.config(text=slot_title(self.rg_sel))
            self.rg_info.config(text=(f"Steckt gerade: {spool_label(inside[0])}" + (f"\nKam aus Fach {inside[0]['fach_prev']}"
                                       if inside[0].get("fach_prev") else "")) if inside else "Frei – mit „Spule hierher legen“ einlegen.")
            self.rg_toggle.config(text="Zurück ins Regal")
            for sp in inside:
                self.rg_list.insert("", "end", iid=sp["uid"], image=self.swatch(sp.get("color", "#888"), sp.get("color2", "")),
                                    values=(spool_label(sp), fmt_g(sp["remaining_g"])))
        elif self.rg_sel:
            inside = fach_spools(st.spools, self.rg_sel)
            self.rg_title.config(text=f"Fach {self.rg_sel}")
            free = cap - len(inside)
            if self.rg_sel in off:
                self.rg_info.config(text="Nicht als Lager genutzt (ausgegraut)." + (" Spulen darin bitte umlegen." if inside else ""))
                self.rg_toggle.config(text="Fach wieder nutzen")
            else:
                self.rg_info.config(text=f"{len(inside)} von {cap} Plätzen belegt · " + (f"{free} frei" if free > 0 else "voll"))
                self.rg_toggle.config(text="Fach abschalten")
            for sp in inside:
                self.rg_list.insert("", "end", iid=sp["uid"], image=self.swatch(sp.get("color", "#888"), sp.get("color2", "")),
                                    values=(spool_label(sp), fmt_g(sp["remaining_g"])))


    def draw_printer(self, cv, x0, y0, x1, y1, q, hits):
        """Rechts neben dem Kallax: Kobra 4 mit ACE Pro (4 Fächer) oben drauf und dem Spulenhalter."""
        p, st = self.pal, self.store
        W = x1 - x0
        cv.create_text(x0 + W / 2, y0 + 10, text="Am Drucker", fill=p["muted"], font=("Segoe UI", 10, "bold"))

        def slot(f, sx0, sy0, sx1, sy1, label):
            self.rg_cells[f] = (sx0, sy0, sx1, sy1)
            inside = fach_spools(st.spools, f)
            sel, hit = f == self.rg_sel, f in hits
            cv.create_rectangle(sx0, sy0, sx1, sy1, fill=p["card"], outline=p["acc"] if (sel or hit) else p["border"],
                                width=4 if hit else 3 if sel else 1)
            cv.create_text((sx0 + sx1) / 2, sy0 + 9, text=label, fill=p["muted"], font=("Segoe UI", 8, "bold"))
            r = max(8, min((sx1 - sx0) / 2 - 6, (sy1 - sy0) / 2 - 14))
            cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2 + 6
            if inside:
                sp = inside[0]
                dim = q and not (q in f"{spool_label(sp)} {sp.get('note', '')}".lower())
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=sp.get("color", "#888"),
                               outline=p["border"] if dim else p["ink"], width=1 if dim else 2, stipple="gray25" if dim else "")
                cv.create_oval(cx - r / 3, cy - r / 3, cx + r / 3, cy + r / 3, fill=p["card"], outline="")
            else:
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=p["border"], dash=(3, 3))
                cv.create_text(cx, cy, text="frei", fill=p["muted"], font=("Segoe UI", 8))

        # Bambu Lab P1S ganz unten: AMS (4 Fächer) + Halter in einer Reihe
        p1h = max(70, min(104, (y1 - y0) * 0.24))
        p1t = y1 - p1h
        cv.create_rectangle(x0, p1t, x1, y1, fill="#3a3f47" if p is PALETTES["Hell"] else "#4a505a", outline="")
        cv.create_text(x0 + 8, p1t + 4, text="Bambu Lab P1S · AMS", anchor="nw", fill="#e5e7eb", font=("Segoe UI", 8, "bold"))
        s5 = (W - 10 - 4 * 5) / 5
        for i, f in enumerate(("AMS 1", "AMS 2", "AMS 3", "AMS 4", "P1S Halter")):
            sx = x0 + 5 + i * (s5 + 5)
            slot(f, sx, p1t + 18, sx + s5, y1 - 5, str(i + 1) if i < 4 else "Halter")
        y1 = p1t - 6

        # ACE Pro oben
        top = y0 + 24
        ace_h = min(170, (y1 - top) * 0.42)
        cv.create_rectangle(x0, top, x1, top + ace_h, fill="#3a3f47" if p is PALETTES["Hell"] else "#4a505a", outline="")
        cv.create_text(x0 + 8, top + 4, text="ACE Pro", anchor="nw", fill="#e5e7eb", font=("Segoe UI", 8, "bold"))
        sw = (W - 10 - 3 * 6) / 4
        for i in range(4):
            sx = x0 + 5 + i * (sw + 6)
            slot(f"ACE {i + 1}", sx, top + 18, sx + sw, top + ace_h - 5, str(i + 1))
        # Drucker
        pt = top + ace_h + 8
        hw = min(W * 0.36, 90)                          # Halter rechts
        bx1 = x1 - hw - 8
        pb = min(y1 - 4, pt + (bx1 - x0) * 1.2)
        cv.create_rectangle(x0, pt, bx1, pb, fill=p["head"], outline=p["border"], width=2)
        cv.create_rectangle(x0 + 8, pt + 10, bx1 - 8, pb - 26, fill=p["bg"], outline=p["border"])
        cv.create_line(x0 + 8, pt + 26, bx1 - 8, pt + 26, fill=p["border"], width=3)          # X-Achse
        mx = (x0 + bx1) / 2
        cv.create_rectangle(mx - 9, pt + 19, mx + 9, pt + 37, fill=p["acc"], outline="")        # Druckkopf
        cv.create_rectangle(x0 + 16, pb - 36, bx1 - 16, pb - 30, fill=p["border"], outline="")  # Druckbett
        h, prog = (self.duck.live_print() if hasattr(self, "duck") else (None, 0))
        cv.create_text(mx, pb - 13, text=(f"druckt · {int(prog * 100)} %" if h and prog < 1 else "Kobra 4"),
                       fill=p["acc"] if h and prog < 1 else p["muted"], font=("Segoe UI", 8, "bold"))
        slot("Halter", x1 - hw, pt, x1, pt + min(hw + 22, pb - pt), "Halter")

    # ---------- Tab: Planen (Druckwarteschlange + Einkaufsliste)
    def build_plan(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Planen")
        f.columnconfigure(0, weight=3)
        f.columnconfigure(1, weight=2)
        f.rowconfigure(1, weight=1)
        hl = ttk.Frame(f)
        hl.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(hl, text="Druckwarteschlange", style="H2.TLabel").pack(side="left")
        ttk.Button(hl, text="Löschen", command=self.queue_del).pack(side="right")
        ttk.Button(hl, text="Gedruckt → buchen", command=self.queue_done).pack(side="right", padx=6)
        ttk.Button(hl, text="🖨 Druck starten …", command=lambda: self.print_file()).pack(side="right")
        ttk.Button(hl, text="+ Geplanter Druck", style="Accent.TButton", command=self.queue_add).pack(side="right")
        qf = ttk.Frame(f)
        qf.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        self.qtv = self.make_tree(qf, ("name", "spule", "g", "zeit", "status"), ("Druck", "Spule", "Gramm", "Zeit", "Reicht?"),
                                  (170, 200, 70, 80, 150), right=("g", "zeit"))
        self.qtv.tag_configure("bad", foreground="#dc2626")
        hr = ttk.Frame(f)
        hr.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        ttk.Label(hr, text="Einkaufsliste", style="H2.TLabel").pack(side="left")
        ttk.Button(hr, text="Kopieren", command=self.copy_shopping).pack(side="right")
        ttk.Button(hr, text="Mindestbestand …", command=self.min_stock_dialog).pack(side="right", padx=6)
        self.shop = tk.Text(f, width=40, font=("Segoe UI", 10), bd=0, padx=12, pady=10, wrap="word")
        self.shop.grid(row=1, column=1, sticky="nsew")

    def queue_add(self, info=None):
        if not self.store.spools:
            messagebox.showinfo(APP_NAME, "Leg zuerst eine Spule an.")
            return
        r = UseDialog(self, self.current(), info, title="Geplanter Druck").show()
        if r:
            sp = r.pop("spool")
            self.store.queue.append({"uid": new_uid(), "t": now_ms(), "name": r["name"], "grams": r["grams"],
                                     "hours": r["hours"], "spool_uid": sp["uid"]})
            for m in r.get("more", []):           # mehrfarbig: jede Farbe als eigener Eintrag
                self.store.queue.append({"uid": new_uid(), "t": now_ms(), "name": r["name"], "grams": m["grams"],
                                         "hours": 0, "spool_uid": m["spool"]["uid"]})
            self.persist()

    def queue_done(self):
        sel = self.qtv.selection()
        q = next((x for x in self.store.queue if x["uid"] == (sel[0] if sel else "")), None)
        if not q:
            messagebox.showinfo(APP_NAME, "Bitte einen geplanten Druck auswählen.")
            return
        info = {"name": q["name"], "grams": q["grams"], "hours": q.get("hours", 0)}
        r = UseDialog(self, self.store.by_uid(q["spool_uid"]), info).show()
        if r:
            self.store.queue.remove(q)
            self.book(r)

    def queue_del(self):
        sel = self.qtv.selection()
        q = next((x for x in self.store.queue if x["uid"] == (sel[0] if sel else "")), None)
        if q and messagebox.askyesno(APP_NAME, f"„{q['name']}“ aus der Warteschlange löschen?"):
            self.store.queue.remove(q)
            self.persist()

    def shopping_list(self):
        st = self.store
        low = st.settings["low_threshold_g"]
        need = {}
        for q in st.queue:
            need[q["spool_uid"]] = need.get(q["spool_uid"], 0) + q["grams"]
        for o in st.orders:                     # offene Aufträge brauchen auch Filament
            if o.get("status") in ("Offen", "Druckt") and o.get("spool_uid"):
                need[o["spool_uid"]] = need.get(o["spool_uid"], 0) + o.get("grams", 0) * max(o.get("qty", 1), 1)
        groups = {}
        for s in st.spools:
            # bestellte Spulen ("unterwegs") zählen mit – sie sind ja schon Nachschub
            key = (s.get("brand", ""), s.get("material", ""), s.get("color_name", "") or s.get("color", ""))
            g = groups.setdefault(key, {"rest": 0, "need": 0, "price": s.get("price", 0)})
            g["rest"] += s.get("remaining_g", 0)
            g["need"] += need.get(s.get("uid"), 0)
        out, seen = [], set()
        for r, have, miss in min_stock_status(st):
            if miss:
                price = next((s.get("price", 0) for s in reversed(st.spools) if rule_match(r, s)), 0)
                out.append((rule_name(r), f"Mindestbestand {r.get('count', 1)} Spulen, da sind {have} – {miss}× nachkaufen", price,
                            self.shop_url_for(r.get("brand", ""), r.get("material", ""), r.get("color", ""))))
                seen.add((r.get("material", "").lower(), r.get("color", "").lower()))
        for (b, m, c), g in sorted(groups.items()):
            left = g["rest"] - g["need"]
            if left < low and (m.lower(), c.lower()) not in seen:
                why = f"nur noch {fmt_g(max(g['rest'], 0))}" + (f", Warteschlange & Aufträge brauchen {fmt_g(g['need'])}" if g["need"] else "")
                out.append((f"{b} {m} {c}".strip(), why, g["price"], self.shop_url_for(b, m, c)))
        return out

    def min_stock_dialog(self, pre=None):
        st = self.store
        d = Dialog(self, "Mindestbestand")
        ttk.Label(d.body, text="Wie viele Spulen sollen immer da sein?", style="H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(d.body, text="Gezählt werden Spulen mit mehr als der Warnmenge. Fehlt etwas, steht es auf der Einkaufsliste.",
                  style="Muted.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        tv = ttk.Treeview(d.body, columns=("r", "n", "h"), show="headings", height=7, selectmode="browse")
        for c, h, w in (("r", "Sorte", 260), ("n", "Soll", 50), ("h", "Da", 50)):
            tv.heading(c, text=h)
            tv.column(c, width=w, anchor="w" if c == "r" else "center")
        tv.grid(row=2, column=0, columnspan=2, sticky="ew")
        rules = copy.deepcopy(st.settings.get("min_stock", []))

        def fill():
            tv.delete(*tv.get_children())
            low = st.settings["low_threshold_g"]
            for i, r in enumerate(rules):
                have = sum(1 for s in st.spools if rule_match(r, s) and s.get("remaining_g", 0) > low)
                tv.insert("", "end", iid=str(i), values=(rule_name(r), r["count"], f"{have} {'✓' if have >= r['count'] else '⚠'}"))
        add = ttk.Frame(d.body)
        add.grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        cb_b = SearchCombo(add, ["(egal)"] + all_brands(st), width=14)
        cb_m = SearchCombo(add, by_usage(MATERIALS, st, "material"), width=10)
        cb_c = SearchCombo(add, sorted({s.get("color_name", "") for s in st.spools if s.get("color_name")}), width=14)
        v_n = tk.StringVar(value="2")
        for w, lbl in ((cb_b, "Marke"), (cb_m, "Material"), (cb_c, "Farbe")):
            ttk.Label(add, text=lbl).pack(side="left", padx=(0, 4))
            w.pack(side="left", padx=(0, 8))
        ttk.Spinbox(add, from_=1, to=20, textvariable=v_n, width=4).pack(side="left")
        ttk.Label(add, text=" Spulen").pack(side="left")
        cb_b.set((pre or {}).get("brand") or "(egal)")
        cb_m.set((pre or {}).get("material") or "PLA")
        cb_c.set((pre or {}).get("color_name") or "")

        def do_add():
            m, c = cb_m.get().strip(), cb_c.get().strip()
            if not (m and c):
                messagebox.showinfo(APP_NAME, "Bitte Material und Farbe angeben.", parent=d)
                return
            b = "" if cb_b.get() in ("", "(egal)") else cb_b.get().strip()
            n = max(1, int(num(v_n.get(), 1) or 1))
            for r in rules:
                if (r.get("brand", ""), r["material"].lower(), r["color"].lower()) == (b, m.lower(), c.lower()):
                    r["count"] = n
                    break
            else:
                rules.append({"brand": b, "material": m, "color": c, "count": n})
            fill()

        def do_del():
            sel = tv.selection()
            if sel:
                rules.pop(int(sel[0]))
                fill()
        bf = ttk.Frame(d.body)
        bf.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(bf, text="Hinzufügen / ändern", command=do_add).pack(side="left")
        ttk.Button(bf, text="Auswahl entfernen", command=do_del).pack(side="left", padx=6)
        d.row = 5

        def ok():
            st.settings["min_stock"] = rules
            d.result = True
            d.destroy()
        d.ok = ok
        d.buttons("Speichern")
        fill()
        if d.show():
            self.persist()

    def copy_shopping(self):
        items = self.shopping_list()
        txt = "Filament-Einkaufsliste\n" + "\n".join(f"- {n} ({w})" for n, w, _, _ in items) if items else "Nichts zu kaufen 🎉"
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.set_status("Einkaufsliste kopiert.")

    def refresh_plan(self):
        st = self.store
        self.qtv.delete(*self.qtv.get_children())
        left = {s["uid"]: s.get("remaining_g", 0) for s in st.spools}
        for q in st.queue:
            sp = st.by_uid(q["spool_uid"])
            left[q["spool_uid"]] = left.get(q["spool_uid"], 0) - q["grams"]
            ok = left[q["spool_uid"]] >= 0
            status = "✓ reicht" if ok else f"⚠ fehlen {fmt_g(-left[q['spool_uid']])}"
            self.qtv.insert("", "end", iid=q["uid"], tags=() if ok else ("bad",), values=(
                q["name"], spool_label(sp) if sp else "(gelöscht)", fmt_g(q["grams"]),
                fmt_h(q["hours"]) if q.get("hours") else "", status))
        p = self.pal
        self.shop.configure(bg=p["card"], fg=p["ink"], insertbackground=p["ink"])
        self.shop.delete("1.0", "end")
        items = self.shopping_list()
        if not items:
            self.shop.insert("end", "Alles da – nichts zu kaufen. 🎉\n\nHier erscheinen Sorten, von denen weniger als "
                             f"{fmt_g(st.settings['low_threshold_g'])} übrig sind (geplante Drucke eingerechnet), und alles, "
                             "was unter deinen Mindestbestand fällt.")
        for i, (n, w, price, url) in enumerate(items):
            self.shop.insert("end", f"☐  {n}   ", "b")
            tag = f"link{i}"
            self.shop.insert("end", "🛒 zum Shop", ("link", tag))
            self.shop.tag_bind(tag, "<Button-1>", lambda e, u=url: webbrowser.open(u))
            self.shop.insert("end", f"\n     {w}" + (f" · zuletzt {fmt_eur(price)}" if price else "") + "\n\n", "m")
        self.shop.tag_configure("b", font=("Segoe UI", 10, "bold"))
        self.shop.tag_configure("m", foreground=p["muted"])
        self.shop.tag_configure("link", foreground=p["acc"], underline=True)
        self.shop.tag_bind("link", "<Enter>", lambda e: self.shop.config(cursor="hand2"))
        self.shop.tag_bind("link", "<Leave>", lambda e: self.shop.config(cursor=""))


    # ---------- Tab: Aufträge (Drucke für andere)
    def build_orders(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Aufträge")
        f.columnconfigure(0, weight=3)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(2, weight=1)
        hl = ttk.Frame(f)
        hl.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.lbl_orders = ttk.Label(hl, text="", style="H2.TLabel")
        self.lbl_orders.pack(side="left")
        bt = ttk.Frame(f)
        bt.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        ttk.Button(bt, text="+ Neuer Auftrag", style="Accent.TButton", command=self.order_add).pack(side="left")
        ttk.Button(bt, text="Bearbeiten", command=self.order_edit).pack(side="left", padx=6)
        ttk.Button(bt, text="Nächster Schritt ▸", command=self.order_next).pack(side="left")
        ttk.Button(bt, text="Bezahlt ⇄", command=self.order_paid).pack(side="left", padx=6)
        ttk.Button(bt, text="🖨 Drucken …", command=self.order_print).pack(side="left", padx=(0, 6))
        ttk.Button(bt, text="Angebot …", command=self.order_offer).pack(side="left")
        ttk.Button(bt, text="Rechnung …", command=self.order_invoice).pack(side="left", padx=(6, 0))
        ttk.Button(bt, text="Löschen", command=self.order_del).pack(side="left", padx=6)
        self.v_show_done = tk.BooleanVar(value=False)
        ttk.Checkbutton(bt, text="Abgeholte zeigen", variable=self.v_show_done, command=self.refresh_orders).pack(side="right")
        of = ttk.Frame(f)
        of.grid(row=2, column=0, sticky="nsew", padx=(0, 12))
        self.otv = self.make_tree(of, ("kunde", "druck", "farbe", "n", "check", "preis", "stand", "bezahlt"),
                                  ("Kunde", "Was", "Farbe / Spule", "Stk.", "Filament?", "Preis", "Stand", "Bezahlt"),
                                  (110, 150, 150, 40, 130, 80, 75, 70), right=("n", "preis"))
        self.otv.tag_configure("bad", foreground="#dc2626")
        self.otv.tag_configure("done", foreground=self.pal["muted"])
        self.otv.bind("<Double-1>", lambda e: self.order_edit())
        self.otv.bind("<Button-3>", self.order_menu)
        cf = ttk.Frame(f)
        cf.grid(row=2, column=1, sticky="nsew")
        ttk.Label(cf, text="Kunden", style="H2.TLabel").pack(anchor="w", pady=(0, 6))
        self.ctv = self.make_tree(cf, ("name", "n", "summe", "offen"), ("Name", "Aufträge", "Summe", "Offen"),
                                  (110, 60, 75, 70), right=("n", "summe", "offen"))
        self.ctv.bind("<<TreeviewSelect>>", self.customer_pick)
        self.lbl_cust = ttk.Label(cf, text="", style="Muted.TLabel", wraplength=300, justify="left")
        self.lbl_cust.pack(anchor="w", pady=(6, 0))
        ttk.Label(f, text="Doppelklick = bearbeiten · „Nächster Schritt“: Offen → Druckt → Fertig → Abgeholt · "
                          "Bei „Fertig“ wird das Filament auf Wunsch gleich gebucht.",
                  style="Muted.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def order_sel(self, quiet=False):
        sel = self.otv.selection()
        o = next((x for x in self.store.orders if x["uid"] == (sel[0] if sel else "")), None)
        if not o and not quiet:
            messagebox.showinfo(APP_NAME, "Bitte zuerst einen Auftrag auswählen.")
        return o

    def order_add(self):
        r = OrderDialog(self).show()
        if r:
            add, rem = r.pop("_files_add", []), r.pop("_files_del", [])
            r.update(uid=new_uid(), t=now_ms(), created=today())
            self.store.orders.append(r)
            self.persist()
            self.set_status(f"Auftrag „{r['name'] or r['customer']}“ angelegt.")
            self.order_files_sync(r, add, rem)

    def order_edit(self):
        o = self.order_sel()
        if o:
            old = o.get("status")
            r = OrderDialog(self, o).show()
            if r:
                add, rem = r.pop("_files_add", []), r.pop("_files_del", [])
                o.update(r)
                self.persist()
                self.order_files_sync(o, add, rem)
                if old != "Fertig" and o["status"] == "Fertig":
                    self.order_finished(o)

    def order_next(self):
        o = self.order_sel()
        if not o:
            return
        i = ORDER_STATUS.index(o.get("status", "Offen")) if o.get("status") in ORDER_STATUS else 0
        if i >= len(ORDER_STATUS) - 1:
            self.set_status("Der Auftrag ist schon abgeholt.")
            return
        o["status"] = ORDER_STATUS[i + 1]
        self.persist()
        if o["status"] == "Fertig":
            self.order_finished(o)
        self.set_status(f"„{o['name'] or o['customer']}“ → {o['status']}")

    def order_finished(self, o):
        if self.store.settings.get("ha_books"):          # der Druck wurde schon von Home Assistant abgezogen
            return
        parts = [(self.store.by_uid(u), g) for u, g in order_parts(o)]
        parts = [(s_, g) for s_, g in parts if s_ and g > 0]
        if len(parts) > 1 and not o.get("booked"):          # mehrfarbig: alle Rollen auf einmal abbuchen
            qty = max(o.get("qty", 1), 1)
            txt = "\n".join(f"  • {fmt_g(g * qty)} von {spool_label(s_)}" for s_, g in parts)
            if not messagebox.askyesno(APP_NAME, f"„{o['name']}“ ist fertig.\nFilament jetzt abbuchen?\n\n{txt}"):
                return
            st = self.store.settings
            for k, (s_, g) in enumerate(parts):
                h = o.get("hours", 0) * qty if k == 0 else 0          # Zeit/Strom nur einmal rechnen
                self.book({"spool": s_, "name": f"{o['name']} für {o['customer']}".strip(), "grams": g * qty, "hours": h,
                           "cost_material": round(g * qty * price_per_g(s_), 4),
                           "cost_power": round(h * st.get("printer_watts", 120) / 1000 * st.get("power_price_kwh", 0.35), 4),
                           "cost_machine": round(h * machine_rate(st), 4), "failed": False, "pct": 100, "file": ""})
            o["booked"] = True
            self.persist()
            return
        sp = self.store.by_uid(o.get("spool_uid"))
        if not (sp and o.get("grams")) or o.get("booked"):
            return
        if messagebox.askyesno(APP_NAME, f"„{o['name']}“ ist fertig.\nFilament ({fmt_g(o['grams'] * o.get('qty', 1))}) jetzt von "
                                         f"{spool_label(sp)} abbuchen?"):
            info = {"name": f"{o['name']} für {o['customer']}".strip(), "grams": o["grams"] * o.get("qty", 1),
                    "hours": o.get("hours", 0) * o.get("qty", 1)}
            r = UseDialog(self, sp, info).show()
            if r:
                o["booked"] = True
                self.book(r)

    # --- Drucke starten (Anycubic-Cloud)
    def print_file(self, path=None, order=None):
        if not drucker.available():
            messagebox.showinfo(APP_NAME, drucker.INSTALL_HINT)
            return
        st = self.store.settings
        if not st.get("ac_token"):
            tok = drucker.slicer_token()
            if tok and messagebox.askyesno(APP_NAME, "Zum Drucken meldet sich das Programm wie der Anycubic Slicer bei der Anycubic-Cloud an.\n\n"
                                                    "Die Anmeldung aus deinem Anycubic Slicer auf diesem PC übernehmen?\n"
                                                    "(Bleibt nur auf diesem PC gespeichert.)"):
                st["ac_token"] = tok
                self.store.save()
            elif not tok:
                messagebox.showinfo(APP_NAME, "Zum Drucken bitte einmal den Anycubic Slicer auf diesem PC öffnen und dort anmelden.\n"
                                              "Danach hier unter Einstellungen → „3D-Drucker“ auf „Aus Anycubic Slicer übernehmen“ klicken.")
                return
            else:
                return
        path = path or filedialog.askopenfilename(title="Geslicte Datei drucken", initialdir=st.get("watch_folder") or None,
                                                  filetypes=[("Geslicte Dateien", "*.gcode *.3mf"), ("Alle Dateien", "*.*")])
        if not path:
            return
        try:
            d = PrintDialog(self, path, order["name"] if order else "")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Die Datei kann nicht gedruckt werden:\n{e}")
            return
        r = d.show()
        if not r:
            return
        if order is not None and order.get("status") in ("Angebot", "Offen"):
            order["status"] = "Druckt"
            self.persist()
        self.set_status(f"🖨 Druck „{r['file']}“ an {r['printer']} geschickt.")
        messagebox.showinfo(APP_NAME, f"Der Druck wurde an {r['printer']} geschickt. 🦆\n\n"
                                      "Das Filament buchst du wie gewohnt ab, wenn der Druck fertig ist.")

    def process_jobs(self):
        """Druckaufträge vom Handy abarbeiten: Datei aus der Cloud holen, ACE-Fächer zuordnen, Druck starten."""
        st = self.store.settings
        t, changed = now_ms(), False
        for j in self.store.jobs:                       # hängengebliebene Starts (Programm war zu)
            if j.get("status") == "läuft" and not getattr(self, "_job_running", False) and t - j.get("t", 0) > 15 * 60 * 1000:
                j["status"], j["msg"], changed = "fehler", "Start wurde unterbrochen – bitte am Drucker prüfen und ggf. neu senden.", True
        old = [j for j in self.store.jobs if j.get("status") not in ("wartet", "läuft") and t - j.get("t", 0) > 14 * 86400000]
        if old:
            self.store.jobs[:] = [j for j in self.store.jobs if j not in old]
            changed = True
        if changed:
            self.persist()
        waiting = [j for j in self.store.jobs if j.get("status") == "wartet"]
        if not waiting or getattr(self, "_job_running", False):
            return
        j = waiting[0]

        def finish(status, msg):
            j["status"], j["msg"], j["done"] = status, msg, now_ms()
            o = next((x for x in self.store.orders if x.get("uid") == j.get("order_uid")), None)
            if status == "gestartet" and o is not None and o.get("status") in ("Angebot", "Offen"):
                o["status"] = "Druckt"
            self.persist()
            self._job_running = False
            self.set_status(f"🖨 Handy-Druck „{j.get('name', '')}“: {msg}")
            if status == "gestartet" and st.get("duck_enabled", True) and hasattr(self, "duck"):
                try:
                    self.duck.say(f"Druck vom Handy gestartet: {j.get('name', '')} 🖨")
                except Exception:
                    pass
            self.after(500, self.process_jobs)

        if not st.get("ac_phone_jobs", True):
            return finish("fehler", "Am PC ist „Druckaufträge vom Handy annehmen“ ausgeschaltet.")
        if now_ms() - j.get("t", 0) > 30 * 60 * 1000:
            return finish("abgelaufen", "Nicht gestartet – der Auftrag war älter als 30 Minuten (PC war aus?). Bitte neu senden.")
        if not drucker.available() or not st.get("ac_token"):
            return finish("fehler", "Am PC ist das Drucken noch nicht eingerichtet (Einstellungen → 3D-Drucker).")
        if not (j.get("file") or {}).get("path"):
            return finish("fehler", "Keine Datei in der Cloud gefunden.")
        self._job_running = True
        j["status"], j["msg"] = "läuft", "PC startet den Druck …"
        self.persist()
        token, want = st.get("ac_token"), j.get("printer_id") or st.get("ac_printer")

        def run():
            try:
                folder = os.path.join(data_dir(), "Auftragsdateien", "druck")
                os.makedirs(folder, exist_ok=True)
                dest = os.path.join(folder, safe_filename(j["file"]["name"]))
                with open(dest, "wb") as fh:
                    fh.write(Cloud(st).download(j["file"]["path"]))
                name, data = drucker.prepare(dest)
                mats = drucker.materials(data)
                d = drucker.Drucker(token)
                ps = d.printers()
                p = next((x for x in ps if x["id"] == want), None) or next((x for x in ps if x["online"]), None)
                if not p:
                    raise RuntimeError("Kein Drucker online.")
                slots = j.get("slots") or (drucker.auto_slots(mats, p["ace"]) if mats else None)
                d.start(p["id"], name, data, slots)
                txt = f"gestartet auf {p['name']}" + (" – ACE " + ", ".join(str(x + 1) for x in slots) if slots else "")
                self.call_main(lambda: finish("gestartet", txt))
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                self.call_main(lambda: finish("fehler", msg))
        threading.Thread(target=run, daemon=True).start()

    def order_print(self):
        o = self.order_sel()
        if not o:
            return
        files = [f for f in o.get("files") or [] if re.search(r"\.(gcode|3mf)$", f.get("name", ""), re.I)]
        if not files:
            if messagebox.askyesno(APP_NAME, "An diesem Auftrag hängt noch keine geslicte Datei.\nJetzt eine Datei vom PC wählen?"):
                self.print_file(order=o)
            return
        f = files[-1]
        if f.get("local") and os.path.exists(f["local"]):
            self.print_file(f["local"], o)
            return
        folder = os.path.join(data_dir(), "Auftragsdateien", o["uid"])
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, safe_filename(f["name"]))
        if os.path.exists(dest) and os.path.getsize(dest) == f.get("size", -1):
            self.print_file(dest, o)
            return
        self.set_status(f"Lade „{f['name']}“ aus der Cloud …")

        def run():
            try:
                data = Cloud(self.store.settings).download(f["path"])
                with open(dest, "wb") as fh:
                    fh.write(data)
                self.call_main(lambda: self.print_file(dest, o))
            except Exception as e:
                msg = str(e)
                self.call_main(lambda: messagebox.showerror(APP_NAME, f"Datei konnte nicht geladen werden:\n{msg}"))
        threading.Thread(target=run, daemon=True).start()

    # --- Dateien am Auftrag
    def order_files_sync(self, o, add, rem):
        if not add and not rem:
            return
        st = self.store.settings
        if not st.get("sb_refresh"):
            folder = os.path.join(data_dir(), "Auftragsdateien", o["uid"])
            os.makedirs(folder, exist_ok=True)
            for pth in add:
                dest = os.path.join(folder, safe_filename(os.path.basename(pth)))
                shutil.copy2(pth, dest)
                o.setdefault("files", []).append({"name": os.path.basename(dest), "local": dest, "size": os.path.getsize(dest), "date": today()})
            self.persist()
            self.set_status("Dateien nur auf diesem PC gespeichert – für Handy & PC bitte unter Einstellungen in der Cloud anmelden.")
            return
        self.set_status(f"Lade {len(add)} Datei(en) in die Cloud …" if add else "Entferne Datei …")

        def run():
            cl, done, errs = Cloud(st), [], []
            for f in rem:
                try:
                    if f.get("path"):
                        cl.remove(f["path"])
                except Exception as e:
                    errs.append(str(e))
            for pth in add:
                try:
                    done.append(cl.upload(o["uid"], pth))
                except Exception as e:
                    errs.append(f"{os.path.basename(pth)}: {e}")
            self.call_main(fin, done, errs)

        def fin(done, errs):
            files = o.setdefault("files", [])
            for f in done:
                files[:] = [x for x in files if x.get("name") != f["name"]] + [f]
            self.persist()
            if errs:
                messagebox.showwarning(APP_NAME, "Nicht alles hat geklappt:\n" + "\n".join(errs[:5]))
            else:
                self.set_status(f"{len(done)} Datei(en) am Auftrag gespeichert." if done else "Datei entfernt.")
        threading.Thread(target=run, daemon=True).start()

    def order_file_open(self, f, parent=None):
        if f.get("local") and os.path.exists(f["local"]):
            open_path(f["local"])
            return
        if not f.get("path"):
            messagebox.showinfo(APP_NAME, "Diese Datei liegt nicht in der Cloud.", parent=parent)
            return
        folder = os.path.join(data_dir(), "Auftragsdateien", f["path"].split("/")[1] if "/" in f["path"] else "x")
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, safe_filename(f["name"]))
        if os.path.exists(dest) and os.path.getsize(dest) == f.get("size", -1):
            open_path(dest)
            return
        self.set_status(f"Lade „{f['name']}“ …")

        def run():
            try:
                data = Cloud(self.store.settings).download(f["path"])
                with open(dest, "wb") as fh:
                    fh.write(data)
                self.call_main(lambda: (open_path(dest), self.set_status(f"„{f['name']}“ geöffnet.")))
            except Exception as e:
                msg = str(e)
                self.call_main(lambda: messagebox.showerror(APP_NAME, f"Datei konnte nicht geladen werden:\n{msg}"))
        threading.Thread(target=run, daemon=True).start()

    def order_paid(self):
        o = self.order_sel()
        if o:
            o["paid"] = not o.get("paid")
            if o["paid"]:
                o["paid_date"] = today()
            self.persist()

    def order_del(self):
        o = self.order_sel()
        if o and messagebox.askyesno(APP_NAME, f"Auftrag „{o['name'] or o['customer']}“ wirklich löschen?"):
            self.store.orders.remove(o)
            self.persist()

    def order_menu(self, e):
        row = self.otv.identify_row(e.y)
        if not row:
            return
        self.otv.selection_set(row)
        m = tk.Menu(self, tearoff=0)
        m.add_command(label="Bearbeiten", command=self.order_edit)
        m.add_command(label="Nächster Schritt ▸", command=self.order_next)
        m.add_command(label="Bezahlt ⇄", command=self.order_paid)
        m.add_command(label="🖨 Drucken …", command=self.order_print)
        m.add_command(label="Angebot erstellen …", command=self.order_offer)
        m.add_command(label="Rechnung erstellen …", command=self.order_invoice)
        m.add_separator()
        m.add_command(label="Löschen", command=self.order_del)
        m.tk_popup(e.x_root, e.y_root)

    def customer_pick(self, *_):
        sel = self.ctv.selection()
        c = next((x for x in customers(self.store) if x[0] == (sel[0] if sel else None)), None)
        if c:
            items = ", ".join(x for x in c[4] if x) or "–"
            self.lbl_cust.config(text=f"{c[0]} hat bisher bestellt: {items}")

    def order_offer(self):
        o = self.order_sel()
        if not o:
            return
        if not order_total(o):
            messagebox.showinfo(APP_NAME, "Bitte im Auftrag zuerst einen Preis eintragen (oder „Preis vorschlagen“).")
            return
        if not o.get("offer_no"):
            o["offer_no"] = next_offer_no(self.store.orders)
            o["offer_date"] = today()
            self.persist()
        folder = os.path.join(data_dir(), "Angebote")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"Angebot {o['offer_no']}.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(invoice_html(self.store.settings, o, self.store.by_uid(o.get("spool_uid")), "Angebot"))
        webbrowser.open("file:///" + path.replace("\\", "/"))
        self.set_status(f"Angebot {o['offer_no']} erstellt – sagt der Kunde zu, mit „Nächster Schritt ▸“ zum Auftrag machen.")

    def order_invoice(self):
        o = self.order_sel()
        if not o:
            return
        st = self.store.settings
        if not st.get("inv_name"):
            if not messagebox.askyesno(APP_NAME, "Unter Einstellungen → Rechnungen ist noch kein Absender eingetragen.\n"
                                                 "Trotzdem eine Rechnung ohne Absender erstellen?"):
                return
        if not o.get("invoice_no"):
            o["invoice_no"] = next_invoice_no(self.store.orders, st.get("inv_next", 1))
            o["invoice_date"] = today()
            st["inv_next"] = int(o["invoice_no"].split("-")[1]) + 1
            self.persist()
        folder = os.path.join(data_dir(), "Rechnungen")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"Rechnung {o['invoice_no']}.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(invoice_html(st, o, self.store.by_uid(o.get("spool_uid"))))
        webbrowser.open("file:///" + path.replace("\\", "/"))
        self.set_status(f"Rechnung {o['invoice_no']} erstellt – im Browser mit Strg+P drucken oder als PDF speichern.")

    def refresh_orders(self):
        st = self.store
        needs = order_needs(st)
        sel = self.otv.selection()
        self.otv.delete(*self.otv.get_children())
        order = {k: i for i, k in enumerate(ORDER_STATUS)}
        for o in sorted(st.orders, key=lambda x: (order.get(x.get("status"), 0), x.get("t", 0))):
            if o.get("status") == "Abgeholt" and not self.v_show_done.get():
                continue
            sp = st.by_uid(o.get("spool_uid"))
            qty = max(o.get("qty", 1), 1)
            if o["uid"] in needs:
                ok, miss = needs[o["uid"]]
                check = "✓ reicht" if ok else f"⚠ fehlen {fmt_g(miss)}"
            elif not sp and o.get("status") in ("Offen", "Druckt"):
                ok, check = False, "Spule fehlt"
            else:
                ok, check = True, "✓ gebucht" if o.get("booked") else ""
            tags = ("done",) if o.get("status") == "Abgeholt" else () if ok else ("bad",)
            self.otv.insert("", "end", iid=o["uid"], tags=tags, image=self.swatch(sp.get("color", "#888888")) if sp else "",
                            values=(o.get("customer", ""), o.get("name", ""), spool_label(sp) if sp else "–", qty, check,
                                    fmt_eur(order_total(o)) if order_total(o) else "",
                                    o.get("status", ""), "✓ bezahlt" if o.get("paid") else "offen"))
        keep = [i for i in sel if self.otv.exists(i)]
        if keep:
            self.otv.selection_set(keep)
        self.ctv.delete(*self.ctv.get_children())
        for n, cnt, total, unpaid, _ in customers(st):
            self.ctv.insert("", "end", iid=n, values=(n, cnt, fmt_eur(total), fmt_eur(unpaid) if unpaid else "–"))
        running = [o for o in st.orders if o.get("status") != "Abgeholt"]
        unpaid = sum(order_total(o) for o in st.orders if not o.get("paid") and o.get("status") != "Angebot")
        txt = f"{len(running)} laufende Aufträge" if st.orders else "Noch keine Aufträge – leg mit „+ Neuer Auftrag“ los"
        if unpaid:
            txt += f" · {fmt_eur(unpaid)} noch nicht bezahlt"
        self.lbl_orders.config(text=txt)


    # ---------- Tab: Modelle (Bibliothek)
    def model_folders(self):
        st = self.store.settings
        f = [x for x in st.get("model_folders", []) if x]
        if not f:
            f = [st.get("duck_models_folder") or os.path.join(os.path.expanduser("~"), "Downloads")]
        return f

    def build_models(self):
        f = ttk.Frame(self.nb, padding=12)
        self.tab_models = f
        self.nb.add(f, text="Modelle")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        top = ttk.Frame(f)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.lbl_models = ttk.Label(top, text="Modelle", style="H2.TLabel")
        self.lbl_models.pack(side="left")
        ttk.Button(top, text="Doppelte finden", command=self.model_dupes).pack(side="right")
        ttk.Button(top, text="Neu einlesen", command=self.model_scan).pack(side="right", padx=6)
        ttk.Button(top, text="Ordner …", command=self.model_folder_dialog).pack(side="right")
        self.m_tag = ttk.Combobox(top, state="readonly", width=14)
        self.m_tag.pack(side="right", padx=6)
        self.m_tag.bind("<<ComboboxSelected>>", lambda e: self.refresh_models())
        ttk.Label(top, text="Schlagwort:").pack(side="right")
        self.m_q = tk.StringVar()
        self.m_q.trace_add("write", lambda *_: self.refresh_models())
        ttk.Entry(top, textvariable=self.m_q, width=18).pack(side="right", padx=(0, 10))
        ttk.Label(top, text="Suchen:").pack(side="right", padx=6)
        lf = ttk.Frame(f)
        lf.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        wrap = ttk.Frame(lf)
        wrap.pack(fill="both", expand=True)
        self.mtv = ttk.Treeview(wrap, columns=("name", "typ", "groesse", "datum", "tags", "druck"), show="tree headings",
                                selectmode="browse")
        self.mtv.column("#0", width=40, stretch=False, anchor="center")
        for c, h, w in (("name", "Modell", 230), ("typ", "Typ", 45), ("groesse", "Größe", 70), ("datum", "Geladen", 85),
                        ("tags", "Schlagwörter", 140), ("druck", "Schon gedruckt", 190)):
            self.mtv.heading(c, text=h)
            self.mtv.column(c, width=w, anchor="e" if c == "groesse" else "w", stretch=c in ("name", "druck"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.mtv.yview)
        self.mtv.configure(yscrollcommand=sb.set)
        self.mtv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.mtv.bind("<<TreeviewSelect>>", lambda e: self.model_show())
        self.mtv.bind("<Button-3>", self.model_menu)
        self.mtv.tag_configure("printed", foreground=self.pal["muted"])
        side = ttk.Frame(f, style="Card.TFrame", padding=12)
        side.grid(row=1, column=1, sticky="ns")
        self.m_cv = tk.Canvas(side, width=260, height=230, highlightthickness=0, bd=0, bg=self.pal["card"])
        self.m_cv.pack()
        self.m_title = ttk.Label(side, text="", style="CardText.TLabel", font=("Segoe UI", 11, "bold"), wraplength=260)
        self.m_title.pack(anchor="w", pady=(8, 0))
        self.m_info = ttk.Label(side, text="Wähle links ein Modell.", style="CardMuted.TLabel", wraplength=260, justify="left")
        self.m_info.pack(anchor="w", pady=(2, 8))
        ttk.Button(side, text="Schlagwörter …", command=self.model_tags).pack(fill="x")
        ttk.Button(side, text="✓ Als gedruckt markieren …", command=self.model_printed).pack(fill="x", pady=4)
        ttk.Button(side, text="Im Ordner zeigen", command=self.model_reveal).pack(fill="x")
        ttk.Label(f, text="„Schon gedruckt“ erkennt der Filament-Manager auch selbst, wenn ein gebuchter Druck so heißt wie die Datei.",
                  style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.models, self.model_thumbs, self.model_png = [], {}, {}
        self._models_loaded = False
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.after_idle(self._models_tab), add="+")

    def _models_tab(self):
        if self.nb.select() == str(self.tab_models) and not self._models_loaded:
            self._models_loaded = True
            self.model_scan()

    def model_scan(self):
        folders = self.model_folders()
        self.lbl_models.config(text="Suche Modelle …")

        def run():
            ms = modelle.scan_models(folders)
            thumbs = {}
            for m in ms[:600]:
                if m["ext"] == "3MF":
                    data = modelle.thumbnail_3mf(m["path"])
                    if data:
                        thumbs[m["key"]] = data
            self.call_main(done, ms, thumbs)

        def done(ms, thumbs):
            self.models, self.model_png, self.model_thumbs = ms, thumbs, {}
            self.refresh_models()

        threading.Thread(target=run, daemon=True).start()

    def model_meta(self, m):
        return self.store.settings.setdefault("model_meta", {}).get(m["key"], {})

    def model_printed_info(self, m, by_name=None):
        meta = self.model_meta(m)
        hits = [(p.get("date", ""), p.get("spool", "")) for p in meta.get("printed", [])]
        if by_name is None:
            by_name = self.history_by_name()
        hits += by_name.get(m["name"].lower(), [])
        return sorted(hits, reverse=True)

    def history_by_name(self):
        out = {}
        for h in self.store.history:
            if h.get("name") and not h.get("failed"):
                out.setdefault(h["name"].lower(), []).append((h.get("date", "")[:10], h.get("spool", "")))
        return out

    def model_thumb(self, m, size=26):
        key = (m["key"], size)
        if key in self.model_thumbs:
            return self.model_thumbs[key]
        data = self.model_png.get(m["key"])
        img = ""
        if data:
            try:
                w, h = modelle.png_size(data)
                im = tk.PhotoImage(data=data)
                fac = max(1, math.ceil(max(w, h) / size))
                img = im.subsample(fac) if fac > 1 else im
            except tk.TclError:
                img = ""
        self.model_thumbs[key] = img
        return img

    def refresh_models(self):
        if not hasattr(self, "mtv"):
            return
        meta_all = self.store.settings.get("model_meta", {})
        tags = sorted({t for v in meta_all.values() for t in v.get("tags", [])}, key=str.lower)
        self.m_tag["values"] = ["(alle)"] + tags
        if self.m_tag.get() not in self.m_tag["values"]:
            self.m_tag.set("(alle)")
        tag, q = self.m_tag.get(), self.m_q.get().lower().strip()
        sel = self.mtv.selection()
        self.mtv.delete(*self.mtv.get_children())
        shown, by_name = 0, self.history_by_name()
        for m in self.models:
            mt = meta_all.get(m["key"], {})
            if tag != "(alle)" and tag not in mt.get("tags", []):
                continue
            if q and q not in (m["name"] + " " + " ".join(mt.get("tags", []))).lower():
                continue
            pr = self.model_printed_info(m, by_name)
            ptxt = (f"✓ {pr[0][0]}" + (f" · {pr[0][1]}" if pr[0][1] else "") + (f"  (+{len(pr) - 1})" if len(pr) > 1 else "")) if pr else ""
            self.mtv.insert("", "end", iid=m["key"], image=self.model_thumb(m), tags=("printed",) if pr else (), values=(
                m["name"], m["ext"], f"{m['size'] / 1048576:.1f} MB".replace(".", ","),
                datetime.fromtimestamp(m["mtime"]).strftime("%d.%m.%Y"), ", ".join(mt.get("tags", [])), ptxt))
            shown += 1
        keep = [i for i in sel if self.mtv.exists(i)]
        if keep:
            self.mtv.selection_set(keep)
        n_pr = sum(1 for m in self.models if self.model_printed_info(m, by_name))
        self.lbl_models.config(text=f"{len(self.models)} Modelle" + (f" · {shown} angezeigt" if shown != len(self.models) else "")
                               + (f" · {n_pr} schon gedruckt" if n_pr else "") if self.models else
                               "Keine Modelle gefunden – über „Ordner …“ festlegen, wo deine STL/3MF-Dateien liegen")

    def model_cur(self):
        sel = self.mtv.selection()
        return next((m for m in self.models if m["key"] == (sel[0] if sel else "")), None)

    def model_show(self):
        m = self.model_cur()
        cv, p = self.m_cv, self.pal
        cv.configure(bg=p["card"])
        cv.delete("all")
        if not m:
            return
        self.m_title.config(text=m["name"])
        pr = self.model_printed_info(m)
        mt = self.model_meta(m)
        info = [f"{m['ext']} · {m['size'] / 1048576:.1f} MB · {datetime.fromtimestamp(m['mtime']):%d.%m.%Y}".replace(".", ",", 1),
                os.path.dirname(m["path"])]
        if mt.get("tags"):
            info.append("Schlagwörter: " + ", ".join(mt["tags"]))
        info.append(("Gedruckt: " + "; ".join(f"{d} {s}".strip() for d, s in pr[:3])) if pr else "Noch nicht gedruckt")
        self.m_info.config(text="\n".join(info))
        big = self.model_thumb(m, 220)
        if big:
            cv.create_image(130, 115, image=big)
            return
        cv.create_text(130, 115, text="Vorschau wird berechnet …", fill=p["muted"], font=("Segoe UI", 9))
        path = m["path"]

        def run():
            tris = modelle.load_triangles(path, 4000)
            polys, _ = modelle.project(tris, 260, 230)
            self.call_main(draw, polys)

        def draw(polys):
            if self.model_cur() is not m:
                return
            cv.delete("all")
            if not polys:
                cv.create_text(130, 115, text="Keine Vorschau möglich", fill=p["muted"], font=("Segoe UI", 9))
                return
            for pts, k in polys:
                c = modelle.shade_color("#ffc83d", k)
                cv.create_polygon([v for pt in pts for v in pt], fill=c, outline=c)

        threading.Thread(target=run, daemon=True).start()

    def model_menu(self, e):
        row = self.mtv.identify_row(e.y)
        if not row:
            return
        self.mtv.selection_set(row)
        mm = tk.Menu(self, tearoff=0)
        mm.add_command(label="Schlagwörter …", command=self.model_tags)
        mm.add_command(label="✓ Als gedruckt markieren …", command=self.model_printed)
        mm.add_command(label="Im Ordner zeigen", command=self.model_reveal)
        mm.tk_popup(e.x_root, e.y_root)

    def model_tags(self):
        m = self.model_cur()
        if not m:
            messagebox.showinfo(APP_NAME, "Bitte zuerst ein Modell auswählen.")
            return
        meta = self.store.settings.setdefault("model_meta", {})
        cur = meta.get(m["key"], {}).get("tags", [])
        known = sorted({t for v in meta.values() for t in v.get("tags", [])} | set(modelle.DEFAULT_TAGS), key=str.lower)
        d = Dialog(self, "Schlagwörter")
        ttk.Label(d.body, text=m["name"], style="H2.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        vars_ = {}
        for i, t in enumerate(known):
            v = tk.BooleanVar(value=t in cur)
            ttk.Checkbutton(d.body, text=t, variable=v).grid(row=1 + i // 3, column=i % 3, sticky="w", padx=(0, 14))
            vars_[t] = v
        d.row = 2 + len(known) // 3
        e = d.field("Eigene (mit Komma)", ", ".join(t for t in cur if t not in known))

        def ok():
            tags = [t for t, v in vars_.items() if v.get()]
            tags += [x.strip() for x in e.var.get().split(",") if x.strip() and x.strip() not in tags]
            meta.setdefault(m["key"], {})["tags"] = tags
            d.result = True
            d.destroy()
        d.ok = ok
        d.buttons()
        if d.show():
            self.store.write()
            self.refresh_models()
            self.model_show()

    def model_printed(self):
        m = self.model_cur()
        if not m:
            messagebox.showinfo(APP_NAME, "Bitte zuerst ein Modell auswählen.")
            return
        d = Dialog(self, "Schon gedruckt")
        ttk.Label(d.body, text=m["name"], style="H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        d.row = 1
        e_date = d.field("Datum (JJJJ-MM-TT)", today())
        spools = sorted(self.store.spools, key=lambda x: x["id"])
        cb = ttk.Combobox(d.body, state="readonly", width=34, values=["(egal)"] + [spool_label(x) for x in spools])
        cb.current(0)
        d.field("Mit welcher Spule?", widget=cb)

        def ok():
            sp = cb.get() if cb.current() > 0 else ""
            meta = self.store.settings.setdefault("model_meta", {}).setdefault(m["key"], {})
            meta.setdefault("printed", []).append({"date": e_date.var.get().strip() or today(), "spool": sp})
            d.result = True
            d.destroy()
        d.ok = ok
        d.buttons()
        if d.show():
            self.store.write()
            self.refresh_models()
            self.model_show()

    def model_reveal(self):
        m = self.model_cur()
        if not m:
            return
        if sys.platform == "win32":
            import subprocess
            subprocess.Popen(["explorer", "/select,", os.path.normpath(m["path"])])
        else:
            self.open_folder(os.path.dirname(m["path"]))

    def model_folder_dialog(self):
        st = self.store.settings
        folders = list(self.model_folders())
        d = Dialog(self, "Modell-Ordner")
        ttk.Label(d.body, text="Hier sucht der Filament-Manager nach STL-, 3MF- und OBJ-Dateien:",
                  style="Muted.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        lb = tk.Listbox(d.body, width=60, height=6, bg=self.pal["field"], fg=self.pal["ink"], bd=1, relief="solid")
        lb.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        for x in folders:
            lb.insert("end", x)
        bf = ttk.Frame(d.body)
        bf.grid(row=2, column=0, columnspan=2, sticky="w")

        def add():
            x = filedialog.askdirectory(parent=d, title="Ordner mit Modellen wählen")
            if x and x not in folders:
                folders.append(x)
                lb.insert("end", x)

        def rem():
            for i in reversed(lb.curselection()):
                folders.pop(i)
                lb.delete(i)
        ttk.Button(bf, text="Ordner hinzufügen …", command=add).pack(side="left")
        ttk.Button(bf, text="Entfernen", command=rem).pack(side="left", padx=6)
        d.row = 3

        def ok():
            st["model_folders"] = folders
            d.result = True
            d.destroy()
        d.ok = ok
        d.buttons()
        if d.show():
            self.store.write()
            if hasattr(self, "duck"):
                self.duck.keywords = None
            self.model_scan()

    def model_dupes(self):
        if not self.models:
            messagebox.showinfo(APP_NAME, "Erst Modelle einlesen.")
            return
        self.set_status("Suche doppelte Dateien …")
        ms = list(self.models)

        def run():
            groups = modelle.find_duplicates(ms)
            self.call_main(show, groups)

        def show(groups):
            if not groups:
                self.set_status("Keine doppelten Modelle gefunden. 🎉")
                messagebox.showinfo(APP_NAME, "Keine doppelten Modelle gefunden. 🎉")
                return
            waste = sum(g[0]["size"] * (len(g) - 1) for g in groups)
            self.set_status(f"{len(groups)} doppelte Modelle gefunden ({waste / 1048576:.1f} MB doppelt)".replace(".", ",") + ".")
            d = Dialog(self, "Doppelte Modelle")
            mb = f"{waste / 1048576:.1f}".replace(".", ",")
            ttk.Label(d.body, text=(f"{len(groups)} Modelle liegen" if len(groups) > 1 else "1 Modell liegt") +
                      f" mehrfach da – zusammen {mb} MB doppelt.", style="H2.TLabel").grid(row=0, column=0, sticky="w")
            ttk.Label(d.body, text="Doppelklick zeigt die Datei im Ordner – löschen kannst du sie dort selbst.",
                      style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 6))
            tv = ttk.Treeview(d.body, columns=("p", "g"), show="tree headings", height=14)
            tv.heading("#0", text="Modell")
            tv.heading("p", text="Ordner")
            tv.heading("g", text="Größe")
            tv.column("#0", width=220)
            tv.column("p", width=360)
            tv.column("g", width=70, anchor="e")
            for i, g in enumerate(groups):
                parent = tv.insert("", "end", text=f"{g[0]['name']} ({len(g)}×)", open=True,
                                   values=("", f"{g[0]['size'] / 1048576:.1f} MB".replace(".", ",")))
                for m in g:
                    tv.insert(parent, "end", iid=f"{i}|{m['key']}", text=os.path.basename(m["path"]),
                              values=(os.path.dirname(m["path"]), ""))
            tv.grid(row=2, column=0, sticky="nsew")

            def reveal(e):
                sel = tv.selection()
                if sel and "|" in sel[0]:
                    key = sel[0].split("|", 1)[1]
                    m = next((x for x in ms if x["key"] == key), None)
                    if m and sys.platform == "win32":
                        import subprocess
                        subprocess.Popen(["explorer", "/select,", os.path.normpath(m["path"])])
                    elif m:
                        self.open_folder(os.path.dirname(m["path"]))
            tv.bind("<Double-1>", reveal)
            d.row = 3
            d.ok = d.destroy
            d.buttons("Schließen")
            d.show()

        threading.Thread(target=run, daemon=True).start()

    # ---------- Rechtsklick-Menü & QR-Etiketten
    def stock_menu(self, e):
        row = self.tv.identify_row(e.y)
        if row:
            if row not in self.tv.selection():
                self.tv.selection_set(row)
            self.spool_menu(e.x_root, e.y_root)

    def spool_menu(self, x, y):
        s = self.current()
        if s:
            m = tk.Menu(self, tearoff=0)
            m.add_command(label="Verbrauch buchen", command=self.use_spool)
            m.add_command(label="Nachwiegen", command=self.weigh_spool)
            m.add_command(label="Getrocknet (heute)", command=self.mark_dried)
            m.add_command(label="Eingeschweißt ⇄ offen", command=self.toggle_sealed)
            m.add_separator()
            m.add_command(label="Verlauf dieser Spule", command=lambda: self.show_spool_history(s))
            m.add_command(label="Im Regal zeigen", command=lambda: self.show_in_regal(s))
            m.add_command(label="QR-Etikett drucken", command=lambda: self.qr_labels())
            m.add_command(label="Musterplättchen erstellen (STL)", command=self.make_swatches)
            m.add_command(label="Mindestbestand festlegen …", command=lambda: self.min_stock_dialog(s))
            m.add_command(label="Preisverlauf dieser Sorte", command=lambda: self.price_history(s))
            if s.get("shop_url"):
                m.add_command(label="Im Shop nachkaufen", command=lambda: webbrowser.open(s["shop_url"]))
            if s.get("ordered"):
                m.insert_command(0, label="🚚 Angekommen → ins Lager", command=lambda: self.arrived(s))
            m.add_separator()
            m.add_command(label="Bearbeiten", command=self.edit_spool)
            m.add_command(label="Duplizieren", command=self.dup_spool)
            m.add_command(label="Löschen", command=self.del_spool)
            m.tk_popup(x, y)

    def arrived(self, s):
        s["ordered"], s["added"] = False, today()
        self.store.set_rest(s, s.get("net_g", s.get("remaining_g", 0)))
        if not s.get("fach"):
            s["fach"] = suggest_fach(self.store.spools, s.get("material"), int(self.store.settings.get("fach_capacity", 6)),
                                     s, self.store.settings.get("fach_off")) or ""
        self.persist()
        self.set_status(f"Spule {spool_label(s)} ist angekommen" + (f" – ab in Fach {s['fach']}." if s.get("fach") else "."))

    def price_history(self, s):
        key = lambda x: (x.get("brand", "").lower(), x.get("material", "").lower())
        same = sorted([x for x in self.store.spools if key(x) == key(s) and x.get("price")], key=lambda x: (x.get("added", ""), x["id"]))
        d = Dialog(self, "Preisverlauf")
        ttk.Label(d.body, text=f"{s.get('brand', '')} {s.get('material', '')}", style="H2.TLabel").grid(row=0, column=0, sticky="w")
        tv = ttk.Treeview(d.body, columns=("d", "f", "p", "kg"), show="headings", height=min(max(len(same), 3), 12))
        for c, h, w in (("d", "Gekauft", 100), ("f", "Farbe", 140), ("p", "Preis", 80), ("kg", "€/kg", 70)):
            tv.heading(c, text=h)
            tv.column(c, width=w, anchor="w" if c in ("d", "f") else "e")
        for x in same:
            tv.insert("", "end", values=(x.get("added", ""), x.get("color_name", ""), fmt_eur(x["price"]),
                                         f"{price_per_g(x) * 1000:.2f}".replace(".", ",")))
        tv.grid(row=1, column=0, sticky="ew", pady=8)
        if len(same) >= 2:
            avg = sum(price_per_g(x) for x in same) / len(same) * 1000
            last = price_per_g(same[-1]) * 1000
            diff = (last - avg) / avg * 100 if avg else 0
            txt = (f"Durchschnitt {avg:.2f} €/kg · zuletzt {last:.2f} €/kg – "
                   + ("etwa wie immer" if abs(diff) < 3 else f"{abs(diff):.0f} % {'teurer' if diff > 0 else 'billiger'} als sonst")).replace(".", ",")
        else:
            txt = "Noch zu wenig Käufe für einen Verlauf – mit jeder neuen Spule wird er genauer."
        ttk.Label(d.body, text=txt, style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        d.row = 3
        d.ok = d.destroy
        d.buttons("Schließen")
        d.show()

    def shop_url_for(self, brand, material, color):
        mem = self.store.settings.get("memory", {}).get("shop", {})
        for s in reversed(self.store.spools):
            if (s.get("shop_url") and s.get("material", "").lower() == material.lower()
                    and (not brand or s.get("brand", "").lower() == brand.lower())
                    and (s.get("color_name", "") or "").lower() == (color or "").lower()):
                return s["shop_url"]
        url = mem.get(f"{brand}|{material}|{color}".lower()) or mem.get(f"{brand}|{material}".lower())
        return url or "https://www.google.com/search?tbm=shop&q=" + urllib.parse.quote(f"{brand} {material} {color} Filament 1,75".strip())

    def show_in_regal(self, s):
        self.rg_sel = s.get("fach") or None
        self.nb.select(self.tab_lager)
        self.lager_liste(False)
        self.lager.zeige_fach(s)

    def qr_missing(self):
        spools = sorted([s for s in self.store.spools if not s.get("label_printed") and s.get("remaining_g", 0) > 0
                         and not s.get("ordered")], key=lambda s: s["id"])
        if not spools:
            messagebox.showinfo(APP_NAME, "Alle Spulen haben schon ein Etikett. 🦆")
            return
        self.qr_labels(spools)

    def qr_labels(self, spools=None):
        if not spools:
            sel = self.markiert()
            spools = [s for s in sel if s] or sorted(self.store.spools, key=lambda s: s["id"])
        if not spools:
            return
        cards = "".join(
            f'<div class="l"><div class="q" data-u="{PAGES_URL}#s={s["uid"]}"></div><div class="t">'
            f'<b>#{s["id"]} {html_esc(s.get("color_name", ""))}</b><br>{html_esc(s.get("brand", ""))} {html_esc(s.get("material", ""))}<br>'
            + (f'{s["temp_nozzle"]:g} °C / {s.get("temp_bed") or 0:g} °C<br>' if s.get("temp_nozzle") else "")
            + (f'Fach {s["fach"]}' if s.get("fach") else "")
            + f'<span class="c" style="background:{html_esc(s.get("color", "#888"))}"></span></div></div>' for s in spools)
        page = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>QR-Etiketten</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js"></script>
<style>body{{font:12px system-ui,Segoe UI,sans-serif;margin:10mm}}.l{{display:inline-flex;gap:3mm;align-items:center;width:62mm;height:30mm;
border:1px dashed #bbb;padding:2mm;margin:0 2mm 2mm 0;box-sizing:border-box;vertical-align:top;position:relative}}
.q img{{width:26mm;height:26mm;display:block}}.t{{line-height:1.35}}.c{{position:absolute;right:2mm;top:2mm;width:5mm;height:5mm;border-radius:50%;border:1px solid #333}}
@media print{{.hint{{display:none}}}}</style></head><body><p class="hint">Mit Strg+P drucken (Ränder: keine). Mit der Handy-Kamera scannen öffnet die Spule in der App.</p>
{cards}<script>document.querySelectorAll('.q').forEach(e=>{{const q=qrcode(0,'M');q.addData(e.dataset.u);q.make();e.innerHTML=q.createImgTag(4,0);}});</script></body></html>"""
        out = os.path.join(data_dir(), "QR-Etiketten.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        webbrowser.open("file:///" + out.replace("\\", "/"))
        for s in spools:
            s["label_printed"] = today()
        self.persist()
        self.set_status(f"{len(spools)} QR-Etikett(en) im Browser geöffnet – dort mit Strg+P drucken.")

    def make_swatches(self):
        """Pro ausgewählter Spule (oder für alle) ein Musterplättchen als STL zum Drucken."""
        sel = self.markiert()
        spools = [s for s in sel if s]
        if not spools:
            if not self.store.spools:
                return
            if not messagebox.askyesno(APP_NAME, f"Keine Spule ausgewählt.\n\nFür alle {len(self.store.spools)} Spulen ein Musterplättchen erstellen?"):
                return
            spools = sorted(self.store.spools, key=lambda s: s["id"])
        folder = os.path.join(data_dir(), "Musterplättchen")
        try:
            files = muster.make_swatches(spools, folder)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Musterplättchen konnten nicht erstellt werden:\n{e}")
            return
        self.open_folder(folder)
        self.set_status(f"{len(files)} Musterplättchen (STL) erstellt – einfach in den Slicer ziehen und mit der passenden Spule drucken.")
        if getattr(self, "duck", None):
            try:
                self.duck.say("Quak! Deine Musterplättchen liegen bereit. Druck sie mit der passenden Spule, dann siehst du die echte Farbe.", 8)
            except Exception:
                pass

    # ---------- Adventskalender
    def advent_opened(self):
        return self.store.settings.setdefault("advent_open", {}).setdefault(str(date.today().year), [])

    def advent_hint(self):
        """Im Advent einmal am Tag: die Ente sagt, dass ein neues Türchen bereit ist."""
        t = date.today()
        if not advent.is_advent(t) or t.day in self.advent_opened():
            return
        try:
            self.duck.say(f"Quak! Türchen {t.day} im Adventskalender ist bereit. Klick im Lager auf „Mehr …“ und dann auf „🎄 Adventskalender“!", 9)
        except Exception:
            pass

    def advent_dialog(self):
        t = date.today()
        p = self.pal
        win = tk.Toplevel(self)
        win.title("🎄 Filament-Adventskalender")
        win.configure(bg=p["bg"])
        win.transient(self)
        tk.Label(win, text="Filament-Adventskalender", bg=p["bg"], fg=p["acc"], font=("Segoe UI", 15, "bold")).pack(pady=(12, 0))
        tk.Label(win, text="Jeden Tag ein kleines Weihnachtsmodell – passend zu den Resten auf deinen Spulen.",
                 bg=p["bg"], fg=p["muted"], font=("Segoe UI", 10)).pack(pady=(0, 8))
        grid = tk.Frame(win, bg=p["bg"])
        grid.pack(padx=14)
        info = tk.Frame(win, bg=p["card"], padx=14, pady=10)
        info.pack(fill="x", padx=14, pady=12)
        msg = tk.Label(info, text="Öffne ein Türchen!", bg=p["card"], fg=p["ink"], font=("Segoe UI", 11),
                       justify="left", wraplength=460, anchor="w")
        msg.pack(anchor="w", fill="x")
        link = tk.Label(info, text="", bg=p["card"], fg=p["acc"], cursor="hand2", font=("Segoe UI", 10, "underline"))
        link.pack(anchor="w", pady=(6, 0))
        opened = self.advent_opened()
        order = [17, 4, 22, 9, 1, 14, 20, 6, 12, 24, 3, 18, 8, 15, 11, 2, 23, 7, 19, 13, 5, 21, 10, 16]
        buttons = {}

        def can_open(d):
            return t.month == 12 and d <= t.day

        def open_door(d):
            info_d = advent.door(d, self.store.spools)
            sp = info_d["spool"]
            text = f"Türchen {d}: {info_d['name']} (etwa {info_d['grams']} g)\n\n"
            if sp:
                text += f"Nimm dafür {spool_label(sp)}. Da sind noch {fmt_g(sp.get('remaining_g', 0))} drauf"
                text += " – perfekt, um den Rest zu verbrauchen!" if sp.get("remaining_g", 0) < 250 else "."
                if sp.get("fach"):
                    text += f" Die Spule liegt in Fach {sp['fach']}."
            else:
                text += "Dafür reicht gerade leider keine deiner Spulen."
            msg.config(text=text)
            link.config(text="👉 Passende Modelle auf MakerWorld ansehen")
            link.bind("<Button-1>", lambda e: webbrowser.open(info_d["url"]))
            if d not in opened:
                opened.append(d)
                self.store.save()
                buttons[d].config(text=f"{d}\n⭐")
            if d == t.day:
                try:
                    self.duck.say(f"Türchen {d}: {info_d['name']}!" + (f" Nimm {sp.get('color_name') or 'die Spule'} #{sp['id']}." if sp else ""), 8)
                except Exception:
                    pass

        for i, d in enumerate(order):
            ok = can_open(d)
            b = tk.Button(grid, text=f"{d}\n{'⭐' if d in opened else ('🎁' if ok else '🔒')}", width=6, height=2,
                          font=("Segoe UI", 11, "bold"), relief="flat", cursor="hand2" if ok else "arrow",
                          bg=p["acc"] if d == t.day and t.month == 12 else p["card"],
                          fg=p.get("on_acc", "#ffffff") if d == t.day and t.month == 12 else p["ink"],
                          state="normal" if ok else "disabled", command=lambda d=d: open_door(d))
            b.grid(row=i // 6, column=i % 6, padx=3, pady=3)
            buttons[d] = b
        if t.month != 12:
            msg.config(text="Der Adventskalender geht am 1. Dezember los. 🎄")

    # ---------- Tab: Verlauf
    def build_history(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Verlauf")
        self.tab_hist = f
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        self.lbl_hist = ttk.Label(top, text="", style="H2.TLabel")
        self.lbl_hist.pack(side="left")
        ttk.Button(top, text="Eintrag rückgängig machen", command=self.undo_hist).pack(side="right")
        self.h_filter = ttk.Combobox(top, state="readonly", width=30)
        self.h_filter.pack(side="right", padx=10)
        self.h_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(top, text="Spule:").pack(side="right")
        self.h_proj = ttk.Combobox(top, state="readonly", width=20)
        self.h_proj.pack(side="right", padx=10)
        self.h_proj.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(top, text="Projekt:").pack(side="right")
        bar_ = ttk.Frame(f)
        bar_.pack(fill="x", pady=(0, 8))
        ttk.Button(bar_, text="📷 Foto hinzufügen", command=self.hist_photo_add).pack(side="left")
        ttk.Button(bar_, text="Foto ansehen", command=self.hist_photo_show).pack(side="left", padx=6)
        ttk.Button(bar_, text="Projekt zuordnen …", command=self.hist_set_project).pack(side="left")
        ttk.Button(bar_, text="Projekte-Übersicht", command=self.projects_dialog).pack(side="left", padx=6)
        cols = ("datum", "druck", "projekt", "spule", "gramm", "zeit", "mat", "strom", "masch", "kosten")
        heads = ("Datum", "Druck", "Projekt", "Spule", "Gramm", "Zeit", "Material", "Strom", "Maschine", "Kosten")
        self.htv = self.make_tree(f, cols, heads, (120, 220, 110, 220, 70, 90, 70, 60, 70, 80),
                                  right=("gramm", "zeit", "mat", "strom", "masch", "kosten"))
        self.htv.tag_configure("failed", foreground="#dc2626")
        self.htv.bind("<Double-1>", lambda e: self.hist_photo_show(quiet=True))
        ttk.Label(f, text="📷 = Foto vorhanden (Doppelklick öffnet es) · Spülabfall und Fehldruck-Grund stehen hinter dem Namen",
                  style="Muted.TLabel").pack(anchor="w", pady=(6, 0))

    def hist_sel(self):
        sel = self.htv.selection()
        h = next((x for x in self.store.history if x.get("uid") == (sel[0] if sel else "")), None)
        if not h:
            messagebox.showinfo(APP_NAME, "Bitte zuerst einen Druck im Verlauf auswählen.")
        return h

    def hist_photo_add(self):
        h = self.hist_sel()
        if not h:
            return
        p = filedialog.askopenfilename(title="Foto vom Druck wählen",
                                       filetypes=[("Bilder", "*.jpg *.jpeg *.png *.webp *.heic *.gif"), ("Alle Dateien", "*.*")])
        if not p:
            return
        folder = os.path.join(data_dir(), "Fotos")
        os.makedirs(folder, exist_ok=True)
        ext = os.path.splitext(p)[1].lower() or ".jpg"
        dest = os.path.join(folder, f"{h['uid']}_{len(h.get('photos', [])) + 1}{ext}")
        try:
            import shutil
            shutil.copy2(p, dest)
        except OSError as e:
            messagebox.showerror(APP_NAME, f"Foto konnte nicht kopiert werden:\n{e}")
            return
        h.setdefault("photos", []).append(os.path.basename(dest))
        self.persist()
        self.set_status(f"Foto zu „{h.get('name', 'Druck')}“ gespeichert (Ordner Fotos).")
        self.duck.say("Schickes Teil! Foto ist im Verlauf. 📷🦆", 4)

    def hist_photo_show(self, quiet=False):
        sel = self.htv.selection()
        h = next((x for x in self.store.history if x.get("uid") == (sel[0] if sel else "")), None)
        if not h:
            if not quiet:
                self.hist_sel()
            return
        files = [os.path.join(data_dir(), "Fotos", n) for n in h.get("photos", [])]
        files = [x for x in files if os.path.exists(x)]
        if not files:
            if not quiet:
                messagebox.showinfo(APP_NAME, "Zu diesem Druck gibt es auf diesem PC noch kein Foto.")
            return
        for x in files:
            try:
                os.startfile(x)
            except (AttributeError, OSError):
                webbrowser.open("file:///" + x.replace("\\", "/"))

    def hist_set_project(self):
        h = self.hist_sel()
        if not h:
            return
        d = Dialog(self, "Projekt zuordnen")
        projects = sorted({x.get("project", "") for x in self.store.history if x.get("project")}, key=str.lower)
        cb = ttk.Combobox(d.body, values=projects, width=30)
        cb.set(h.get("project", ""))
        d.field("Projekt (leer = keins)", widget=cb)

        def ok():
            v = cb.get().strip()
            if v:
                h["project"] = v
            else:
                h.pop("project", None)
            d.destroy()
            self.persist()
        d.ok = ok
        d.buttons("Speichern")
        cb.focus_set()
        d.show()

    def projects_dialog(self):
        groups = {}
        for h in self.store.history:
            if h.get("project"):
                g = groups.setdefault(h["project"], {"n": 0, "g": 0, "h": 0, "c": 0, "f": 0, "last": ""})
                g["n"] += 1
                g["g"] += h.get("grams", 0)
                g["h"] += h.get("hours", 0) or 0
                g["c"] += hist_cost(h)
                g["f"] += 1 if h.get("failed") else 0
                g["last"] = max(g["last"], h.get("date", ""))
        d = Dialog(self, "Projekte")
        if not groups:
            ttk.Label(d.body, text="Noch keine Projekte. Beim Buchen unter „Projekt“ einen Namen eintragen\n"
                                   "oder im Verlauf „Projekt zuordnen …“ – dann werden die Drucke hier zusammengezählt.",
                      justify="left").grid(row=0, column=0, sticky="w")
        else:
            tv = ttk.Treeview(d.body, columns=("p", "n", "g", "h", "c", "l"), show="headings", height=min(len(groups) + 1, 14))
            for c, t, w in (("p", "Projekt", 200), ("n", "Drucke", 70), ("g", "Filament", 90), ("h", "Druckzeit", 100),
                            ("c", "Kosten", 90), ("l", "Zuletzt", 120)):
                tv.heading(c, text=t)
                tv.column(c, width=w, anchor="w" if c in ("p", "l") else "e")
            for name, g in sorted(groups.items(), key=lambda x: x[1]["last"], reverse=True):
                tv.insert("", "end", values=(name, f"{g['n']}" + (f" ({g['f']}✗)" if g["f"] else ""), fmt_g(g["g"]),
                                             fmt_h(g["h"]) if g["h"] else "", fmt_eur(g["c"]), g["last"][:10]))

            def show(e):
                it = tv.focus()
                if it:
                    p = tv.item(it, "values")[0]
                    d.destroy()
                    self.h_proj.set(p)
                    self.nb.select(self.tab_hist)
                    self.refresh()
            tv.bind("<Double-1>", show)
            tv.grid(row=0, column=0, sticky="nsew")
            ttk.Label(d.body, text="Doppelklick zeigt die Drucke des Projekts im Verlauf.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(6, 0))
        d.row = 2
        d.ok = d.destroy
        d.buttons("Schließen")
        d.show()

    def show_spool_history(self, s):
        self.refresh()
        vals = list(self.h_filter["values"])
        lbl = spool_label(s)
        if lbl in vals:
            self.h_filter.set(lbl)
        self.nb.select(self.tab_hist)
        self.refresh()

    def undo_hist(self):
        sel = self.htv.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Bitte einen Eintrag auswählen.")
            return
        h = next((x for x in self.store.history if x.get("uid") == sel[0]), None)
        if not h:
            return
        if not messagebox.askyesno(APP_NAME, f"„{h['name']}“ löschen und {fmt_g(h['grams'])} zurückbuchen?"):
            return
        self.store.history.remove(h)       # Restmenge wird automatisch neu berechnet
        self.persist()

    # ---------- Tab: Statistik
    def build_stats(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Statistik")
        kp = ttk.Frame(f)
        kp.pack(fill="x", pady=(0, 12))
        self.kpis = {}
        for i, k in enumerate(["Verbraucht", "Kosten", "Drucke", "Ø pro Druck", "Druckstunden"]):
            c = ttk.Frame(kp, style="Card.TFrame", padding=(16, 12))
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            kp.columnconfigure(i, weight=1)
            ttk.Label(c, text=k, style="CardMuted.TLabel").pack(anchor="w")
            self.kpis[k] = ttk.Label(c, text="–", style="Stat.TLabel")
            self.kpis[k].pack(anchor="w")
        charts = ttk.Frame(f)
        charts.pack(fill="both", expand=True)
        charts.columnconfigure(0, weight=3)
        charts.columnconfigure(1, weight=2)
        charts.rowconfigure(0, weight=1)
        charts.rowconfigure(1, weight=1)
        self.cv_month = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_month.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.cv_mat = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_mat.grid(row=0, column=1, sticky="nsew", pady=(0, 10))
        self.cv_col = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_col.grid(row=1, column=1, sticky="nsew")
        self.cv_ach = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_ach.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        for cv in (self.cv_month, self.cv_mat, self.cv_col, self.cv_ach):
            cv.bind("<Configure>", lambda e: self.draw_stats())

    def stats_data(self):
        months = []
        y, m = date.today().year, date.today().month
        for _ in range(12):
            months.append(f"{y:04d}-{m:02d}")
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        months.reverse()
        per_month = {k: 0.0 for k in months}
        per_mat = {}
        for h in self.store.history:
            k = h.get("date", "")[:7]
            if k in per_month:
                per_month[k] += h["grams"]
            mat = h.get("material") or (self.store.get(h.get("spool_id")) or {}).get("material") or "?"
            per_mat[mat] = per_mat.get(mat, 0) + h["grams"]
        return months, per_month, per_mat

    def draw_stats(self):
        if not hasattr(self, "cv_month"):
            return
        p = self.pal
        months, per_month, per_mat = self.stats_data()
        names = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]

        cv = self.cv_month
        cv.configure(bg=p["card"])
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W > 50 and H > 80:
            cv.create_text(16, 16, text="Verbrauch pro Monat (g)", anchor="nw", fill=p["ink"], font=("Segoe UI", 11, "bold"))
            top, bottom, left, right = 56, H - 34, 16, W - 16
            vals = [per_month[k] for k in months]
            mx = max(vals) or 1
            slot = (right - left) / len(vals)
            cv.create_line(left, bottom, right, bottom, fill=p["border"])
            for i, (k, v) in enumerate(zip(months, vals)):
                x0 = left + i * slot + slot * 0.18
                x1 = left + (i + 1) * slot - slot * 0.18
                y0 = bottom - (bottom - top - 18) * v / mx
                if v > 0:
                    cv.create_rectangle(x0, y0, x1, bottom, fill=p["acc"], outline="")
                    if slot > 34:
                        cv.create_text((x0 + x1) / 2, y0 - 4, text=f"{v:.0f}", anchor="s", fill=p["ink"], font=("Segoe UI", 8))
                lbl = names[int(k[5:]) - 1]
                if slot > 26 or i % 2 == 0:
                    cv.create_text((x0 + x1) / 2, bottom + 6, text=lbl, anchor="n", fill=p["muted"], font=("Segoe UI", 9))
            if not any(vals):
                cv.create_text(W / 2, H / 2, text="Noch keine Drucke gebucht", fill=p["muted"], font=("Segoe UI", 11))

        cv = self.cv_mat
        cv.configure(bg=p["card"])
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W > 50 and H > 80:
            cv.create_text(16, 16, text="Nach Material", anchor="nw", fill=p["ink"], font=("Segoe UI", 11, "bold"))
            items = sorted(per_mat.items(), key=lambda x: -x[1])[:8]
            mx = max([v for _, v in items], default=1) or 1
            y = 56
            for mat, v in items:
                cv.create_text(16, y, text=mat, anchor="nw", fill=p["ink"], font=("Segoe UI", 10))
                cv.create_text(W - 16, y, text=fmt_g(v), anchor="ne", fill=p["muted"], font=("Segoe UI", 10))
                w = (W - 32) * v / mx
                cv.create_rectangle(16, y + 22, 16 + max(w, 3), y + 32, fill=p["acc"], outline="")
                y += 46
            if not items:
                cv.create_text(W / 2, H / 2, text="–", fill=p["muted"], font=("Segoe UI", 11))

        tg = sum(h["grams"] for h in self.store.history)
        tc = sum(hist_cost(h) for h in self.store.history)
        n = len(self.store.history)
        self.kpis["Verbraucht"].config(text=f"{tg / 1000:.2f} kg".replace(".", ","))
        self.kpis["Kosten"].config(text=fmt_eur(tc))
        self.kpis["Drucke"].config(text=str(n))
        self.kpis["Ø pro Druck"].config(text=f"{fmt_g(tg / n)} · {fmt_eur(tc / n)}" if n else "–")
        self.kpis["Druckstunden"].config(text=f"{print_hours(self.store):,.0f} h".replace(",", "."))

        # Farben
        cv = self.cv_col
        cv.configure(bg=p["card"])
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W > 50 and H > 60:
            cv.create_text(16, 16, text="Meistverdruckte Farben", anchor="nw", fill=p["ink"], font=("Segoe UI", 11, "bold"))
            cols = {}
            for h in self.store.history:
                sp = self.store.by_uid(h.get("spool_uid")) or {}
                k = (sp.get("color_name") or "?", sp.get("color", "#888"))
                cols[k] = cols.get(k, 0) + h["grams"]
            items = sorted(cols.items(), key=lambda x: -x[1])[:6]
            mx = max([v for _, v in items], default=1) or 1
            y = 48
            for (name, hexc), v in items:
                if y + 22 > H:
                    break
                cv.create_oval(16, y, 32, y + 16, fill=hexc, outline=p["border"])
                cv.create_text(40, y + 8, text=name, anchor="w", fill=p["ink"], font=("Segoe UI", 10))
                cv.create_text(W - 16, y + 8, text=fmt_g(v), anchor="e", fill=p["muted"], font=("Segoe UI", 10))
                x0 = 130
                cv.create_rectangle(x0, y + 5, x0 + max(3, (W - x0 - 80) * v / mx), y + 11, fill=hexc, outline="")
                y += 26
            if not items:
                cv.create_text(W / 2, H / 2, text="–", fill=p["muted"])

        # Erfolge
        cv = self.cv_ach
        cv.configure(bg=p["card"])
        cv.delete("all")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W > 50 and H > 60:
            ach = achievements(self.store)
            got = sum(1 for a in ach if a[2])
            cv.create_text(16, 16, text=f"Erfolge  {got}/{len(ach)}", anchor="nw", fill=p["ink"], font=("Segoe UI", 11, "bold"))
            colw = max(1, (W - 32) // 2)
            for i, (title, desc, ok, prog) in enumerate(ach):
                cx = 16 + (i % 2) * colw
                cy = 46 + (i // 2) * 34
                if cy + 30 > H:
                    break
                cv.create_text(cx, cy, text="★" if ok else "☆", anchor="nw", fill=p["acc"] if ok else p["border"], font=("Segoe UI", 15))
                cv.create_text(cx + 24, cy, text=title, anchor="nw", fill=p["ink"] if ok else p["muted"], font=("Segoe UI", 10, "bold"))
                cv.create_text(cx + 24, cy + 16, text=desc + ("" if ok or not prog else f"  ({prog})"), anchor="nw",
                               fill=p["muted"], font=("Segoe UI", 8))

    # ---------- Tab: Drucker & Auswertung
    def build_insights(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Auswertung")
        self.tab_ins = f
        f.columnconfigure(0, weight=2)
        f.columnconfigure(1, weight=3)
        f.rowconfigure(1, weight=1)
        hl = ttk.Frame(f)
        hl.grid(row=0, column=0, sticky="ew", pady=(0, 8), padx=(0, 24))
        ttk.Label(hl, text="Wartungsplan", style="H2.TLabel").pack(side="left")
        ttk.Button(hl, text="Löschen", command=self.maint_del).pack(side="right")
        ttk.Button(hl, text="+ Aufgabe", command=self.maint_add).pack(side="right", padx=6)
        ttk.Button(hl, text="✓ Erledigt", style="Accent.TButton", command=self.maint_done).pack(side="right")
        mf = ttk.Frame(f)
        mf.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        self.lbl_hours = ttk.Label(mf, text="", style="Muted.TLabel")
        self.lbl_hours.pack(anchor="w", pady=(0, 6))
        self.mtv = self.make_tree(mf, ("name", "every", "due", "last"), ("Aufgabe", "Alle", "Fällig in", "Zuletzt"),
                                  (230, 65, 95, 90), right=("every", "due"))
        self.mtv.tag_configure("due", foreground="#dc2626")
        self.mtv.tag_configure("soon", foreground="#d97706")
        self.mtv.bind("<Double-1>", lambda e: self.maint_add(edit=True))
        hr = ttk.Frame(f)
        hr.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        ttk.Label(hr, text="Auswertung", style="H2.TLabel").pack(side="left")
        self.ins = tk.Text(f, font=("Segoe UI", 10), bd=0, padx=14, pady=10, wrap="word", cursor="arrow")
        self.ins.grid(row=1, column=1, sticky="nsew")

    def maint_rows(self):
        hrs = print_hours(self.store)
        out = []
        for m in self.store.settings.get("maintenance", []):
            left = (m.get("last_h", 0) or 0) + (m.get("every_h", 0) or 0) - hrs
            out.append((m, left))
        return hrs, out

    def maint_sel(self):
        sel = self.mtv.selection()
        m = next((x for x in self.store.settings.get("maintenance", []) if x.get("uid") == (sel[0] if sel else "")), None)
        if not m:
            messagebox.showinfo(APP_NAME, "Bitte zuerst eine Wartungsaufgabe auswählen.")
        return m

    def maint_done(self):
        m = self.maint_sel()
        if m:
            m["last_h"], m["last_date"] = round(print_hours(self.store), 2), today()
            self.store.save()
            self.refresh_insights()
            self.duck.say(f"„{m['name']}“ erledigt – dein Drucker sagt danke! 🔧🦆", 5)

    def maint_del(self):
        m = self.maint_sel()
        if m and messagebox.askyesno(APP_NAME, f"Wartungsaufgabe „{m['name']}“ löschen?"):
            self.store.settings["maintenance"].remove(m)
            self.store.save()
            self.refresh_insights()

    def maint_add(self, edit=False):
        m = self.maint_sel() if edit else None
        if edit and not m:
            return
        d = Dialog(self, "Wartungsaufgabe")
        e_name = d.field("Aufgabe", (m or {}).get("name", ""), width=30)
        e_every = d.field("Alle … Druckstunden", f"{(m or {}).get('every_h', 100):g}", width=10)

        def ok():
            name, every = e_name.var.get().strip(), num(e_every.var.get())
            if not name or not every or every <= 0:
                messagebox.showwarning(APP_NAME, "Bitte Namen und Stunden eintragen.", parent=d)
                return
            if m:
                m.update(name=name, every_h=every)
            else:
                self.store.settings.setdefault("maintenance", []).append(
                    {"uid": new_uid(), "name": name, "every_h": every, "last_h": round(print_hours(self.store), 2), "last_date": today()})
            d.destroy()
            self.store.save()
            self.refresh_insights()
        d.ok = ok
        d.buttons("Speichern")
        e_name.focus_set()
        d.show()

    def insights(self):
        """Auswertung als Liste von (Überschrift, [Zeilen]) – Zeilen sind Text oder (Text, Tag)."""
        st = self.store
        H = st.history
        out = []
        now = datetime.now()
        # Reichweite: Verbrauch der letzten 60 Tage je Spule
        cutoff = now_ms() - 60 * 864e5
        use = {}
        for h in H:
            if h.get("t", 0) >= cutoff:
                use[h.get("spool_uid")] = use.get(h.get("spool_uid"), 0) + h.get("grams", 0)
        rows = []
        for s in st.spools:
            per_day = use.get(s.get("uid"), 0) / 60
            if per_day > 0 and s.get("remaining_g", 0) > 0 and not s.get("ordered"):
                days = s["remaining_g"] / per_day
                if days <= 60:
                    rows.append((days, s))
        rows.sort(key=lambda x: x[0])
        out.append(("⏳ Bald leer (nach deinem Verbrauch)", [
            (f"{spool_label(s)} – noch {fmt_g(s['remaining_g'])}, reicht etwa {max(1, round(d))} Tage", "bad" if d < 14 else "")
            for d, s in rows[:8]] or ["In den nächsten zwei Monaten wird voraussichtlich nichts leer."]))
        # Vergleich zum Vormonat
        def month_key(dt):
            return f"{dt.year:04d}-{dt.month:02d}"
        this = month_key(now)
        prev_dt = date(now.year - (now.month == 1), 12 if now.month == 1 else now.month - 1, 1)
        prev = month_key(prev_dt)
        agg = {this: [0, 0, 0], prev: [0, 0, 0]}
        for h in H:
            k = h.get("date", "")[:7]
            if k in agg:
                agg[k][0] += h.get("grams", 0)
                agg[k][1] += hist_cost(h)
                agg[k][2] += 1
        def diff(a, b):
            if not b:
                return ""
            p = (a - b) / b * 100
            return f"  ({'+' if p >= 0 else '−'}{abs(p):.0f} %)"
        names = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
        a, b = agg[this], agg[prev]
        out.append((f"📅 {names[now.month - 1]} im Vergleich zum {names[prev_dt.month - 1]}", [
            f"Filament: {fmt_g(a[0])}{diff(a[0], b[0])}   ·   Vormonat {fmt_g(b[0])}",
            f"Kosten: {fmt_eur(a[1])}{diff(a[1], b[1])}   ·   Vormonat {fmt_eur(b[1])}",
            f"Drucke: {a[2]}   ·   Vormonat {b[2]}",
            ("(Der laufende Monat ist noch nicht vorbei.)", "m")]))
        # Wann gedruckt wird
        wd = [0] * 7
        hours = [0] * 24
        for h in H:
            try:
                dt = datetime.strptime(h.get("date", ""), "%Y-%m-%d %H:%M")
            except ValueError:
                continue
            wd[dt.weekday()] += 1
            hours[dt.hour] += 1
        lines = []
        if sum(wd):
            days = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
            mx = max(wd)
            for i, n in enumerate(wd):
                lines.append((f"{days[i]}  " + "█" * round(12 * n / mx) + f"  {n}", "mono"))
            slots = [("nachts (0–6 Uhr)", range(0, 6)), ("morgens (6–12)", range(6, 12)), ("nachmittags (12–18)", range(12, 18)),
                     ("abends (18–24)", range(18, 24))]
            best = max(slots, key=lambda x: sum(hours[i] for i in x[1]))
            lines.append(f"Am meisten startest du Drucke {best[0]}.")
        out.append(("🕒 Wann du druckst", lines or ["Noch keine Drucke gebucht."]))
        # Lagerwert & Ladenhüter
        stock = [s for s in st.spools if s.get("remaining_g", 0) > 0 and not s.get("ordered")]
        value = sum(s["remaining_g"] * price_per_g(s) for s in stock)
        last_use = {}
        for h in H:
            last_use[h.get("spool_uid")] = max(last_use.get(h.get("spool_uid"), ""), h.get("date", "")[:10])
        old = []
        for s in stock:
            ref = last_use.get(s.get("uid")) or s.get("added") or ""
            try:
                age = (date.today() - date.fromisoformat(ref)).days
            except ValueError:
                continue
            if age >= 90:
                old.append((age, s, bool(last_use.get(s.get("uid")))))
        old.sort(key=lambda x: -x[0])
        val_old = sum(s["remaining_g"] * price_per_g(s) for _, s, _ in old)
        lines = [f"Lagerwert: {fmt_eur(value)} in {len(stock)} Spulen ({fmt_g(sum(s['remaining_g'] for s in stock))})"]
        if old:
            lines.append(f"Ladenhüter (über 3 Monate nicht benutzt): {len(old)} Spule{'' if len(old) == 1 else 'n'}, {fmt_eur(val_old)}")
            lines += [(f"   • {spool_label(s)} – {'seit' if used else 'gekauft vor'} {age} Tagen{' nicht benutzt' if used else ', noch nie benutzt'}", "m")
                      for age, s, used in old[:6]]
        else:
            lines.append("Keine Ladenhüter – alles wird fleißig verdruckt. 🦆")
        out.append(("💰 Lagerwert & Ladenhüter", lines))
        # Slicer gegen Waage
        lines = []
        for k, x in sorted(st.settings.get("learn", {}).items()):
            b, m = (k.split("|") + [""])[:2]
            f = x.get("f", 1)
            lines.append(f"{b.title()} {m.upper()}: echt {abs(f - 1) * 100:.0f} % {'mehr' if f >= 1 else 'weniger'} als der Slicer"
                         f"  ({x.get('n', 0)}× gewogen)")
        sl = [h for h in H if h.get("slicer_g")]
        if sl:
            lines.append((f"{len(sl)} Drucke aus Slicer-Dateien: Slicer {fmt_g(sum(h['slicer_g'] for h in sl))}, "
                          f"gebucht {fmt_g(sum(h['grams'] - h.get('flush_g', 0) for h in sl))}", "m"))
        out.append(("⚖️ Slicer gegen Waage", lines or [
            "Noch nichts gelernt. Spule nach ein paar Drucken aus Slicer-Dateien nachwiegen –",
            "dann merkt sich das Programm, wie genau der Slicer bei dieser Marke und diesem Material ist."]))
        # Fehldrucke & Spülabfall
        fails = [h for h in H if h.get("failed")]
        lines = []
        if H:
            fg = sum(h.get("grams", 0) for h in fails)
            lines.append(f"{len(fails)} von {len(H)} Drucken abgebrochen ({len(fails) / len(H) * 100:.0f} %) · {fmt_g(fg)} · "
                         f"{fmt_eur(sum(hist_cost(h) for h in fails))}")
            reasons = {}
            for h in fails:
                reasons[h.get("fail_reason") or "ohne Grund"] = reasons.get(h.get("fail_reason") or "ohne Grund", 0) + 1
            for r_, n in sorted(reasons.items(), key=lambda x: -x[1]):
                lines.append((f"   • {r_}: {n}×", "m"))
            fl = sum(h.get("flush_g", 0) for h in H)
            if fl:
                lines.append(f"Spülabfall bei Farbwechseln: {fmt_g(fl)} (≈ {fmt_eur(sum(h.get('flush_g', 0) * price_per_g(st.by_uid(h.get('spool_uid')) or {}) for h in H))})")
        out.append(("✗ Fehldrucke & Abfall", lines or ["Noch keine Drucke gebucht."]))
        return out

    def refresh_insights(self):
        if not hasattr(self, "mtv"):
            return
        hrs, rows = self.maint_rows()
        self.lbl_hours.config(text=f"Druckstunden gesamt: {hrs:,.0f} h".replace(",", ".") +
                              "   ·   Doppelklick = bearbeiten")
        sel = self.mtv.selection()
        self.mtv.delete(*self.mtv.get_children())
        for m, left in sorted(rows, key=lambda x: x[1]):
            tag = ("due",) if left <= 0 else ("soon",) if left < 0.15 * (m.get("every_h") or 1) else ()
            self.mtv.insert("", "end", iid=m["uid"], tags=tag, values=(
                m["name"], f"{m.get('every_h', 0):g} h", "jetzt fällig!" if left <= 0 else f"{left:.0f} h",
                m.get("last_date") or "–"))
        for i in sel:
            if self.mtv.exists(i):
                self.mtv.selection_set(i)
        p = self.pal
        t = self.ins
        t.configure(state="normal", bg=p["card"], fg=p["ink"])
        t.delete("1.0", "end")
        for title, lines in self.insights():
            t.insert("end", title + "\n", "h")
            for ln in lines:
                txt, tag = (ln if isinstance(ln, tuple) else (ln, ""))
                t.insert("end", txt + "\n", tag)
            t.insert("end", "\n")
        t.tag_configure("h", font=("Segoe UI", 11, "bold"), spacing1=4, spacing3=4)
        t.tag_configure("m", foreground=p["muted"])
        t.tag_configure("bad", foreground="#dc2626")
        t.tag_configure("mono", font=("Consolas", 10))
        t.configure(state="disabled")

    def maint_due(self):
        hrs, rows = self.maint_rows()
        return [m for m, left in rows if left <= 0]

    # ---------- Tab: Kostenrechner
    def build_calc(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Kostenrechner")
        f.columnconfigure(1, weight=1)
        form = ttk.Frame(f)
        form.grid(row=0, column=0, sticky="nw", padx=(0, 24))
        ttk.Label(form, text="Was kostet ein Druck?", style="H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.c_vars = {}

        def row(r, label, key, val):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=5, padx=(0, 12))
            v = tk.StringVar(value=val)
            v.trace_add("write", lambda *_: self.calc())
            ttk.Entry(form, textvariable=v, width=14).grid(row=r, column=1, sticky="w")
            self.c_vars[key] = v

        ttk.Label(form, text="Spule").grid(row=1, column=0, sticky="w", pady=5)
        self.c_spool = ttk.Combobox(form, state="readonly", width=34)
        self.c_spool.grid(row=1, column=1, sticky="w")
        self.c_spool.bind("<<ComboboxSelected>>", self.calc_pick)
        st = self.store.settings
        row(2, "Filamentpreis (€/kg)", "eur_kg", "20")
        row(3, "Gewicht (g)", "g", "50")
        ttk.Label(form, text="Druckzeit").grid(row=4, column=0, sticky="w", pady=5, padx=(0, 12))
        self.c_dur = DurationEntry(form, 3, lambda: self.calc())
        self.c_dur.grid(row=4, column=1, sticky="w")
        row(5, "Drucker-Leistung (W)", "w", f"{st['printer_watts']:g}")
        row(6, "Strompreis (€/kWh)", "kwh", f"{st['power_price_kwh']:g}".replace(".", ","))
        row(7, "Maschinenzeit (€/h)", "mh", f"{machine_rate(st):.3g}".replace(".", ","))
        row(8, "Aufschlag Fehldrucke (%)", "fail", f"{st['failure_markup_pct']:g}")
        row(9, "Stückzahl", "qty", "1")
        ttk.Button(form, text="Werte aus Slicer-Datei …", command=self.calc_from_file).grid(row=10, column=1, sticky="w", pady=(10, 0))

        card = ttk.Frame(f, style="Card.TFrame", padding=24)
        card.grid(row=0, column=1, sticky="nsew")
        ttk.Label(card, text="Kosten gesamt", style="CardText.TLabel").pack(anchor="w")
        self.c_total = ttk.Label(card, text="", style="Big.TLabel")
        self.c_total.pack(anchor="w", pady=(0, 12))
        grid = ttk.Frame(card, style="Card.TFrame")
        grid.pack(anchor="w")
        self.c_rows = {}
        for i, k in enumerate(["Material", "Strom", "Maschine", "Aufschlag", "Pro Stück", "Filament gesamt", "Verkaufspreis-Vorschlag"]):
            ttk.Label(grid, text=k, style="CardText.TLabel").grid(row=i, column=0, sticky="w", padx=(0, 24), pady=2)
            lbl = ttk.Label(grid, text="", style="CardText.TLabel")
            lbl.grid(row=i, column=1, sticky="e", pady=2)
            self.c_rows[k] = lbl
        self.calc()

    def calc_pick(self, *_):
        i = self.c_spool.current()
        if 0 <= i < len(self._calc_spools):
            self.c_vars["eur_kg"].set(f"{price_per_g(self._calc_spools[i]) * 1000:.2f}".replace(".", ","))

    def calc_from_file(self):
        p = filedialog.askopenfilename(title="Slicer-Datei wählen", initialdir=self.store.settings.get("watch_folder") or None,
                                       filetypes=[("Slicer-Dateien", "*.gcode *.gco *.g *.3mf"), ("Alle Dateien", "*.*")])
        if not p:
            return
        try:
            info = parse_slicer_file(p)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Datei konnte nicht gelesen werden:\n{e}")
            return
        self.c_vars["g"].set(f"{info['grams']:.1f}".replace(".", ","))
        if info.get("hours"):
            self.c_dur.set_hours(info["hours"])
        s = suggest_spool(self._calc_spools, info)
        if s in self._calc_spools:
            self.c_spool.current(self._calc_spools.index(s))
            self.calc_pick()

    def sale_text(self, each, hours, qty):
        st = self.store.settings
        p = each * (1 + st.get("sale_profit_pct", 0) / 100)          # Maschinenzeit steckt schon in „each“
        p = round(p * 2 + 0.4999) / 2 if p > 0 else 0
        return f"{fmt_eur(p)} pro Stück" + (f"  ({fmt_eur(p * qty)} gesamt)" if qty > 1 else "")

    def calc(self):
        if not hasattr(self, "c_rows"):
            return
        if not hasattr(self, "c_dur"):
            return
        v = {k: num(x.get(), 0) or 0 for k, x in self.c_vars.items()}
        v["h"] = self.c_dur.hours()
        qty = max(v["qty"], 1)
        mat = v["g"] * v["eur_kg"] / 1000
        power = v["h"] * v["w"] / 1000 * v["kwh"]
        extra = (mat + power) * v["fail"] / 100
        machine = v["h"] * v.get("mh", 0)
        each = mat + power + machine + extra
        self.c_total.config(text=fmt_eur(each * qty))
        kwh = f"{v['h'] * v['w'] / 1000:.2f}".replace(".", ",")
        for k, t in [("Material", fmt_eur(mat)), ("Strom", f"{fmt_eur(power)}  ({kwh} kWh)"),
                     ("Maschine", f"{fmt_eur(machine)}  ({fmt_h(v['h'])} × {fmt_eur(v.get('mh', 0))})" if v["h"] else fmt_eur(0)),
                     ("Aufschlag", fmt_eur(extra)), ("Pro Stück", fmt_eur(each)), ("Filament gesamt", fmt_g(v["g"] * qty)),
                     ("Verkaufspreis-Vorschlag", self.sale_text(each, v["h"], qty))]:
            self.c_rows[k].config(text=t)

    # ---------- Tab: Einstellungen
    def build_settings(self):
        outer = ttk.Frame(self.nb)
        self.nb.add(outer, text="Einstellungen")
        s = self.store.settings
        self.s_vars = {}
        cv = tk.Canvas(outer, highlightthickness=0, bd=0, bg=self.pal["bg"])
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        f = ttk.Frame(cv, padding=16)
        cv.create_window(0, 0, window=f, anchor="nw")
        f.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        self.settings_canvas = cv

        def wheel(e):
            if self.nb.index("current") == self.nb.index(outer):
                cv.yview_scroll(-1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1, "units")
        self.bind_all("<MouseWheel>", wheel, add="+")
        self.bind_all("<Button-4>", wheel, add="+")
        self.bind_all("<Button-5>", wheel, add="+")
        r = [0]

        def head(text):
            ttk.Label(f, text=text, style="H2.TLabel").grid(row=r[0], column=0, sticky="w", pady=(14 if r[0] else 0, 6))
            r[0] += 1

        def entry(label, key, width=10):
            ttk.Label(f, text=label).grid(row=r[0], column=0, sticky="w", pady=4, padx=(0, 16))
            val = s[key]
            v = tk.StringVar(value=f"{val:g}".replace(".", ",") if isinstance(val, (int, float)) and not isinstance(val, bool) else str(val))
            e = ttk.Entry(f, textvariable=v, width=width, show="•" if key in ("ha_token", "ac_token") else "")
            e.grid(row=r[0], column=1, sticky="w")
            self.s_vars[key] = v
            r[0] += 1
            return e

        def check(label, key):
            v = tk.BooleanVar(value=bool(s.get(key)))
            ttk.Checkbutton(f, text=label, variable=v).grid(row=r[0], column=1, sticky="w", pady=4)
            self.s_vars[key] = v
            r[0] += 1

        def note(text):
            ttk.Label(f, text=text, style="Muted.TLabel", justify="left").grid(row=r[0], column=1, sticky="w")
            r[0] += 1

        head("Aussehen & Warnungen")
        ttk.Label(f, text="Design").grid(row=r[0], column=0, sticky="w", pady=4)
        self.s_theme = ttk.Combobox(f, values=list(PALETTES), state="readonly", width=10)
        self.s_theme.set(s.get("theme", "Hell"))
        self.s_theme.grid(row=r[0], column=1, sticky="w")
        r[0] += 1
        entry("Warnung unter (g)", "low_threshold_g")
        ttk.Label(f, text="Kallax-Regal steht").grid(row=r[0], column=0, sticky="w", pady=4)
        self.s_kallax = ttk.Combobox(f, values=list(KALLAX_LAYOUT_NAMES.values()), state="readonly", width=18)
        self.s_kallax.set(KALLAX_LAYOUT_NAMES.get(s.get("kallax_layout", "quer"), KALLAX_LAYOUT_NAMES["quer"]))
        self.s_kallax.grid(row=r[0], column=1, sticky="w")
        r[0] += 1
        entry("Spulen pro Kallax-Fach", "fach_capacity")
        note("Einzelne Fächer abschalten (ausgegraut): im Lager Fach anklicken → „Fach abschalten“.")
        check("Beim Start warnen (fast leer / trocknen fällig)", "start_warning")
        entry("Trocknen nach … Tagen (PETG, TPU, Nylon, PC, ASA)", "dry_days_sensitive")
        entry("Trocknen nach … Tagen (PLA, ABS & Rest)", "dry_days_normal")
        ttk.Label(f, text="Offen-Dauer je Material (Tage)").grid(row=r[0], column=0, sticky="w", pady=4)
        self.s_drymat = tk.StringVar(value=", ".join(f"{k}={v:g}" for k, v in (s.get("dry_days_mat") or {}).items()))
        ttk.Entry(f, textvariable=self.s_drymat, width=44).grid(row=r[0], column=1, sticky="w")
        r[0] += 1
        note("Gilt vor den beiden Werten oben, z. B. „TPU=14, Nylon=7, PA=7, PC=7, PETG=30“. Material passt, wenn es so anfängt\n"
             "(PETG gilt also auch für PETG HF). Leer lassen = nur die beiden Werte oben.")

        head("Die Ente 🦆")
        check("Ente anzeigen (unten im Fenster)", "duck_enabled")
        check("Ente spricht", "duck_voice")
        ttk.Label(f, text="Stimme").grid(row=r[0], column=0, sticky="w", pady=4)
        vf = ttk.Frame(f)
        vf.grid(row=r[0], column=1, sticky="w")
        self.s_voice_engine = ttk.Combobox(vf, values=["Natürlich", "Windows"], state="readonly", width=10)
        self.s_voice_engine.set(s.get("duck_voice_engine", "Natürlich"))
        self.s_voice_engine.pack(side="left")
        self.s_voice_name = ttk.Combobox(vf, values=list(Duck.VOICES), state="readonly", width=20)
        self.s_voice_name.set(s.get("duck_voice_name", "Katja (Frau)"))
        self.s_voice_name.pack(side="left", padx=6)
        r[0] += 1
        ttk.Label(f, text="Sprechtempo der Ente").grid(row=r[0], column=0, sticky="w", pady=4)
        tf = ttk.Frame(f)
        tf.grid(row=r[0], column=1, sticky="w")
        self.s_voice_speed = ttk.Combobox(tf, values=list(Duck.SPEED_NATURAL), state="readonly", width=12)
        sp = s.get("duck_voice_speed", "Langsam")
        self.s_voice_speed.set(sp if sp in Duck.SPEED_NATURAL else "Langsam")
        self.s_voice_speed.pack(side="left")
        ttk.Button(tf, text="▶ Probe hören", command=self.voice_test).pack(side="left", padx=6)
        r[0] += 1
        note("„Natürlich“ = echte, menschliche Stimme (braucht Internet, der Text geht dafür an Microsofts Sprachdienst).\n"
             "Ohne Internet nimmt die Ente automatisch die eingebaute Windows-Stimme.")
        check("Quak-Geräusch beim Antippen", "duck_sound")
        check("Ab und zu Tipps geben", "duck_tips")
        check("Modelle vorschlagen – schaut, was du dir heruntergeladen hast", "duck_models")
        ttk.Label(f, text="Ordner mit deinen Downloads").grid(row=r[0], column=0, sticky="w", pady=4)
        mf = ttk.Frame(f)
        mf.grid(row=r[0], column=1, sticky="w")
        self.s_vars["duck_models_folder"] = tk.StringVar(value=s.get("duck_models_folder", ""))
        ttk.Entry(mf, textvariable=self.s_vars["duck_models_folder"], width=44).pack(side="left")
        ttk.Button(mf, text="Wählen …", command=lambda: self.s_vars["duck_models_folder"].set(
            filedialog.askdirectory(title="Download-Ordner wählen") or self.s_vars["duck_models_folder"].get())).pack(side="left", padx=6)
        r[0] += 1
        note("Leer = dein normaler Downloads-Ordner. Die Ente liest nur die Dateinamen von STL/3MF-Dateien\n"
             "und schlägt dir dazu passende Modelle auf MakerWorld vor – es wird nichts hochgeladen.")
        entry("Einschlafen nach … Minuten ohne Klick", "duck_sleep_min")
        ttk.Label(f, text="Outfit").grid(row=r[0], column=0, sticky="w", pady=4)
        of = ttk.Frame(f)
        of.grid(row=r[0], column=1, sticky="w")
        self.s_outfit = ttk.Combobox(of, state="readonly", width=18)
        self.s_outfit.pack(side="left")
        self.lbl_outfits = ttk.Label(of, text="", style="Muted.TLabel")
        self.lbl_outfits.pack(side="left", padx=8)
        r[0] += 1
        self.fill_outfits()

        head("Eigene Filament-Marken")
        ttk.Label(f, text="Zusätzliche Marken\n(eine pro Zeile)").grid(row=r[0], column=0, sticky="nw", pady=4)
        self.s_brands = tk.Text(f, width=40, height=5, font=("Segoe UI", 10), bd=1, relief="solid",
                                bg=self.pal["field"], fg=self.pal["ink"], insertbackground=self.pal["ink"])
        self.s_brands.insert("1.0", "\n".join(s.get("custom_brands", [])))
        self.s_brands.grid(row=r[0], column=1, sticky="w", pady=4)
        r[0] += 1
        note(f"{len(BRANDS)} bekannte Marken sind schon eingebaut. Hier ergänzt du weitere –\n"
             "neue Marken, die du beim Anlegen einer Spule eintippst, landen automatisch hier.")

        head("Kosten")
        entry("Strompreis (€/kWh)", "power_price_kwh")
        entry("Drucker-Leistung (W)", "printer_watts")
        entry("Aufschlag Fehldrucke (%)", "failure_markup_pct")
        entry("Drucker-Kaufpreis (€, mit ACE Pro)", "printer_price")
        entry("Nutzungsdauer (Druckstunden)", "printer_life_h")
        entry("Maschinenzeit ohne Kaufpreis (€/h)", "sale_hourly")
        self.lbl_mrate = ttk.Label(f, text=f"→ Maschinenzeit: {fmt_eur(machine_rate(s))} pro Druckstunde", style="Muted.TLabel")
        self.lbl_mrate.grid(row=r[0], column=0, columnspan=2, sticky="w")
        r[0] += 1
        note("Jeder Druck kostet: Material + Strom + Maschinenzeit (Kaufpreis ÷ Nutzungsdauer, für Verschleiß und Abnutzung).\n"
             "Ohne Kaufpreis gilt der feste Wert pro Stunde. Auf 0 setzen, wenn du Maschinenzeit nicht mitrechnen willst.")
        entry("Spülabfall pro Farbwechsel (g)", "flush_g")
        note("Bei Mehrfarb-Drucken mit der ACE Pro: Anzahl Farbwechsel aus der Slicer-Datei × diesen Wert = Spülabfall,\n"
             "der zusätzlich abgebucht wird. 0 lassen, wenn dein Slicer den Abfall schon im Verbrauch mitzählt.")
        entry("Druckstunden vor dem Programm", "printer_hours_offset")
        note("Für den Wartungsplan und die Druckstunden gesamt – steht oft im Drucker-Menü unter „Info“.")

        head("Verkaufen & Rechnungen")
        entry("Gewinnaufschlag (%)", "sale_profit_pct")
        note("Daraus schlägt der Verkaufsrechner einen Preis vor (Filament + Strom + Fehldruck-Aufschlag + Maschinenzeit,\n"
             "dann der Gewinnaufschlag, aufgerundet auf 50 Cent).")
        entry("Absender – Name", "inv_name", 44)
        entry("Absender – Adresse (mit Komma trennen)", "inv_address", 44)
        entry("Kontakt (E-Mail / Telefon)", "inv_contact", 44)
        entry("Nächste Rechnungsnummer", "inv_next")
        check("Hinweis „Kleinunternehmer, § 19 UStG – keine Umsatzsteuer“ auf die Rechnung", "inv_small_business")
        note("Rechnungen landen als HTML im Ordner „Rechnungen“ unter Dokumente\\Filament-Manager – im Browser mit Strg+P drucken\n"
             "oder als PDF speichern. Wer regelmäßig verkauft, sollte vorher klären, ob ein Gewerbe nötig ist.")

        head("Backup & Updates")
        check("Jeden Tag automatisch ein Backup anlegen (Ordner „Backups“)", "backup_enabled")
        entry("Wie viele Backups behalten", "backup_keep")
        bk = ttk.Frame(f)
        bk.grid(row=r[0], column=1, sticky="w", pady=(4, 0))
        ttk.Button(bk, text="Jetzt sichern", command=lambda: self.run_backup(force=True)).pack(side="left")
        ttk.Button(bk, text="Backup-Ordner öffnen", command=lambda: self.open_folder(os.path.join(data_dir(), "Backups"))).pack(side="left", padx=6)
        r[0] += 1
        check("Beim Start nach neuen Versionen auf GitHub schauen", "update_check")
        uf = ttk.Frame(f)
        uf.grid(row=r[0], column=1, sticky="w", pady=(4, 0))
        ttk.Button(uf, text="Jetzt nach Updates suchen", command=lambda: self.update_check(manual=True)).pack(side="left")
        ttk.Button(uf, text="Was ist neu?", command=lambda: self.whats_new(force=True)).pack(side="left", padx=6)
        r[0] += 1

        head("Slicer-Ordner überwachen")
        ttk.Label(f, text="Ordner").grid(row=r[0], column=0, sticky="w", pady=4)
        wf = ttk.Frame(f)
        wf.grid(row=r[0], column=1, sticky="w")
        self.s_vars["watch_folder"] = tk.StringVar(value=s.get("watch_folder", ""))
        ttk.Entry(wf, textvariable=self.s_vars["watch_folder"], width=44).pack(side="left")
        ttk.Button(wf, text="Wählen …", command=self.pick_folder).pack(side="left", padx=6)
        r[0] += 1
        check("Home Assistant zieht fertige Drucke ab – hier nicht mehr nachfragen", "ha_books")
        note("Solange der Haken an ist, bietet das Programm keine Drucke von selbst zum Buchen an.")
        check("Neue .gcode / .3mf-Dateien automatisch zum Buchen anbieten", "watch_enabled")
        note("Am besten den Ordner nehmen, in den dein Slicer exportiert (z. B. Dokumente\\3D-Druck).\n"
             "Dateien, die schon drin liegen, werden ignoriert – nur neue lösen eine Abfrage aus.")

        head("Direkt aus dem Slicer (auch beim Drucken per WLAN)")
        note("Damit jeder Druck ankommt – egal ob exportiert oder direkt an den Kobra geschickt:\n"
             "1. Im Slicer rechts: Prozess → Erweitert/Experte einschalten → Reiter „Sonstiges“ (Others)\n"
             "2. Bei „Post-Processing-Skripte“ diesen Befehl einfügen und das Profil speichern:")
        cf = ttk.Frame(f)
        cf.grid(row=r[0], column=1, sticky="w", pady=(6, 0))
        self.cmd_var = tk.StringVar(value=import_command())
        ttk.Entry(cf, textvariable=self.cmd_var, width=60, state="readonly").pack(side="left")
        ttk.Button(cf, text="Befehl kopieren", style="Accent.TButton", command=self.copy_cmd).pack(side="left", padx=6)
        r[0] += 1
        bf2 = ttk.Frame(f)
        bf2.grid(row=r[0], column=1, sticky="w", pady=(6, 0))
        ttk.Button(bf2, text="Eingangs-Ordner öffnen", command=self.open_inbox).pack(side="left")
        r[0] += 1
        note("Danach fragt der Filament-Manager bei jedem Druck nach, auf welche Spule gebucht wird.\n"
             "Ist das Programm gerade zu, kommen die Abfragen beim nächsten Start.")

        head("Handy & Cloud-Sync (Supabase)")
        note("Einmalig einrichten – Schritt-für-Schritt-Anleitung im README auf GitHub.")
        entry("Supabase-URL", "sb_url", 44)
        entry("Anon- / Publishable-Key", "sb_key", 44)
        entry("E-Mail", "sb_email", 44)
        ttk.Label(f, text="Passwort").grid(row=r[0], column=0, sticky="w", pady=4)
        self.sb_pw = tk.StringVar()
        ttk.Entry(f, textvariable=self.sb_pw, width=44, show="•").grid(row=r[0], column=1, sticky="w")
        r[0] += 1
        cb2 = ttk.Frame(f)
        cb2.grid(row=r[0], column=1, sticky="w", pady=(6, 0))
        ttk.Button(cb2, text="Anmelden", style="Accent.TButton", command=self.cloud_login).pack(side="left")
        ttk.Button(cb2, text="Jetzt synchronisieren", command=lambda: self.sync_now(manual=True)).pack(side="left", padx=6)
        ttk.Button(cb2, text="Abmelden", command=self.cloud_logout).pack(side="left")
        r[0] += 1
        self.lbl_sync = ttk.Label(f, text=("Angemeldet als " + s["sb_email"]) if s.get("sb_refresh") else "Nicht angemeldet",
                                  style="Muted.TLabel")
        self.lbl_sync.grid(row=r[0], column=1, sticky="w", pady=(4, 0))
        r[0] += 1
        check("Automatisch synchronisieren (nach jeder Änderung und alle 30 Sekunden)", "sync_enabled")
        ttk.Label(f, text="Handy-Link").grid(row=r[0], column=0, sticky="w", pady=4)
        hf = ttk.Frame(f)
        hf.grid(row=r[0], column=1, sticky="w")
        self.link_var = tk.StringVar(value=handy_link(s))
        ttk.Entry(hf, textvariable=self.link_var, width=44, state="readonly").pack(side="left")
        ttk.Button(hf, text="Link kopieren", command=self.copy_link).pack(side="left", padx=6)
        r[0] += 1
        note("Den Link an dich selbst schicken (z. B. per WhatsApp/Mail), am Handy öffnen, mit derselben\n"
             "E-Mail + Passwort anmelden und im Browser-Menü „Zum Startbildschirm hinzufügen“ wählen.")

        head("3D-Drucker: Drucke starten (Anycubic-Cloud)")
        entry("Anycubic-Token", "ac_token", 34)
        af = ttk.Frame(f)
        af.grid(row=r[0], column=1, sticky="w", pady=(2, 0))
        r[0] += 1

        def take_token():
            tok = drucker.slicer_token()
            if not tok:
                messagebox.showinfo(APP_NAME, "Im Anycubic Slicer auf diesem PC wurde keine Anmeldung gefunden.\n"
                                              f"Bitte den Anycubic Slicer öffnen und anmelden.\n\n(gesucht in {drucker.slicer_conf_path()})")
                return
            self.s_vars["ac_token"].set(tok)
            self.save_settings()
            self.set_status("Anycubic-Anmeldung aus dem Slicer übernommen.")

        def test_printer():
            self.save_settings()
            if not drucker.available():
                messagebox.showinfo(APP_NAME, drucker.INSTALL_HINT)
                return
            tok = self.store.settings.get("ac_token", "")
            self.set_status("Prüfe Verbindung zur Anycubic-Cloud …")

            def run():
                try:
                    ps = drucker.Drucker(tok).printers()
                    msg = ("Verbindung klappt ✓\n\n" + "\n".join(f"• {p['name']} ({p['model']}) – {'online' if p['online'] else 'offline'}"
                                                                     + (f", ACE mit {len(p['ace'])} Fächern" if p["ace"] else "") for p in ps)
                           if ps else "Angemeldet, aber kein Drucker im Konto gefunden.")
                except Exception as e:
                    msg = f"Verbindung klappt nicht:\n{e}"
                self.call_main(lambda: (messagebox.showinfo(APP_NAME, msg), self.set_status("")))
            threading.Thread(target=run, daemon=True).start()
        ttk.Button(af, text="Aus Anycubic Slicer übernehmen", command=take_token).pack(side="left")
        ttk.Button(af, text="Verbindung testen", command=test_printer).pack(side="left", padx=6)
        check("Druckaufträge vom Handy annehmen und starten", "ac_phone_jobs")
        note("Damit startest du geslicte Dateien direkt aus dem Programm (Aufträge → „🖨 Drucken …“, Planen → „🖨 Druck starten …“).\n"
             "Das Programm meldet sich dafür wie der Anycubic Slicer an. Das Token bleibt nur auf diesem PC.")

        head("Home Assistant")
        entry("Adresse", "ha_url", 44)
        entry("Long-Lived Access Token", "ha_token", 44)
        check("Nach jeder Änderung und beim Start automatisch senden", "ha_auto_sync")
        note("Token: Home Assistant → Profil (unten links) → Sicherheit → Langlebige Zugangs-Token.\n"
             "Sensoren: sensor.filament_gesamt und sensor.filament_spule_<Nr> (Wert in Gramm).")

        bf = ttk.Frame(f)
        bf.grid(row=r[0], column=1, sticky="w", pady=(16, 0))
        ttk.Button(bf, text="Speichern", style="Accent.TButton", command=self.save_settings).pack(side="left")
        ttk.Button(bf, text="Jetzt an Home Assistant senden", command=lambda: (self.save_settings(), self.sync_ha())).pack(side="left", padx=8)

    def cloud_login(self):
        self.save_settings()
        st = self.store.settings
        if not (st.get("sb_url") and st.get("sb_key") and st.get("sb_email") and self.sb_pw.get()):
            messagebox.showinfo(APP_NAME, "Bitte Supabase-URL, Anon-Key, E-Mail und Passwort eintragen.")
            return
        self.set_sync_status("Melde an …")
        cloud, pw = Cloud(dict(st)), self.sb_pw.get()

        def run():
            try:
                cloud.login(st["sb_email"], pw)
                self.call_main(done, cloud.st, None)
            except Exception as e:
                self.call_main(done, None, e)

        def done(cst, err):
            if err:
                self.set_sync_status(f"✗ Anmeldung fehlgeschlagen: {err}")
                messagebox.showerror(APP_NAME, f"Anmeldung fehlgeschlagen:\n{err}")
                return
            for k in ("sb_access", "sb_refresh", "sb_exp", "sb_uid", "sb_email"):
                st[k] = cst[k]
            st["sync_enabled"] = True
            self.s_vars["sync_enabled"].set(True)
            self.sb_pw.set("")
            self.store.write()
            self.set_sync_status(f"✓ Angemeldet als {st['sb_email']} – synchronisiere …")
            self.sync_now()

        threading.Thread(target=run, daemon=True).start()

    def cloud_logout(self):
        st = self.store.settings
        for k in ("sb_access", "sb_refresh", "sb_uid"):
            st[k] = ""
        st["sync_enabled"] = False
        self.s_vars["sync_enabled"].set(False)
        self.store.write()
        self.set_sync_status("Abgemeldet. Deine Daten bleiben auf diesem PC erhalten.")

    def copy_link(self):
        self.link_var.set(handy_link(self.store.settings))
        self.clipboard_clear()
        self.clipboard_append(self.link_var.get())
        self.set_status("Handy-Link kopiert.")

    def copy_cmd(self):
        self.clipboard_clear()
        self.clipboard_append(self.cmd_var.get())
        self.set_status("Befehl kopiert – jetzt im Slicer bei Post-Processing-Skripte einfügen (Strg+V).")

    def open_inbox(self):
        self.open_folder(INBOX)

    def open_folder(self, folder):
        os.makedirs(folder, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            messagebox.showinfo(APP_NAME, f"Ordner: {folder}\n({e})")

    # ---------- Backup, Updates, Neuigkeiten
    def run_backup(self, force=False):
        st = self.store.settings
        if force:
            st["backup_last"] = ""
            if not st.get("backup_enabled", True):
                st["backup_enabled"], was_off = True, True
            else:
                was_off = False
        try:
            self.store.write()
            path = daily_backup(self.store)
            if force and was_off:
                st["backup_enabled"] = False
            if path:
                self.store.write()
                self.set_status(f"Backup gespeichert: {os.path.basename(path)}")
        except Exception as e:
            self.set_status(f"Backup fehlgeschlagen: {e}")
        if not force:
            self.after(60 * 60 * 1000, self.run_backup)     # stündlich prüfen – neuer Tag → neues Backup

    def update_check(self, manual=False):
        if not manual and not self.store.settings.get("update_check", True):
            return

        def run():
            try:
                res = check_update()
                self.call_main(done, res, None)
            except Exception as e:
                self.call_main(done, None, e)

        def done(res, err):
            if err or not res:
                if manual:
                    messagebox.showinfo(APP_NAME, f"Konnte GitHub nicht erreichen.\n{err or ''}")
                return
            ver, url = res
            if version_tuple(ver) <= version_tuple(APP_VERSION):
                if manual:
                    messagebox.showinfo(APP_NAME, f"Du hast schon die neueste Version ({APP_VERSION}). 🦆")
                return
            self.set_status(f"🦆 Neue Version {ver} ist da!")
            if messagebox.askyesno(APP_NAME, f"Version {ver} ist auf GitHub erschienen (du hast {APP_VERSION}).\n\nJetzt aktualisieren?"):
                self.do_update(url)

        threading.Thread(target=run, daemon=True).start()

    def do_update(self, url):
        if not (getattr(sys, "frozen", False) and sys.platform == "win32" and url):
            webbrowser.open(f"https://github.com/{GITHUB_REPO}/releases/latest")
            return
        exe = sys.executable
        new = exe + ".neu"
        self.set_status("Lade neue Version herunter …")

        def run():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
                with urllib.request.urlopen(req, timeout=120) as r, open(new, "wb") as fh:
                    while True:
                        chunk = r.read(1 << 16)
                        if not chunk:
                            break
                        fh.write(chunk)
                self.call_main(swap, None)
            except Exception as e:
                self.call_main(swap, e)

        def swap(err):
            if err:
                messagebox.showerror(APP_NAME, f"Download fehlgeschlagen:\n{err}")
                return
            bat = os.path.join(app_dir(), "update.bat")
            with open(bat, "w", encoding="utf-8") as fh:
                fh.write(f'@echo off\r\nping 127.0.0.1 -n 3 >nul\r\n:retry\r\nmove /y "{new}" "{exe}" >nul || (ping 127.0.0.1 -n 2 >nul & goto retry)\r\n'
                         f'start "" "{exe}"\r\ndel "%~f0"\r\n')
            self.store.save()
            import subprocess
            # Wichtig: Die neue EXE darf die PyInstaller-Variablen dieses Prozesses nicht erben – sonst sucht sie
            # ihre python312.dll im alten Temp-Ordner, der beim Beenden gelöscht wird („Failed to load Python DLL“).
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("_PYI", "_MEIPASS"))}
            env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000, env=env)
            self.destroy()

        threading.Thread(target=run, daemon=True).start()

    def whats_new(self, force=False):
        st = self.store.settings
        seen = st.get("seen_version", "")
        if not force and (seen == APP_VERSION or not seen):
            if not seen:                         # erster Start überhaupt → nichts erklären
                st["seen_version"] = APP_VERSION
                self.store.write()
            return
        lines = []
        for v in sorted(WHATS_NEW, key=version_tuple, reverse=True):
            if force or version_tuple(v) > version_tuple(seen):
                lines.append(f"Version {v}:")
                lines += [f"   • {x}" for x in WHATS_NEW[v]]
        st["seen_version"] = APP_VERSION
        self.store.write()
        if lines:
            self.duck_news("\n".join(lines))

    def duck_news(self, text):
        if self.store.settings.get("duck_enabled", True) and self.duck.x is not None:
            self.duck.news(text)
        else:
            messagebox.showinfo(f"{APP_NAME} – Was ist neu?", "🦆 Quak! Das ist neu:\n\n" + text)

    def voice_test(self):
        st = self.store.settings
        old = {k: st.get(k) for k in ("duck_voice_speed", "duck_voice_engine", "duck_voice_name")}
        st.update(duck_voice_speed=self.s_voice_speed.get(), duck_voice_engine=self.s_voice_engine.get(),
                  duck_voice_name=self.s_voice_name.get())
        if sys.platform != "win32":
            messagebox.showinfo(APP_NAME, "Sprechen geht nur unter Windows.")
        else:
            self.duck.speak("Quak! Hallo, ich bin deine Druck-Ente. So klinge ich, wenn ich dir Tipps gebe.", force=True)
        st.update(old)

    def fill_outfits(self, keep=False):
        if not hasattr(self, "s_outfit"):
            return
        have = unlocked_outfits(achievements(self.store))
        self.s_outfit["values"] = ["Automatisch (Jahreszeit)", "Keins"] + have
        if keep and self.s_outfit.get() in self.s_outfit["values"]:
            pass
        else:
            cur = self.store.settings.get("duck_outfit", "Automatisch")
            self.s_outfit.set("Automatisch (Jahreszeit)" if cur == "Automatisch" or (cur not in have and cur != "Keins") else cur)
        locked = [f"{o} ({why})" for o, (_, why) in OUTFITS.items() if o not in have]
        self.lbl_outfits.config(text=("Noch freischalten: " + ", ".join(locked)) if locked else "Alle Outfits freigeschaltet! 👑")

    def achievements_cached(self):
        t, a = self._ach_cache
        if time.time() - t > 30:
            a = achievements(self.store)
            self._ach_cache = (time.time(), a)
        return a

    def dry_due(self):
        st = self.store.settings
        return [s for s in self.store.spools if not s.get("ordered") and dry_status(s, st)[1]]

    def pick_folder(self):
        d = filedialog.askdirectory(title="Slicer-Ausgabeordner wählen")
        if d:
            self.s_vars["watch_folder"].set(d)

    def save_settings(self):
        s = self.store.settings
        for k, v in self.s_vars.items():
            if isinstance(v, tk.BooleanVar):
                s[k] = v.get()
            elif k in ("ha_url", "ha_token", "ac_token", "watch_folder", "sb_url", "sb_key", "sb_email", "inv_name", "inv_address", "inv_contact",
                       "duck_models_folder"):
                s[k] = v.get().strip()
            else:
                n = num(v.get())
                if n is not None:
                    s[k] = n
        s["custom_brands"] = [b.strip() for b in self.s_brands.get("1.0", "end").splitlines() if b.strip()]
        if hasattr(self, "s_drymat"):
            tab = {}
            for part in re.split(r"[,;\n]+", self.s_drymat.get()):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k.strip() and num(v) is not None and num(v) > 0:
                        tab[k.strip().upper()] = num(v)
            s["dry_days_mat"] = tab
        if hasattr(self, "lbl_mrate"):
            self.lbl_mrate.config(text=f"→ Maschinenzeit: {fmt_eur(machine_rate(s))} pro Druckstunde")
        if hasattr(self, "c_vars") and "mh" in self.c_vars:
            self.c_vars["mh"].set(f"{machine_rate(s):.3g}".replace(".", ","))
        if hasattr(self, "s_outfit") and self.s_outfit.get():
            s["duck_outfit"] = self.s_outfit.get().split(" (")[0]
        if hasattr(self, "s_voice_speed") and self.s_voice_speed.get():
            s["duck_voice_speed"] = self.s_voice_speed.get()
            s["duck_voice_engine"] = self.s_voice_engine.get()
            s["duck_voice_name"] = self.s_voice_name.get()
        kallax_msg = ""
        if hasattr(self, "s_kallax"):
            lay = next((k for k, v in KALLAX_LAYOUT_NAMES.items() if v == self.s_kallax.get()), "quer")
            if lay != s.get("kallax_layout", "quer"):
                s["kallax_layout"] = lay
                set_kallax(lay)
                lost = sum(1 for sp in self.store.spools if sp.get("fach") and sp["fach"] not in FAECHER
                           and not is_printer_slot(sp["fach"]) and sp.get("remaining_g", 0) > 0)
                kallax_msg = (f" Regal umgestellt. {lost} Spule(n) liegen jetzt in einem Fach, das es nicht mehr gibt – "
                              "die bitte neu einsortieren." if lost else " Regal umgestellt.")
        theme_changed = self.s_theme.get() != s.get("theme")
        s["theme"] = self.s_theme.get()
        self.store.save()
        if hasattr(self, "link_var"):
            self.link_var.set(handy_link(s))
        self.schedule_sync(500)
        if theme_changed:
            self.apply_theme()
        self.refresh()
        self.set_status("Einstellungen gespeichert." + (" Ordner-Wächter aktiv." if s["watch_enabled"] and not s.get("ha_books") and s["watch_folder"] else "") + kallax_msg)
        if kallax_msg:
            self.draw_regal()

    def sync_ha(self):
        self.set_status("Sende an Home Assistant …")
        ha_push(self.store.settings, list(self.store.spools),
                lambda ok, msg: self.call_main(self.set_status, ("✓ " if ok else "✗ ") + msg))

    # ---------- Anzeige aktualisieren
    def refresh(self):
        st = self.store
        low = st.settings["low_threshold_g"]
        q = self.search.get().lower().strip()
        keyf = {
            "id": lambda s: s["id"], "farbe": lambda s: s.get("color_name", "").lower(),
            "material": lambda s: s.get("material", ""), "hersteller": lambda s: s.get("brand", "").lower(),
            "ort": lambda s: s.get("location", "").lower(), "rest": lambda s: s["remaining_g"],
            "fach": lambda s: (FAECHER.index(s["fach"]) if s.get("fach") in FAECHER else
                               50 + PRINTER_SLOTS.index(s["fach"]) if is_printer_slot(s.get("fach", "")) else 99),
            "temp": lambda s: s.get("temp_nozzle") or 0,
            "fuellung": lambda s: s["remaining_g"] / (s["net_g"] or 1), "trocken": lambda s: -1 if s.get("sealed") else dry_status(s, st.settings)[0],
            "preis": price_per_g, "notiz": lambda s: s.get("note", "").lower(), "bew": lambda s: s.get("rating") or 0,
        }[self.sort_key]
        rows = sorted(st.spools, key=keyf, reverse=self.sort_rev)

        sel = self.tv.selection()
        self.tv.delete(*self.tv.get_children())
        for s in rows:
            hay = f"{spool_label(s)} {s.get('note', '')} {s.get('location', '')} {s.get('fach', '')} {s.get('ean', '')}".lower()
            if q and q not in hay:
                continue
            days, overdue = dry_status(s, st.settings)
            tags = ["empty"] if s["remaining_g"] <= 0 else ["low"] if s["remaining_g"] < low else []
            if overdue:
                tags.append("dry")
            if s.get("ordered"):
                tags = ["ordered"]
                dry_txt = "🚚 unterwegs"
            elif s.get("sealed"):
                tags.append("sealed")
                dry_txt = "eingeschweißt"
            else:
                dry_txt = ("⚠ " if overdue else "") + (f"{days} Tg." + ("" if s.get("dried") else " (offen)"))
            self.tv.insert("", "end", iid=str(s["id"]), tags=tags, image=self.swatch(s.get("color", "#888888"), s.get("color2", "")), values=(
                s["id"], s.get("color_name") or s.get("color", ""), s.get("material", ""), s.get("brand", ""),
                s.get("fach", ""), s.get("location", ""), fmt_g(s["remaining_g"]), bar(s["remaining_g"] / (s["net_g"] or 1)),
                dry_txt, (f"{s['temp_nozzle']:g}/{s.get('temp_bed') or 0:g}" if s.get("temp_nozzle") else ""),
                f"{price_per_g(s) * 1000:.2f}".replace(".", ","), stars(s.get("rating")), s.get("note", "")))
        self.after_idle(self.place_watermark)
        keep = [i for i in sel if self.tv.exists(i)]
        if keep:
            self.tv.selection_set(keep)

        total = sum(s["remaining_g"] for s in st.spools if not s.get("ordered"))
        value = sum(s["remaining_g"] * price_per_g(s) for s in st.spools if not s.get("ordered"))
        n_low = sum(1 for s in st.spools if 0 < s["remaining_g"] < low and not s.get("ordered"))
        n_ordered = sum(1 for s in st.spools if s.get("ordered"))
        n_dry = sum(1 for s in st.spools if dry_status(s, st.settings)[1])
        n_sealed = sum(1 for s in st.spools if s.get("sealed") and s["remaining_g"] > 0)
        self.lbl_summary.config(text=f"{fmt_g(total)} Filament auf Lager" if st.spools else "Noch keine Spulen")
        sub = f"{len(st.spools)} Spulen · Restwert {fmt_eur(value)}"
        if n_sealed:
            sub += f" · {n_sealed} eingeschweißt"
        if n_ordered:
            sub += f" · {n_ordered} unterwegs"
        if n_low:
            sub += f" · {n_low} fast leer"
        if n_dry:
            sub += f" · {n_dry}× trocknen fällig"
        if st.settings.get("watch_enabled") and st.settings.get("watch_folder") and not st.settings.get("ha_books"):
            sub += " · Ordner-Wächter an"
        self.lbl_sub.config(text=sub if st.spools else "Leg mit „+ Neue Spule“ deine erste Spule an.")

        self.lager.aktualisieren()

        labels = ["Alle Spulen"] + [spool_label(x) for x in sorted(st.spools, key=lambda x: x["id"])]
        self.h_filter["values"] = labels
        if self.h_filter.get() not in labels:
            self.h_filter.set("Alle Spulen")
        flt = self.h_filter.get()
        fs = next((x for x in st.spools if spool_label(x) == flt), None)
        projects = ["Alle Projekte"] + sorted({h.get("project", "") for h in st.history if h.get("project")}, key=str.lower)
        self.h_proj["values"] = projects
        if self.h_proj.get() not in projects:
            self.h_proj.set("Alle Projekte")
        pf = "" if self.h_proj.get() == "Alle Projekte" else self.h_proj.get()
        hist = [h for h in st.history if (not fs or h.get("spool_uid") == fs.get("uid")) and (not pf or h.get("project") == pf)]
        self.htv.delete(*self.htv.get_children())
        for h in hist:
            cost = hist_cost(h)
            name = ("📷 " if h.get("photos") else "") + ("✗ Fehldruck: " if h.get("failed") else "") + h.get("name", "")
            extra = [x for x in (h.get("fail_reason", ""), f"{fmt_g(h['flush_g'])} Spülabfall" if h.get("flush_g") else "") if x]
            if extra:
                name += "  (" + ", ".join(extra) + ")"
            self.htv.insert("", "end", iid=h["uid"], tags=("failed",) if h.get("failed") else (), values=(
                h.get("date", ""), name, h.get("project", ""), h.get("spool", ""), fmt_g(h["grams"]),
                fmt_h(h["hours"]) if h.get("hours") else "", fmt_eur(h.get("cost_material", 0)),
                fmt_eur(h.get("cost_power", 0)), fmt_eur(h.get("cost_machine", 0)) if "cost_machine" in h else "–", fmt_eur(cost)))
        tg = sum(h["grams"] for h in hist)
        tc = sum(hist_cost(h) for h in hist)
        nf = sum(1 for h in hist if h.get("failed"))
        self.lbl_hist.config(text=f"{len(hist)} Drucke · {fmt_g(tg)} verbraucht · {fmt_eur(tc)}" + (f" · {nf} Fehldrucke" if nf else ""))
        if hasattr(self, "qtv"):
            self.refresh_plan()
        self.refresh_insights()
        if hasattr(self, "otv"):
            self.refresh_orders()
        if hasattr(self, "mtv") and self.models:
            self.refresh_models()
        if hasattr(self, "rg_cv"):
            self.draw_regal()

        if hasattr(self, "s_brands") and self.focus_get() is not self.s_brands:
            want = "\n".join(st.settings.get("custom_brands", []))
            if self.s_brands.get("1.0", "end").strip() != want:
                self.s_brands.delete("1.0", "end")
                self.s_brands.insert("1.0", want)
        self._calc_spools = list(st.spools)
        self.c_spool["values"] = [spool_label(s) for s in self._calc_spools]
        self.draw_stats()
        self._ach_cache = (0, [])
        if hasattr(self, "s_outfit"):
            self.fill_outfits(keep=True)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and "--import" in sys.argv[1:]:
        run_import(sys.argv)
        sys.exit(0)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FilamentManager.App")
        except Exception:
            pass
    App().mainloop()
