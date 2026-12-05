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
Daten liegen in "filament_data.json" neben dem Programm.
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
import zipfile
from datetime import datetime, date
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog

APP_NAME = "Filament-Manager"
APP_VERSION = "3.0"
MATERIALS = ["PLA", "PLA+", "PLA Matte", "PLA Silk", "PLA High Speed", "PLA-CF", "PLA Holz", "PLA Glow", "PLA Marmor",
             "PETG", "PETG HF", "PETG-CF", "ABS", "ASA", "TPU", "TPU 95A", "PC", "Nylon", "PA-CF", "HIPS", "PVA", "PP",
             "Sonstiges"]
BRANDS = sorted({
    "3DJake", "3D-Fuel", "Amazon Basics", "Amolen", "Anycubic", "Atomic Filament", "Azurefilm", "Bambu Lab",
    "BASF Forward AM", "ColorFabb", "Creality", "Das Filament", "Devil Design", "Duramic", "Elegoo", "Eryone",
    "eSun", "Extrudr", "Fiberlogy", "Filamentive", "Fillamentum", "Flashforge", "Formfutura", "Geeetech", "Giantarm",
    "Hatchbox", "iSANMATE", "Inland", "Jayo", "Kexcelled", "Kingroon", "MatterHackers", "Overture", "Paramount 3D",
    "Polymaker", "Prusament", "Protopasta", "Qidi", "R3D", "Raise3D", "Recreus", "Snapmaker", "Sovol", "Spectrum",
    "Sunlu", "Tinmorry", "TreeD", "Ultimaker", "Voxelab", "Ziro", "Sonstige",
}, key=str.lower)
SENSITIVE = ("PETG", "TPU", "NYLON", "PA", "PC", "ASA")          # ziehen schnell Feuchtigkeit
DENSITY = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04, "ASA": 1.07, "TPU": 1.21, "PC": 1.20, "NYLON": 1.14, "PA": 1.14}
SLICER_EXT = (".gcode", ".gco", ".g", ".3mf")

DEFAULT_SETTINGS = {
    "theme": "Hell",
    "low_threshold_g": 150,
    "start_warning": True,
    "dry_days_sensitive": 30,
    "dry_days_normal": 90,
    "power_price_kwh": 0.35,
    "printer_watts": 120,
    "failure_markup_pct": 0,
    "watch_enabled": False,
    "watch_folder": "",
    "ha_url": "http://homeassistant.local:8123",
    "ha_token": "",
    "ha_auto_sync": False,
    "custom_brands": [],
    "sb_url": "", "sb_key": "", "sb_email": "", "sb_refresh": "", "sb_access": "", "sb_exp": 0, "sb_uid": "",
    "sync_enabled": False,
}

PALETTES = {
    "Hell": dict(bg="#f4f5f7", card="#ffffff", ink="#1d2128", muted="#6b7280", acc="#e4572e", acc2="#c94420",
                 field="#ffffff", head="#e9ebef", border="#cfd4dc", low="#fde8e4", warn="#b45309", btn="#e9ebef"),
    "Dunkel": dict(bg="#16181d", card="#20232a", ink="#e6e8eb", muted="#9aa1ab", acc="#ff6b3d", acc2="#e0552a",
                   field="#262a32", head="#2a2e37", border="#3a404b", low="#4a2620", warn="#f5b14c", btn="#2a2e37"),
}

PAGES_URL = "https://3dbananen24-max.github.io/filament-manager/"     # Handy-App (GitHub Pages)

ICON_PNG_B64 = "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"


# ----------------------------------------------------------------- Speicher
def app_dir():
    if getattr(sys, "frozen", False):          # als .exe gebaut
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DATA_FILE = os.path.join(app_dir(), "filament_data.json")


