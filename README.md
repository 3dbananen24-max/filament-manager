# Filament-Manager

<img src="assets/logo.png" width="160" alt="druck.ente">

Windows-Programm für 3D-Druck-Filament: Spulen-Lager, Verbrauch direkt aus Slicer-Dateien, Trocknungs-Erinnerung, Kostenrechner, Statistik und Sync nach Home Assistant.

## Handy-App

**https://3dbananen24-max.github.io/filament-manager/** – läuft im Handy-Browser, lässt sich auf den Startbildschirm legen und synchronisiert über die Cloud mit dem PC-Programm (Einrichtung siehe unten).

## Download

**[Filament-Manager-Setup.exe herunterladen](../../releases/latest/download/Filament-Manager-Setup.exe)** – installieren wie jedes andere Programm (Startmenü, Desktop-Verknüpfung, unter „Apps“ deinstallierbar). Python wird nicht benötigt. Updates kommen danach direkt im Programm.

Ohne Installation geht auch die einzelne [Filament-Manager.exe](../../releases/latest/download/Filament-Manager.exe).

Installer und EXE werden bei jeder Änderung automatisch von GitHub gebaut (siehe Tab *Actions*).

> Windows zeigt beim ersten Start evtl. „Der Computer wurde durch Windows geschützt“, weil die EXE nicht signiert ist. Dann auf **Weitere Informationen → Trotzdem ausführen** klicken.

## Funktionen

- **Großes neues Aussehen (ab 5.0)**: Menü links, Lager mit Kacheln wie die Lager-Seite in Home Assistant, Regal und Drucker-Fächer direkt dabei, Regal-Check; laufender Druck und ACE-Feuchte aus Home Assistant (Adresse und Token unter *Einstellungen*)
- **Kosten je Druck** aus Material, Strom und **Maschinenzeit** (Kaufpreis ÷ Nutzungsdauer), **Spülabfall** bei Farbwechseln (ACE Pro), **Projekte** (mehrere Drucke bündeln, mit Gesamtkosten), **Fotos** im Verlauf, Fehldrucke mit **Grund**
- **Lernt aus dem Nachwiegen**, wie genau der Slicer je Marke + Material ist, und rechnet danach genauer
- **Offen-Dauer je Material** (z. B. TPU 14 Tage, Nylon/PC 7), **Barcode (EAN)** merken, **Daten aus Produkt-Link** übernehmen, **Bewertung** mit Sternen, **zweifarbige Spulen**, **Fehlende Etiketten** drucken
- **Auswertung**: Wartungsplan nach Druckstunden, was bald leer wird, Lagerwert & Ladenhüter, Vergleich zum Vormonat, wann du druckst, Slicer gegen Waage, Fehldruck-Gründe
- **Die druck.ente** 🦆 unten im Fenster: watschelt beim Start rein und winkt, gibt Tipps, sagt was gerade druckt und tanzt auf dem Fortschrittsbalken mit, quakt beim Antippen, schläft bei Pause ein, winkt zum Abschied, trägt Schal/Sonnenbrille je nach Jahreszeit oder freigeschaltete Outfits (Weihnachtsmütze, Fliege, Krone …), schlägt MakerWorld-Modelle passend zu deinen Downloads vor und kann sprechen (Windows-Sprachausgabe)
- **Modelle**: Bibliothek deiner STL/3MF/OBJ-Dateien (Ordner frei wählbar) mit Vorschaubild bzw. 3D-Vorschau, **„Schon gedruckt“** mit Datum und Spule (auch automatisch erkannt), **Schlagwörter** mit Filter, **doppelte Dateien finden**
- **Aufträge** (Drucke für andere): Kunde, Farbwunsch-Check („reicht das Filament?“), Stand Offen → Druckt → Fertig → Abgeholt, Bezahlt-Haken, **Rechnung per Klick** (HTML → drucken/PDF), **Kundenliste**
- **Verkaufsrechner**: Preisvorschlag aus Filament, Strom, Fehldruck-Aufschlag, Druckstunden und Gewinnaufschlag
- **Einkaufen**: Shop-Link pro Spule, aus der Einkaufsliste mit einem Klick zum Shop, bestellte Spulen als **„unterwegs“** (bei Ankunft ein Klick → ins Lager und ins Regal), **Preisverlauf** pro Sorte
- **Backup** jeden Tag automatisch (Ordner `Backups`, die letzten 14 bleiben) und **Update-Hinweis**, wenn auf GitHub eine neue Version liegt – Update per Klick, danach erklärt die Ente, was neu ist
- **Kallax-Regal (4×3)**: Fach pro Spule, Regal-Ansicht mit Farben, „Wo ist meine Spule?“, Füllstand pro Fach, automatischer Fach-Vorschlag
- **Mindestbestand** pro Sorte (z. B. „Sunlu PETG Schwarz – immer 2 Spulen“), fehlt etwas, steht es auf der Einkaufsliste
- **Planen**: Druckwarteschlange (prüft, ob das Filament reicht) und automatische Einkaufsliste
- **Drucktemperaturen** pro Spule, **Fehldrucke** erfassen (nur gedruckter Anteil wird abgezogen), **Verlauf pro Spule**
- **Erfolge** und **meistverdruckte Farben** in der Statistik, **QR-Etiketten** und **Musterplättchen** (Farbprobe als STL) für die Spulen, **Filament-Adventskalender** im Dezember, **CSV-Import** (z. B. Bestellungen)

