# Filament-Manager

<img src="assets/logo.png" width="160" alt="druck.ente">

Windows-Programm für 3D-Druck-Filament: Spulen-Lager, Verbrauch direkt aus Slicer-Dateien, Trocknungs-Erinnerung, Kostenrechner, Statistik und Sync nach Home Assistant.

## Download

**[Neueste Filament-Manager.exe herunterladen](../../releases/latest)** – einfach starten, Python wird nicht benötigt.

Die EXE wird bei jeder Änderung automatisch von GitHub gebaut (siehe Tab *Actions*).

> Windows zeigt beim ersten Start evtl. „Der Computer wurde durch Windows geschützt“, weil die EXE nicht signiert ist. Dann auf **Weitere Informationen → Trotzdem ausführen** klicken.

## Funktionen

- **Markenliste** mit über 50 Filament-Herstellern zum Auswählen (Tippen filtert die Liste), eigene Marken werden gemerkt
- **Merkt sich, was du oft benutzt** – neue Spulen werden mit deiner häufigsten Marke, Material, Preis, Leerspulengewicht und Lagerort vorbelegt; beim Markenwechsel passt sich der Preis an; Farbnamen bekommen automatisch ihre Farbe; Oft benutztes steht oben in den Listen
- **Druckzeit** bequem in Stunden und Minuten
- **Lager** mit Farbmuster, Restgramm, Füllstand, Lagerort, Suche und CSV-Export
- **Verbrauch buchen** – manuell oder aus `.gcode` / gesliced `.3mf` (Anycubic Slicer Next, OrcaSlicer, PrusaSlicer, Bambu Studio, Cura, Simplify3D): Gramm, Druckzeit, Material und Farbe werden ausgelesen, die passende Spule wird vorgeschlagen
- **Ordner-Wächter** – neue Slicer-Dateien im Export-Ordner werden erkannt und zum Buchen angeboten
- **Direkt aus dem Slicer** – auch beim Drucken per WLAN/Cloud: Der Filament-Manager wird als Post-Processing-Skript eingetragen und bekommt so jeden Druck mit (siehe unten)
- **Nachwiegen** – Waagenwert minus Leerspule = echter Rest
- **Eingeschweißt / offen** – ungeöffnete Spulen markieren (auch mehrere auf einmal); für sie läuft keine Trocknungs-Uhr, sie werden erst vorgeschlagen, wenn keine offene passt, und beim ersten Buchen automatisch als geöffnet markiert
- **Trocknungs-Erinnerung** – PETG/TPU/Nylon/PC/ASA nach 30, Rest nach 90 Tagen (einstellbar)
- **Warnung beim Start** bei fast leeren Spulen oder fälligem Trocknen
- **Verlauf** mit Rückgängig, **Statistik** pro Monat und Material
- **Kostenrechner** mit Strom, Aufschlag für Fehldrucke und Stückzahl
- **Hell / Dunkel** mit druck.ente-Logo im Kopf und als Wasserzeichen in der Spulenliste
- **Home Assistant**: `sensor.filament_gesamt` und `sensor.filament_spule_<Nr>` (Gramm)

## Jeden Druck automatisch erfassen (auch per WLAN)

1. Im Filament-Manager: **Einstellungen → Direkt aus dem Slicer → Befehl kopieren**
2. Im Slicer (Anycubic Slicer Next / OrcaSlicer): rechts **Prozess**, Ansicht auf **Erweitert/Experte**, Reiter **Sonstiges** → **Post-Processing-Skripte** → Befehl einfügen, Prozessprofil speichern
3. Ab jetzt landet jeder exportierte oder gesendete Druck im Ordner `Slicer-Eingang` neben dem Programm, und der Filament-Manager fragt, auf welche Spule gebucht wird. Der G-Code selbst wird nicht verändert.

Wichtig: Die EXE danach nicht mehr verschieben (sonst stimmt der Pfad im Slicer nicht mehr).

## Daten

Alles wird in `filament_data.json` neben dem Programm gespeichert. Beim Update einfach die EXE ersetzen – die Datei bleibt.

## Ohne EXE starten

Python 3.8+ installieren („Add Python to PATH“ anhaken), dann `Filament-Manager starten.bat` doppelklicken.