def asset(name):
    """Bilder liegen im Ordner 'assets' (in der EXE eingebettet)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


def load_image(name):
    try:
        return tk.PhotoImage(file=asset(name))
    except Exception:
        return None
INBOX = os.path.join(app_dir(), "Slicer-Eingang")          # hierhin legt der Slicer jeden Druck (Post-Processing)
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
    return {"v": 1, "spools": spools, "history": history, "deleted": deleted,
            "memory": copy.deepcopy(newer.get("memory", {})), "custom_brands": list(newer.get("custom_brands", [])),
            "extra_mtime": max(a.get("extra_mtime", 0), b.get("extra_mtime", 0)),
            "next_id": max(a.get("next_id", 1), b.get("next_id", 1), top_id + 1)}


def recompute_rest(spools, history):
    """Restmenge = Stand beim letzten Wiegen/Anlegen minus alle Drucke danach (so geht beim Sync nichts verloren)."""
    for s in spools:
        used = sum(h.get("grams", 0) for h in history
                   if h.get("spool_uid") == s.get("uid") and h.get("t", 0) > s.get("base_time", 0))
        s["remaining_g"] = max(s.get("base_g", 0) - used, 0)


class Store:
    def __init__(self, path):
        self.path = path
        self.spools, self.history, self.handled = [], [], []
        self.deleted, self.extra_mtime = {}, 0
        self.settings = dict(DEFAULT_SETTINGS)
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
                self.handled = d.get("handled_files", [])
                self.deleted = d.get("deleted", {})
                self.extra_mtime = d.get("extra_mtime", 0)
                self.settings.update(d.get("settings", {}))
                self.next_id = d.get("next_id", max([s["id"] for s in self.spools], default=0) + 1)
            except Exception as e:
                messagebox.showerror(APP_NAME, f"Daten konnten nicht geladen werden:\n{e}")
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
        if "memory" not in self.settings:          # Gedächtnis einmalig aus vorhandenen Spulen aufbauen
            self.settings["memory"] = {}
            for s in self.spools:
                remember(self, s)
        self.recompute()
        self.snapshot()

    # --- Änderungen erkennen (für den Sync)
    def _extra(self):
        return json.dumps([self.settings.get("memory", {}), self.settings.get("custom_brands", [])], sort_keys=True)

    def snapshot(self):
        self._snap = {r["uid"]: _rec_hash(r) for r in self.spools + self.history}
        self._snap_extra = self._extra()

    def stamp(self):
        t, seen = now_ms(), set()
        for r in self.spools + self.history:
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
            json.dump({"spools": self.spools, "history": self.history, "handled_files": self.handled[-500:],
                       "deleted": self.deleted, "extra_mtime": self.extra_mtime,
                       "settings": self.settings, "next_id": self.next_id}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    # --- Sync-Dokument
    def doc(self):
        return copy.deepcopy({"v": 1, "spools": self.spools, "history": self.history, "deleted": self.deleted,
                              "memory": self.settings.get("memory", {}),
                              "custom_brands": self.settings.get("custom_brands", []),
                              "extra_mtime": self.extra_mtime, "next_id": self.next_id})

    def apply_doc(self, d):
        self.spools, self.history = d["spools"], d["history"]
        self.deleted, self.extra_mtime = d.get("deleted", {}), d.get("extra_mtime", 0)
        self.settings["memory"] = d.get("memory", {})
        self.settings["custom_brands"] = d.get("custom_brands", [])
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
    limit = settings["dry_days_sensitive"] if is_sensitive(s.get("material")) else settings["dry_days_normal"]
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


def parse_slicer_file(path):
    r = {}
    if path.lower().endswith(".3mf"):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            gc = [n for n in names if n.lower().endswith(".gcode")]
            if gc:
                with z.open(gc[0]) as f:
                    r = parse_gcode_text(f.read().decode("utf-8", "ignore"))
            info = next((n for n in names if n.lower().endswith("slice_info.config")), None)
            if info:
                x = z.read(info).decode("utf-8", "ignore")
                m = re.search(r'key="weight"\s+value="([\d.]+)"', x)
                if m and float(m.group(1)) > 0:
                    r.setdefault("grams", float(m.group(1)))
                m = re.search(r'key="prediction"\s+value="(\d+)"', x)
                if m:
                    r.setdefault("hours", int(m.group(1)) / 3600)
                m = re.search(r'<filament[^>]*type="([^"]+)"', x)
                if m:
                    r.setdefault("material", m.group(1))
                m = re.search(r'<filament[^>]*color="(#[0-9A-Fa-f]{6})', x)
                if m:
                    r.setdefault("color", m.group(1))
            if not gc and not info:
                raise ValueError("Diese 3MF-Datei ist nicht gesliced (Projektdatei ohne Druckdaten).\n"
                                 "Bitte zuerst slicen und als G-Code bzw. „gesliced 3MF“ exportieren.")
    else:
        with open(path, "rb") as f:
            r = parse_gcode_text(read_head_tail(f))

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
                    "eingeschweisst": bool(s.get("sealed"))})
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
class Dialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.app = parent
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.configure(bg=parent.pal["bg"])
        dark_titlebar(self, parent.store.settings["theme"] == "Dunkel")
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
        self.e_dried = self.field("Zuletzt getrocknet (JJJJ-MM-TT)", s.get("dried", ""))
        self.e_note = self.field("Notiz", s.get("note", ""))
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
                       "dried": dried, "note": self.e_note.var.get().strip(), "sealed": self.sealed.get()}
        self.destroy()


class UseDialog(Dialog):
    """Verbrauch buchen – manuell oder aus einer Slicer-Datei."""

    def __init__(self, parent, spool, info=None, title="Verbrauch buchen"):
        super().__init__(parent, title)
        self.settings = parent.store.settings
        self.spools = [s for s in parent.store.spools if s.get("remaining_g", 0) > 0] or list(parent.store.spools)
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
        self.e_h = self.field("Druckzeit", widget=DurationEntry(self.body, 0, self.update_info))
        self.info = ttk.Label(self.body, text="", style="Muted.TLabel", justify="left")
        self.info.grid(row=self.row, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.row += 1
        self.e_g.var.trace_add("write", self.update_info)
        self.buttons("Buchen")
        self.e_name.focus_set()
        self.file_info = {}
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
        if suggest and self.spools:
            s = suggest_spool(self.spools, info, self.spool())
            if s in self.spools:
                self.cb.current(self.spools.index(s))
        parts = [info.get("slicer") or "Slicer-Datei"]
        if info.get("material"):
            parts.append(info["material"])
        self.src.config(text="  ✓ " + " · ".join(parts))
        if info.get("color"):
            self.src.config(text=self.src.cget("text") + f" · {info['color']}")
        self.update_info()

    def calc(self):
        g = num(self.e_g.var.get(), 0) or 0
        h = self.e_h.hours()
        s = self.spool()
        mat = g * price_per_g(s) if s else 0
        power = h * self.settings["printer_watts"] / 1000 * self.settings["power_price_kwh"]
        return g, h, mat, power

    def update_info(self, *_):
        s = self.spool()
        if not s:
            self.info.config(text="Keine Spule vorhanden – bitte zuerst eine anlegen.")
            return
        g, h, mat, power = self.calc()
        rest = s["remaining_g"] - g
        lines = [f"Material {fmt_eur(mat)} + Strom {fmt_eur(power)} = {fmt_eur(mat + power)}",
                 f"Danach Rest auf der Spule: {fmt_g(max(rest, 0))}" + ("   ⚠ reicht nicht!" if rest < 0 else "")]
        if s.get("sealed"):
            lines.append("Diese Spule ist noch eingeschweißt – sie wird beim Buchen als geöffnet markiert.")
        fm = (self.file_info.get("material") or "").upper().split()
        if fm and not s.get("material", "").upper().startswith(fm[0]):
            lines.append(f"⚠ Slicer sagt {self.file_info['material']}, Spule ist {s.get('material')}.")
        self.info.config(text="\n".join(lines))

    def ok(self):
        s = self.spool()
        g, h, mat, power = self.calc()
        if not s:
            return
        if g <= 0:
            messagebox.showwarning(APP_NAME, "Bitte den Verbrauch in Gramm eingeben.", parent=self)
            return
        self.result = {"spool": s, "name": self.e_name.var.get().strip() or "Druck", "grams": g, "hours": h,
                       "cost_material": round(mat, 4), "cost_power": round(power, 4),
                       "file": self.file_info.get("path", "")}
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


# ----------------------------------------------------------------- Hauptfenster
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("1200x720")
        self.minsize(900, 560)
        self.store = Store(DATA_FILE)
        self.swatches = {}
        self._mainq = queue.Queue()          # Ergebnisse aus Hintergrund-Threads → Oberfläche
        self.after(150, self._drain)
        self.set_icon()
        self.apply_theme(initial=True)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.build_stock()
        self.build_history()
        self.build_stats()
        self.build_calc()
        self.build_settings()
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.draw_stats())

        self.status = ttk.Label(self, text=f"Daten: {DATA_FILE}", style="Status.TLabel", anchor="w")
        self.status.pack(fill="x", padx=10, pady=6)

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
        base = ("Segoe UI", 10)
        st.configure(".", background=p["bg"], foreground=p["ink"], font=base, bordercolor=p["border"],
                     lightcolor=p["border"], darkcolor=p["border"], troughcolor=p["bg"],
                     fieldbackground=p["field"], insertcolor=p["ink"], selectbackground=p["acc"],
                     selectforeground="#ffffff")
        st.configure("TFrame", background=p["bg"])
        st.configure("Card.TFrame", background=p["card"])
        st.configure("TLabel", background=p["bg"], foreground=p["ink"])
        st.configure("TNotebook", background=p["bg"], borderwidth=0)
        st.configure("TNotebook.Tab", padding=(16, 8), font=("Segoe UI", 10, "bold"), background=p["head"], foreground=p["muted"])
        st.map("TNotebook.Tab", background=[("selected", p["card"])], foreground=[("selected", p["acc"])])
        st.configure("TButton", padding=(10, 6), width=-4, background=p["btn"], foreground=p["ink"])
        st.map("TButton", background=[("active", p["border"])])
        st.configure("Accent.TButton", background=p["acc"], foreground="#ffffff")
        st.map("Accent.TButton", background=[("active", p["acc2"])])
        st.configure("TEntry", fieldbackground=p["field"], foreground=p["ink"])
        st.configure("TCombobox", fieldbackground=p["field"], foreground=p["ink"], background=p["btn"], arrowcolor=p["ink"])
        st.map("TCombobox", fieldbackground=[("readonly", p["field"])], foreground=[("readonly", p["ink"])],
               selectbackground=[("readonly", p["field"])], selectforeground=[("readonly", p["ink"])])
        st.configure("TCheckbutton", background=p["bg"], foreground=p["ink"], indicatorbackground=p["field"])
        st.map("TCheckbutton", background=[("active", p["bg"])])
        st.configure("TScrollbar", background=p["btn"], arrowcolor=p["ink"])
        st.configure("Treeview", rowheight=28, font=base, fieldbackground=p["card"], background=p["card"], foreground=p["ink"])
        st.map("Treeview", background=[("selected", p["acc"])], foreground=[("selected", "#ffffff")])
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
        self.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        dark_titlebar(self, theme == "Dunkel")
        if not initial:
            for tv in (self.tv, self.htv):
                tv.tag_configure("low", background=p["low"])
                tv.tag_configure("empty", foreground=p["muted"])
                tv.tag_configure("dry", foreground=p["warn"])
            self.draw_stats()
            if hasattr(self, "settings_canvas"):
                self.settings_canvas.configure(bg=p["bg"])
            self.place_watermark()
            if hasattr(self, "s_brands"):
                self.s_brands.configure(bg=p["field"], fg=p["ink"], insertbackground=p["ink"])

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
        self.store.write()
        if st.get("sync_enabled"):
            if getattr(self, "_poll_job", None):
                self.after_cancel(self._poll_job)
            self._poll_job = self.after(30000, self.sync_now)

    def set_sync_status(self, text):
        if hasattr(self, "lbl_sync"):
            self.lbl_sync.config(text=text)
        self.set_status(text)

    def swatch(self, color):
        if color not in self.swatches:
            img = tk.PhotoImage(width=18, height=18)
            img.put("#555555", to=(0, 0, 18, 18))
            try:
                img.put(color, to=(1, 1, 17, 17))
            except tk.TclError:
                img.put("#888888", to=(1, 1, 17, 17))
            self.swatches[color] = img
        return self.swatches[color]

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
            tv.column(c, width=w, anchor="e" if c in right else "w", stretch=c in ("notiz", "druck"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        tv.tag_configure("low", background=self.pal["low"])
        tv.tag_configure("empty", foreground=self.pal["muted"])
        tv.tag_configure("dry", foreground=self.pal["warn"])
        tv.tag_configure("sealed", font=("Segoe UI", 10, "italic"))
        return tv

    # ---------- Tab: Lager
    def build_stock(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Lager")
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.img_logo = load_image("logo_klein.png")
        if self.img_logo:
            ttk.Label(top, image=self.img_logo).pack(side="left", padx=(0, 12))
        head_txt = ttk.Frame(top)
        head_txt.pack(side="left")
        self.lbl_summary = ttk.Label(head_txt, text="", style="H1.TLabel")
        self.lbl_summary.pack(anchor="w")
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self.refresh())
        ttk.Button(top, text="CSV-Export", command=self.export_csv).pack(side="right", padx=(10, 0))
        ttk.Entry(top, textvariable=self.search, width=22).pack(side="right")
        ttk.Label(top, text="Suchen:").pack(side="right", padx=6)
        self.lbl_sub = ttk.Label(head_txt, text="", style="Muted.TLabel")
        self.lbl_sub.pack(anchor="w")
        ttk.Frame(f, height=10).pack(fill="x")

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(0, 8))
        ttk.Button(btns, text="+ Neue Spule", style="Accent.TButton", command=self.add_spool).pack(side="left")
        ttk.Button(btns, text="Verbrauch", command=self.use_spool).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="Slicer-Datei …", command=self.use_from_file).pack(side="left", padx=6)
        ttk.Button(btns, text="Nachwiegen", command=self.weigh_spool).pack(side="left")
        ttk.Button(btns, text="Getrocknet", command=self.mark_dried).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="Eingeschweißt ⇄ offen", command=self.toggle_sealed).pack(side="left", padx=6)
        ttk.Button(btns, text="Bearbeiten", command=self.edit_spool).pack(side="left")
        ttk.Button(btns, text="Duplizieren", command=self.dup_spool).pack(side="left", padx=6)
        ttk.Button(btns, text="Löschen", command=self.del_spool).pack(side="left")

        cols = ("id", "farbe", "material", "hersteller", "ort", "rest", "fuellung", "trocken", "preis", "notiz")
        heads = ("#", "Farbe", "Material", "Hersteller", "Lagerort", "Rest", "Füllstand", "Trocken seit", "€/kg", "Notiz")
        widths = (40, 120, 85, 95, 105, 75, 190, 130, 60, 120)
        self.tv = self.make_tree(f, cols, heads, widths, right=("id", "rest", "preis"), tree=True)
        self.tv.configure(selectmode="extended")
        self.wm_imgs = {"Hell": load_image("wasserzeichen_hell.png"), "Dunkel": load_image("wasserzeichen_dunkel.png")}
        self.wm = tk.Label(self.tv.master, bd=0, highlightthickness=0, cursor="arrow")
        self.wm.bind("<Button-1>", lambda e: self.tv.selection_set(()))
        self.tv.bind("<Configure>", lambda e: self.after_idle(self.place_watermark), add="+")
        self.tv.bind("<Double-1>", lambda e: self.use_spool())
        self.sort_key, self.sort_rev = "id", False
        ttk.Label(f, text="Rot hinterlegt = fast leer · Orange Schrift = trocknen fällig · Kursiv = eingeschweißt · Doppelklick = Verbrauch buchen · Strg+Klick = mehrere wählen",
                  style="Muted.TLabel").pack(anchor="w", pady=(6, 0))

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
        free = self.tv.winfo_height() - 34 - rows * 28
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
            self.store.spools.append(r)
            remember(self.store, r)
            self.persist()
            self.set_status(f"Spule {spool_label(r)} angelegt.")

    def edit_spool(self):
        s = self.selected()
        if s:
            r = SpoolDialog(self, s).show()
            if r:
                if s.get("sealed") and not r["sealed"]:
                    r["opened"] = today()
                changed = any(s.get(k) != r.get(k) for k in ("brand", "material", "price", "location", "color_name", "color"))
                rest = r.pop("remaining_g")
                s.update(r)
                if abs(rest - s.get("remaining_g", 0)) > 0.05:
                    self.store.set_rest(s, rest)
                if changed:
                    remember(self.store, s)
                self.persist()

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
        sel = [self.store.get(int(i)) for i in self.tv.selection()]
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
                self.store.set_rest(s, r["remaining_g"])
                self.persist()
                self.set_status(f"{spool_label(s)}: Rest auf {fmt_g(s['remaining_g'])} gesetzt.")

    def export_csv(self):
        p = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="filament_lager.csv", filetypes=[("CSV", "*.csv")])
        if not p:
            return
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["ID", "Hersteller", "Material", "Farbe", "Lagerort", "Netto g", "Rest g", "Preis €", "Eingeschweißt", "Getrocknet", "Notiz"])
            for s in self.store.spools:
                w.writerow([s["id"], s.get("brand"), s.get("material"), s.get("color_name"), s.get("location", ""),
                            s["net_g"], round(s["remaining_g"]), str(s.get("price", 0)).replace(".", ","),
                            "ja" if s.get("sealed") else "nein", s.get("dried", ""), s.get("note", "")])
        self.set_status(f"Exportiert: {p}")

    # ---------- Start-Warnung
    def start_warning(self):
        st = self.store.settings
        if not st.get("start_warning"):
            return
        low = [s for s in self.store.spools if 0 < s["remaining_g"] < st["low_threshold_g"]]
        dry = [(s, dry_status(s, st)[0]) for s in self.store.spools if dry_status(s, st)[1]]
        if not low and not dry:
            return
        lines = []
        if low:
            lines.append("Fast leer:")
            lines += [f"   • {spool_label(s)} – nur noch {fmt_g(s['remaining_g'])}" for s in low[:8]]
        if dry:
            lines.append("\nTrocknen fällig:")
            lines += [f"   • {spool_label(s)} – seit {d} Tagen" for s, d in dry[:8]]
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
            self.book(r)
        self.finish_file(path)

    # ---------- Tab: Verlauf
    def build_history(self):
        f = ttk.Frame(self.nb, padding=12)
        self.nb.add(f, text="Verlauf")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        self.lbl_hist = ttk.Label(top, text="", style="H2.TLabel")
        self.lbl_hist.pack(side="left")
        ttk.Button(top, text="Eintrag rückgängig machen", command=self.undo_hist).pack(side="right")
        cols = ("datum", "druck", "spule", "gramm", "zeit", "kosten")
        heads = ("Datum", "Druck", "Spule", "Gramm", "Zeit", "Kosten")
        self.htv = self.make_tree(f, cols, heads, (130, 240, 260, 80, 100, 90), right=("gramm", "zeit", "kosten"))

    def undo_hist(self):
        sel = self.htv.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Bitte einen Eintrag auswählen.")
            return
        h = self.store.history[int(sel[0])]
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
        for i, k in enumerate(["Verbraucht", "Kosten", "Drucke", "Ø pro Druck"]):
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
        self.cv_month = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_month.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.cv_mat = tk.Canvas(charts, highlightthickness=0, bd=0)
        self.cv_mat.grid(row=0, column=1, sticky="nsew")
        for cv in (self.cv_month, self.cv_mat):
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
        tc = sum(h.get("cost_material", 0) + h.get("cost_power", 0) for h in self.store.history)
        n = len(self.store.history)
        self.kpis["Verbraucht"].config(text=f"{tg / 1000:.2f} kg".replace(".", ","))
        self.kpis["Kosten"].config(text=fmt_eur(tc))
        self.kpis["Drucke"].config(text=str(n))
        self.kpis["Ø pro Druck"].config(text=f"{fmt_g(tg / n)} · {fmt_eur(tc / n)}" if n else "–")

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
        row(7, "Aufschlag Fehldrucke (%)", "fail", f"{st['failure_markup_pct']:g}")
        row(8, "Stückzahl", "qty", "1")
        ttk.Button(form, text="Werte aus Slicer-Datei …", command=self.calc_from_file).grid(row=9, column=1, sticky="w", pady=(10, 0))

        card = ttk.Frame(f, style="Card.TFrame", padding=24)
        card.grid(row=0, column=1, sticky="nsew")
        ttk.Label(card, text="Kosten gesamt", style="CardText.TLabel").pack(anchor="w")
        self.c_total = ttk.Label(card, text="", style="Big.TLabel")
        self.c_total.pack(anchor="w", pady=(0, 12))
        grid = ttk.Frame(card, style="Card.TFrame")
        grid.pack(anchor="w")
        self.c_rows = {}
        for i, k in enumerate(["Material", "Strom", "Aufschlag", "Pro Stück", "Filament gesamt"]):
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
        each = mat + power + extra
        self.c_total.config(text=fmt_eur(each * qty))
        kwh = f"{v['h'] * v['w'] / 1000:.2f}".replace(".", ",")
        for k, t in [("Material", fmt_eur(mat)), ("Strom", f"{fmt_eur(power)}  ({kwh} kWh)"),
                     ("Aufschlag", fmt_eur(extra)), ("Pro Stück", fmt_eur(each)), ("Filament gesamt", fmt_g(v["g"] * qty))]:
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
            e = ttk.Entry(f, textvariable=v, width=width, show="•" if key == "ha_token" else "")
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
        check("Beim Start warnen (fast leer / trocknen fällig)", "start_warning")
        entry("Trocknen nach … Tagen (PETG, TPU, Nylon, PC, ASA)", "dry_days_sensitive")
        entry("Trocknen nach … Tagen (PLA, ABS & Rest)", "dry_days_normal")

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

        head("Slicer-Ordner überwachen")
        ttk.Label(f, text="Ordner").grid(row=r[0], column=0, sticky="w", pady=4)
        wf = ttk.Frame(f)
        wf.grid(row=r[0], column=1, sticky="w")
        self.s_vars["watch_folder"] = tk.StringVar(value=s.get("watch_folder", ""))
        ttk.Entry(wf, textvariable=self.s_vars["watch_folder"], width=44).pack(side="left")
        ttk.Button(wf, text="Wählen …", command=self.pick_folder).pack(side="left", padx=6)
        r[0] += 1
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
        os.makedirs(INBOX, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(INBOX)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", INBOX])
        except Exception as e:
            messagebox.showinfo(APP_NAME, f"Ordner: {INBOX}\n({e})")

    def pick_folder(self):
        d = filedialog.askdirectory(title="Slicer-Ausgabeordner wählen")
        if d:
            self.s_vars["watch_folder"].set(d)

    def save_settings(self):
        s = self.store.settings
        for k, v in self.s_vars.items():
            if isinstance(v, tk.BooleanVar):
                s[k] = v.get()
            elif k in ("ha_url", "ha_token", "watch_folder", "sb_url", "sb_key", "sb_email"):
                s[k] = v.get().strip()
            else:
                n = num(v.get())
                if n is not None:
                    s[k] = n
        s["custom_brands"] = [b.strip() for b in self.s_brands.get("1.0", "end").splitlines() if b.strip()]
        theme_changed = self.s_theme.get() != s.get("theme")
        s["theme"] = self.s_theme.get()
        self.store.save()
        if hasattr(self, "link_var"):
            self.link_var.set(handy_link(s))
        self.schedule_sync(500)
        if theme_changed:
            self.apply_theme()
        self.refresh()
        self.set_status("Einstellungen gespeichert." + (" Ordner-Wächter aktiv." if s["watch_enabled"] and s["watch_folder"] else ""))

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
            "fuellung": lambda s: s["remaining_g"] / (s["net_g"] or 1), "trocken": lambda s: -1 if s.get("sealed") else dry_status(s, st.settings)[0],
            "preis": price_per_g, "notiz": lambda s: s.get("note", "").lower(),
        }[self.sort_key]
        rows = sorted(st.spools, key=keyf, reverse=self.sort_rev)

        sel = self.tv.selection()
        self.tv.delete(*self.tv.get_children())
        for s in rows:
            hay = f"{spool_label(s)} {s.get('note', '')} {s.get('location', '')}".lower()
            if q and q not in hay:
                continue
            days, overdue = dry_status(s, st.settings)
            tags = ["empty"] if s["remaining_g"] <= 0 else ["low"] if s["remaining_g"] < low else []
            if overdue:
                tags.append("dry")
            if s.get("sealed"):
                tags.append("sealed")
                dry_txt = "eingeschweißt"
            else:
                dry_txt = ("⚠ " if overdue else "") + (f"{days} Tg." + ("" if s.get("dried") else " (offen)"))
            self.tv.insert("", "end", iid=str(s["id"]), tags=tags, image=self.swatch(s.get("color", "#888888")), values=(
                s["id"], s.get("color_name") or s.get("color", ""), s.get("material", ""), s.get("brand", ""),
                s.get("location", ""), fmt_g(s["remaining_g"]), bar(s["remaining_g"] / (s["net_g"] or 1)),
                dry_txt, f"{price_per_g(s) * 1000:.2f}".replace(".", ","), s.get("note", "")))
        self.after_idle(self.place_watermark)
        keep = [i for i in sel if self.tv.exists(i)]
        if keep:
            self.tv.selection_set(keep)

        total = sum(s["remaining_g"] for s in st.spools)
        value = sum(s["remaining_g"] * price_per_g(s) for s in st.spools)
        n_low = sum(1 for s in st.spools if 0 < s["remaining_g"] < low)
        n_dry = sum(1 for s in st.spools if dry_status(s, st.settings)[1])
        n_sealed = sum(1 for s in st.spools if s.get("sealed") and s["remaining_g"] > 0)
        self.lbl_summary.config(text=f"{fmt_g(total)} Filament auf Lager" if st.spools else "Noch keine Spulen")
        sub = f"{len(st.spools)} Spulen · Restwert {fmt_eur(value)}"
        if n_sealed:
            sub += f" · {n_sealed} eingeschweißt"
        if n_low:
            sub += f" · {n_low} fast leer"
        if n_dry:
            sub += f" · {n_dry}× trocknen fällig"
        if st.settings.get("watch_enabled") and st.settings.get("watch_folder"):
            sub += " · Ordner-Wächter an"
        self.lbl_sub.config(text=sub if st.spools else "Leg mit „+ Neue Spule“ deine erste Spule an.")

        self.htv.delete(*self.htv.get_children())
        for i, h in enumerate(st.history):
            cost = h.get("cost_material", 0) + h.get("cost_power", 0)
            self.htv.insert("", "end", iid=str(i), values=(
                h.get("date", ""), h.get("name", ""), h.get("spool", ""), fmt_g(h["grams"]),
                fmt_h(h["hours"]) if h.get("hours") else "", fmt_eur(cost)))
        tg = sum(h["grams"] for h in st.history)
        tc = sum(h.get("cost_material", 0) + h.get("cost_power", 0) for h in st.history)
        self.lbl_hist.config(text=f"{len(st.history)} Drucke · {fmt_g(tg)} verbraucht · {fmt_eur(tc)}")

        if hasattr(self, "s_brands") and self.focus_get() is not self.s_brands:
            want = "\n".join(st.settings.get("custom_brands", []))
            if self.s_brands.get("1.0", "end").strip() != want:
                self.s_brands.delete("1.0", "end")
                self.s_brands.insert("1.0", want)
        self._calc_spools = list(st.spools)
        self.c_spool["values"] = [spool_label(s) for s in self._calc_spools]
        self.draw_stats()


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