- **Handy-App mit Cloud-Sync** (Lager, Verbrauch buchen, Nachwiegen, Trocknen, Eingeschweißt, neue Spulen, Barcode-Scan, Verlauf, Statistik & Auswertung) und **Widget** für den Startbildschirm (Android-App)

- **Markenliste** mit über 200 Filament-Herstellern zum Auswählen (Tippen filtert die Liste), eigene Marken werden gemerkt
- **Merkt sich, was du oft benutzt** – neue Spulen werden mit deiner häufigsten Marke, Material, Preis, Leerspulengewicht und Lagerort vorbelegt; beim Markenwechsel passt sich der Preis an; Farbnamen bekommen automatisch ihre Farbe; Oft benutztes steht oben in den Listen
- **Druckzeit** bequem in Stunden und Minuten
- **Lager** mit Farbmuster, Restgramm, Füllstand, Lagerort, Suche und CSV-Export
- **Verbrauch buchen** – manuell oder aus `.gcode` / gesliced `.3mf` (Anycubic Slicer Next, OrcaSlicer, PrusaSlicer, Bambu Studio, Cura, Simplify3D): Gramm, Druckzeit, Material und Farbe werden ausgelesen, die passende Spule wird vorgeschlagen
- **Ordner-Wächter** – neue Slicer-Dateien im Export-Ordner werden erkannt und zum Buchen angeboten
- **Mehrfarbige Drucke** – jede Farbe aus der Slicer-Datei wird mit ihren eigenen Gramm von der passenden Spule abgezogen
- **Direkt aus dem Slicer** – auch beim Drucken per WLAN/Cloud: Der Filament-Manager wird als Post-Processing-Skript eingetragen und bekommt so jeden Druck mit (siehe unten)
- **Nachwiegen** – Waagenwert minus Leerspule = echter Rest
- **Eingeschweißt / offen** – ungeöffnete Spulen markieren (auch mehrere auf einmal); für sie läuft keine Trocknungs-Uhr, sie werden erst vorgeschlagen, wenn keine offene passt, und beim ersten Buchen automatisch als geöffnet markiert
- **Trocknungs-Erinnerung** – PETG/TPU/Nylon/PC/ASA nach 30, Rest nach 90 Tagen (einstellbar)
- **Warnung beim Start** bei fast leeren Spulen oder fälligem Trocknen
- **Verlauf** mit Rückgängig, **Statistik** pro Monat und Material
- **Kostenrechner** mit Strom, Aufschlag für Fehldrucke und Stückzahl
- **Hell / Dunkel** mit druck.ente-Logo im Kopf und als Wasserzeichen in der Spulenliste
- **Home Assistant**: `sensor.filament_gesamt` und `sensor.filament_spule_<Nr>` (Gramm)

## Drucke direkt starten (Anycubic Kobra mit ACE Pro)

Geslicte Dateien (G-Code oder geslicte 3MF aus Anycubic Slicer Next) lassen sich direkt aus dem Programm an den Drucker schicken – bei Aufträgen „🖨 Drucken …“ oder unter Planen „🖨 Druck starten …“. Einmalig unter *Einstellungen → 3D-Drucker* auf **„Aus Anycubic Slicer übernehmen“** klicken (der Anycubic Slicer muss auf dem PC angemeldet sein). Die Druck-Funktion nutzt die Bibliothek [`anycubic-cloud-mcp`](https://pypi.org/project/anycubic-cloud-mcp/) (GPL-3.0); sie ist nicht von Anycubic.

## Handy & Cloud-Sync einrichten (einmalig, ca. 10 Minuten)

PC und Handy teilen sich die Daten über ein **kostenloses Supabase-Konto**. Nur du kannst deine Daten sehen.

1. **Konto anlegen:** auf [supabase.com](https://supabase.com) → *Start your project* → mit GitHub anmelden.
2. **Projekt erstellen:** *New project* → Name z. B. `filament`, beliebiges Datenbank-Passwort, Region **Frankfurt (eu-central-1)** → *Create*. Ca. 2 Minuten warten.
3. **Tabelle anlegen:** links *SQL Editor* → den Inhalt von [`supabase_setup.sql`](supabase_setup.sql) einfügen → *Run*.
   *Für Dateien an Aufträgen (Slicer-Dateien, 3MF):* genauso den Inhalt von [`supabase_dateien.sql`](supabase_dateien.sql) ausführen.
4. **Deinen Benutzer anlegen:** links *Authentication* → *Users* → *Add user* → *Create new user* → E-Mail + Passwort eingeben, **Auto Confirm User** anhaken → *Create*.
5. **Fremde aussperren (empfohlen):** *Authentication* → *Sign In / Providers* → **Allow new users to sign up** ausschalten → *Save*.
6. **Zugangsdaten kopieren:** *Project Settings* (Zahnrad) → *Data API* bzw. *API Keys*: die **Project URL** und den **anon public**- bzw. **publishable**-Key.
7. **PC-Programm:** *Einstellungen → Handy & Cloud-Sync* → URL, Key, E-Mail, Passwort eintragen → **Anmelden**. Deine Spulen werden hochgeladen.
8. **Handy:** im PC-Programm **Link kopieren**, an dich selbst schicken, am Handy öffnen, mit derselben E-Mail + Passwort anmelden → Browser-Menü → **Zum Startbildschirm hinzufügen**.

Ab dann synchronisieren PC und Handy automatisch (PC alle 30 s und nach jeder Änderung, Handy beim Öffnen und alle 20 s). Offline gebuchte Drucke werden nachgereicht – gleichzeitige Buchungen auf PC und Handy gehen nicht verloren, weil die Restmenge aus dem Verlauf berechnet wird.

## Jeden Druck automatisch erfassen (auch per WLAN)

1. Im Filament-Manager: **Einstellungen → Direkt aus dem Slicer → Befehl kopieren**
2. Im Slicer (Anycubic Slicer Next / OrcaSlicer): rechts **Prozess**, Ansicht auf **Erweitert/Experte**, Reiter **Sonstiges** → **Post-Processing-Skripte** → Befehl einfügen, Prozessprofil speichern
3. Ab jetzt landet jeder exportierte oder gesendete Druck im Ordner `Dokumente\Filament-Manager\Slicer-Eingang`, und der Filament-Manager fragt, auf welche Spule gebucht wird. Der G-Code selbst wird nicht verändert.

Wichtig: Die EXE danach nicht mehr verschieben (sonst stimmt der Pfad im Slicer nicht mehr).

## Daten

Alles wird in `Dokumente\Filament-Manager\filament_data.json` gespeichert – egal, wo die EXE liegt. Beim ersten Start einer neuen Version werden Daten, die noch neben der EXE liegen, automatisch dorthin übernommen.

## Ohne EXE starten

Python 3.8+ installieren („Add Python to PATH“ anhaken), dann `Filament-Manager starten.bat` doppelklicken.
