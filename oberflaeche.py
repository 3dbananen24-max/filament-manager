"""Neue Oberfläche (ab 5.0): Menü links und Lager-Ansicht wie die Lager-Seite in Home Assistant.

Die Aktionen selbst (Buchen, Nachwiegen, Bearbeiten …) stecken weiter in filament_manager.App –
hier wird nur gezeichnet und angeklickt.
"""
import json
import threading
import tkinter as tk
import urllib.request
from tkinter import ttk

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:                      # ohne Pillow: gleiche Ansicht, nur mit eckigeren Kanten
    Image = None

FONT = "Segoe UI"
ACE = ["ACE 1", "ACE 2", "ACE 3", "ACE 4", "Halter"]
AMS = ["AMS 1", "AMS 2", "AMS 3", "AMS 4", "P1S Halter"]
HA_DRUCKER = "gamingzimmer_anycubic_kobra_4"
SORTEN = [("fach", "Nach Fach"), ("rest", "Wenig zuerst"), ("farbe", "Nach Farbe"), ("nr", "Nach Nummer")]

# Symbole fürs Menü: Linienzüge in einem Feld von 24 × 24
ICONS = {
    "Lager": ["3,10 12,3 21,10 21,21 3,21 3,10", "8,21 8,13 16,13 16,21"],
    "Planen": ["4,5 20,5 20,21 4,21 4,5", "4,10 20,10", "8,3 8,7", "16,3 16,7"],
    "Aufträge": ["6,3 18,3 18,21 6,21 6,3", "9,8 15,8", "9,12 15,12", "9,16 13,16"],
    "Modelle": ["12,3 20,7.5 20,16.5 12,21 4,16.5 4,7.5 12,3", "4,7.5 12,12 20,7.5", "12,12 12,21"],
    "Verlauf": ["12,3 18.4,5.6 21,12 18.4,18.4 12,21 5.6,18.4 3,12 5.6,5.6 12,3", "12,7 12,12 15.5,14"],
    "Statistik": ["5,20 5,11", "12,20 12,4", "19,20 19,14"],
    "Auswertung": ["4,17 9,11 13,14 20,5"],
    "Kostenrechner": ["6,3 18,3 18,21 6,21 6,3", "9,7 15,7", "9,12 10,12", "14,12 15,12", "9,16 10,16", "14,16 15,16"],
    "Einstellungen": ["4,7 20,7", "4,17 20,17", "15,4 15,10", "9,14 9,20"],
}


def rgb(h):
    h = (h or "").strip().lstrip("#")
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) >= 6 else (136, 136, 136)
    except ValueError:
        return (136, 136, 136)


def hexa(h):
    return "#%02x%02x%02x" % rgb(h)


def mix(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def balkenfarbe(h):
    """Schwarzes Filament wäre auf dunklem Grund unsichtbar."""
    return "#82877e" if sum(rgb(h)) < 120 else hexa(h)


class Maler:
    """Runde Flächen, Spulen und Symbole als geglättete Bilder, mit Zwischenspeicher."""

    def __init__(self):
        self.bilder = {}

    def _bild(self, key, w, h, fn):
        if key not in self.bilder:
            if len(self.bilder) > 1500:
                self.bilder.clear()
            s = 3
            im = Image.new("RGBA", (max(1, w) * s, max(1, h) * s), (0, 0, 0, 0))
            fn(ImageDraw.Draw(im), s)
            self.bilder[key] = ImageTk.PhotoImage(im.resize((max(1, w), max(1, h)), Image.LANCZOS))
        return self.bilder[key]

    def kasten(self, cv, x, y, w, h, r, fill, rand="", dick=1):
        x, y, w, h, r = (round(v) for v in (x, y, w, h, r))
        if w < 2 or h < 2:
            return
        if Image is None:
            cv.create_rectangle(x, y, x + w - 1, y + h - 1, fill=fill, outline=rand or fill, width=dick)
            return

        def fn(d, s):
            d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), min(r, h / 2, w / 2) * s, fill=rgb(fill) + (255,),
                                outline=(rgb(rand) + (255,)) if rand else None, width=dick * s if rand else 0)
        self.bild_an(cv, x, y, self._bild(("k", w, h, r, fill, rand, dick), w, h, fn))

    def bild_an(self, cv, x, y, img):
        cv.create_image(x, y, image=img, anchor="nw")
        getattr(cv, "halten", []).append(img)       # Bild festhalten, sonst räumt Python es weg

    def spule(self, cv, x, y, d, farbe, farbe2="", loch="#0b0c0f"):
        """Spule von oben: farbiger Ring mit Loch, d = Durchmesser."""
        x, y, d = round(x), round(y), round(d)
        if Image is None:
            cv.create_oval(x, y, x + d, y + d, fill=hexa(farbe), outline="#82877e")
            cv.create_oval(x + d * .32, y + d * .32, x + d * .68, y + d * .68, fill=loch, outline="")
            return

        def fn(dr, s):
            n = d * s - 1
            dr.ellipse((0, 0, n, n), fill=rgb("#82877e") + (255,))
            i = 1.5 * s
            dr.ellipse((i, i, n - i, n - i), fill=rgb(farbe) + (255,))
            if farbe2:
                dr.pieslice((i, i, n - i, n - i), -45, 135, fill=rgb(farbe2) + (255,))
            dr.ellipse((n * .33, n * .33, n * .67, n * .67), fill=rgb(loch) + (255,))
        self.bild_an(cv, x, y, self._bild(("s", d, farbe, farbe2, loch), d, d, fn))

    def punkt(self, cv, x, y, d, farbe, rand):
        self.kasten(cv, x, y, d, d, d / 2, hexa(farbe), rand, 1)

    def symbol(self, cv, name, x, y, g, farbe):
        zuege = [[tuple(float(v) for v in p.split(",")) for p in z.split()] for z in ICONS.get(name, [])]
        if Image is None:
            for z in zuege:
                cv.create_line(*[c for px, py in z for c in (x + px * g / 24, y + py * g / 24)], fill=farbe, width=2)
            return

        def fn(d, s):
            f = g * s / 24
            for z in zuege:
                d.line([(px * f, py * f) for px, py in z], fill=rgb(farbe) + (255,), width=round(2 * f), joint="curve")
                for px, py in z:
                    d.ellipse((px * f - f, py * f - f, px * f + f, py * f + f), fill=rgb(farbe) + (255,))
        self.bild_an(cv, round(x), round(y), self._bild(("i", name, g, farbe), g, g, fn))


class Knopf(tk.Canvas):
    """Runder Knopf. art: normal, haupt (Neongelb), rot, menue."""

    def __init__(self, parent, app, text, command, art="normal", grund="bg", symbol="", breite=0):
        self.app, self.text, self.command, self.art, self.grund, self.symbol = app, text, command, art, grund, symbol
        self.aktiv = self.drueber = False
        k = app.k
        self.schrift = (FONT, 11, "bold")
        w = breite or round(app.textbreite(text, self.schrift) + 34 * k)
        super().__init__(parent, width=w, height=round(42 * k), highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.halten = []
        for ev, fn in (("<Configure>", self.malen), ("<Enter>", self._rein), ("<Leave>", self._raus), ("<FocusIn>", self.malen),
                       ("<FocusOut>", self.malen), ("<ButtonRelease-1>", self._los), ("<Return>", self._taste), ("<space>", self._taste)):
            self.bind(ev, fn)

    def _rein(self, e):
        self.drueber = True
        self.malen()

    def _raus(self, e):
        self.drueber = False
        self.malen()

    def _los(self, e):
        if 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.command()

    def _taste(self, e):
        self.command()
        return "break"

    def malen(self, e=None):
        if not self.winfo_exists():
            return
        p, m, k = self.app.pal, self.app.maler, self.app.k
        w, h = self.winfo_width(), self.winfo_height()
        self.configure(bg=p[self.grund])
        self.delete("all")
        self.halten.clear()
        voll = self.art == "haupt" or self.aktiv
        ink = p.get("on_acc", "#ffffff") if voll else "#ff8084" if self.art == "rot" else p["ink"]
        if voll:
            m.kasten(self, 0, 0, w, h, 10 * k, p["acc2"] if self.drueber else p["acc"])
        elif self.art == "menue":
            if self.drueber:
                m.kasten(self, 0, 0, w, h, 10 * k, p["btn"])
        else:
            rand = p["acc"] if self.drueber else "#ff5a5f" if self.art == "rot" else mix(p["border"], p["ink"], .25)
            m.kasten(self, 0, 0, w, h, 10 * k, p["card"], rand)
        if self.focus_get() is self:
            m.kasten(self, 4, h - 5, w - 8, 3, 1, ink)
        if self.symbol:
            m.symbol(self, self.symbol, 13 * k, h / 2 - 11 * k, round(22 * k), ink)
            self.create_text(46 * k, h / 2, text=self.text, anchor="w", fill=ink, font=self.schrift)
        else:
            self.create_text(w / 2, h / 2, text=self.text, fill=ink, font=self.schrift)


class Menue(tk.Frame):
    """Bereiche links. Das alte Regal ist jetzt Teil vom Lager und steht deshalb nicht extra drin."""

    def __init__(self, app):
        super().__init__(app, width=round(228 * app.k), bg=app.pal["field"])
        self.app = app
        self.pack_propagate(False)
        self.titel = tk.Label(self, text="Filament-Manager", font=(FONT, 14, "bold"), anchor="w")
        self.titel.pack(fill="x", padx=round(20 * app.k), pady=(round(20 * app.k), round(14 * app.k)))
        self.knoepfe = {}

    def fuellen(self):
        nb = self.app.nb
        for tab in nb.tabs():
            name = nb.tab(tab, "text")
            if name == "Regal":
                continue
            b = Knopf(self, self.app, name, lambda t=tab: nb.select(t), "menue", "field", name)
            b.pack(fill="x", padx=round(12 * self.app.k), pady=2)
            self.knoepfe[tab] = b
        nb.bind("<<NotebookTabChanged>>", lambda e: self.zeigen(), add="+")
        self.zeigen()

    def zeigen(self):
        p, wahl = self.app.pal, self.app.nb.select()
        self.configure(bg=p["field"])
        self.titel.configure(bg=p["field"], fg=p["ink"])
        for tab, b in self.knoepfe.items():
            b.aktiv = tab == wahl
            b.malen()


class Lager(tk.Frame):
    """Kopf und Suche oben, darunter eine scrollbare Zeichenfläche, rechts die gewählte Spule oder das Fach."""

    def __init__(self, app, parent, fm):
        super().__init__(parent)
        self.app, self.fm = app, fm              # fm = Modul filament_manager (Hilfsfunktionen)
        self.mat = self.farbe = self.fach = ""
        self.sort = "fach"
        self.nach = "material"
        self.uid = None                          # gewählte Spule
        self.check = None                        # Regal-Check: {"i", "uids", "weg"}
        self.live = {}
        self._job = None
        self._ha_laeuft = False
        k = app.k
        self.kopf = tk.Frame(self)
        self.kopf.pack(fill="x", padx=round(20 * k), pady=(round(16 * k), round(10 * k)))
        self.logo = tk.Label(self.kopf, bd=0)
        self.logo.pack(side="left", padx=(0, round(14 * k)))
        t = self.txt = tk.Frame(self.kopf)
        t.pack(side="left")
        self.h1 = tk.Label(t, text="Filament-Lager", font=(FONT, 22, "bold"), anchor="w")
        self.h1.pack(anchor="w")
        self.sub = tk.Label(t, font=(FONT, 11), anchor="w")
        self.sub.pack(anchor="w")
        Knopf(self.kopf, app, "+ Neue Spule", app.add_spool, "haupt").pack(side="right")
        Knopf(self.kopf, app, "Mehr …", self.mehr).pack(side="right", padx=round(8 * k))
        Knopf(self.kopf, app, "Regal-Check", self.check_start).pack(side="right")
        Knopf(self.kopf, app, "Slicer-Datei …", app.use_from_file).pack(side="right", padx=round(8 * k))

        self.rahmen = tk.Frame(self, padx=2, pady=2)
        self.rahmen.pack(fill="x", padx=round(20 * k), pady=(0, round(12 * k)))
        self.innen = tk.Frame(self.rahmen)
        self.innen.pack(fill="x")
        self.lupe = tk.Label(self.innen, text="Suchen:", font=(FONT, 12))
        self.lupe.pack(side="left", padx=(round(14 * k), round(8 * k)))
        self.feld = tk.Entry(self.innen, textvariable=app.search, bd=0, highlightthickness=0, font=(FONT, 13))
        self.feld.pack(side="left", fill="x", expand=True, ipady=round(9 * k), padx=(0, round(12 * k)))
        self.feld.bind("<Escape>", lambda e: self.alles())

        self.mitte = tk.Frame(self)
        self.mitte.pack(fill="both", expand=True)
        self.seite = tk.Frame(self.mitte, width=round(330 * k))
        self.seite.pack_propagate(False)
        self.sb = ttk.Scrollbar(self.mitte, orient="vertical")
        self.sb.pack(side="right", fill="y")
        self.cv = tk.Canvas(self.mitte, highlightthickness=0, bd=0, yscrollcommand=self.sb.set)
        self.cv.halten = []
        self.cv.pack(side="left", fill="both", expand=True)
        self.sb.configure(command=self.cv.yview)
        self.cv.bind("<Configure>", lambda e: self.neu())
        self.cv.bind("<Button-1>", self.klick)
        self.cv.bind("<Double-1>", self.doppelt)
        self.cv.bind("<Button-3>", self.rechts)
        self.cv.bind("<Motion>", lambda e: self.cv.configure(cursor="hand2" if self.treffer(e) else ""))
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            app.bind_all(ev, self.rad, add="+")
        self.felder = []                         # [(x0, y0, x1, y1, was, wert)]
        self.farben()
        self.after(1500, self.ha_holen)

    # ---------- Daten
    def alle(self):
        return [s for s in self.app.store.spools if not s.get("ordered")]

    def gewaehlt(self):
        return self.app.store.by_uid(self.uid) if self.uid else None

    def passt(self, s):
        if (self.mat and s.get("material") != self.mat) or (self.farbe and hexa(s.get("color")) != self.farbe) or \
                (self.fach and s.get("fach", "") != self.fach):
            return False
        heu = f"{self.fm.spool_label(s)} {s['id']} {s.get('fach', '')} {s.get('location', '')} {s.get('note', '')} {s.get('ean', '')}".lower()
        return all(w in heu for w in self.app.search.get().lower().split())

    def gefiltert(self):
        return bool(self.mat or self.farbe or self.fach or self.app.search.get().strip())

    def platz(self, f):
        return f"Fach {f}" if f in self.fm.FAECHER else f or "ohne Fach"

    def rang(self, s):
        f = s.get("fach", "")
        return (0, self.fm.FAECHER.index(f)) if f in self.fm.FAECHER else \
            (1, self.fm.PRINTER_SLOTS.index(f)) if f in self.fm.PRINTER_SLOTS else (2, 0)

    # ---------- Laufender Druck aus Home Assistant (nur wenn unter Einstellungen Adresse und Token stehen)
    def ha_holen(self):
        st = self.app.store.settings
        url, token = st.get("ha_url", "").rstrip("/"), st.get("ha_token", "").strip()
        if url and token and not self._ha_laeuft:
            self._ha_laeuft = True
            d = st.get("ha_printer") or HA_DRUCKER
            namen = {"job": f"sensor.{d}_job_state", "p": f"sensor.{d}_job_progress", "rest": f"sensor.{d}_job_time_remaining",
                     "name": f"sensor.{d}_job_name", "ace": f"sensor.{d}_ace_spools", "feucht": f"sensor.{d}_ace_humidity",
                     "trocknet": f"binary_sensor.{d}_drying_active", "monat": f"sensor.{d}_filament_verbrauch_monat"}

            def run():
                out = {}
                try:
                    for k, e in namen.items():
                        try:
                            req = urllib.request.Request(f"{url}/api/states/{e}", headers={"Authorization": f"Bearer {token}"})
                            with urllib.request.urlopen(req, timeout=6) as r:
                                out[k] = json.loads(r.read().decode("utf-8"))
                        except urllib.error.HTTPError as err:
                            if err.code != 404:
                                raise
                except Exception:
                    out = {}                     # nicht erreichbar → lieber nichts zeigen als alte Werte
                self.app.call_main(self.ha_fertig, out)
            threading.Thread(target=run, daemon=True).start()
        self.after(20000, self.ha_holen)

    def ha_fertig(self, out):
        self._ha_laeuft = False
        if out != self.live:
            self.live = out
            self.neu()

    def zahl(self, k):
        try:
            return float(self.live[k]["state"])
        except (KeyError, ValueError, TypeError):
            return None

    def druck(self):
        """Laufender Druck als dict oder None – aus Home Assistant, sonst aus dem Programm selbst."""
        lage = {"printing": "Druckt gerade", "paused": "Pausiert", "preheating": "Heizt auf",
                "leveling": "Vermisst das Bett"}.get((self.live.get("job") or {}).get("state"))
        if lage:
            att = (self.live.get("name") or {}).get("attributes") or {}
            name = (self.live.get("name") or {}).get("state", "")
            name = self.fm.re.sub(r"(_plate.*|\.gcode.*|\.3mf)$", "", self.fm.re.sub(r"^\d{4}-\d{4}-", "", name))
            slot = ((self.live.get("ace") or {}).get("attributes") or {}).get("loaded_slot")
            g = (att.get("print_supplies_usage") or 0) * 0.00240528 * 1.27        # mm Filament (1,75 mm, PETG) → Gramm
            m = self.zahl("rest")
            text = (f"noch {self.fm.fmt_h(m / 60)}" if m else "") + (f", {g:.0f} g verbraucht" if g >= 1 else "")
            return dict(lage=lage, p=self.zahl("p") or 0, name=name, text=text.strip(", "),
                        slot=f"ACE {slot + 1}" if isinstance(slot, int) and slot >= 0 else "Halter")
        h, p = self.app.duck.live_print() if hasattr(self.app, "duck") else (None, 0)
        if h and p < 1:
            s = self.app.store.by_uid(h.get("spool_uid")) or {}
            return dict(lage="Druckt gerade", p=p * 100, name=h.get("name", ""), text=f"{self.fm.fmt_g(h.get('grams', 0))} gebucht",
                        slot=s.get("fach", ""))
        return None

    # ---------- Eingaben
    def rad(self, e):
        if not self.winfo_viewable() or not self.winfo_exists():
            return
        w = self.winfo_containing(e.x_root, e.y_root)
        if w is self.cv:
            self.cv.yview_scroll(-1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1, "units")

    def treffer(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        for x0, y0, x1, y1, was, wert in reversed(self.felder):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return was, wert
        return None

    def klick(self, e):
        self.cv.focus_set()
        t = self.treffer(e)
        if not t:
            return
        was, v = t
        if was == "spule":
            self.uid = v
            self.app.rg_sel = None
            self.seite_zeigen()
        elif was == "fach":
            self.uid = None
            self.fach = "" if self.fach == v else v
            self.app.rg_sel = self.fach or None
            self.seite_zeigen()
        elif was == "mat":
            self.mat = v
        elif was == "farbe":
            self.farbe = "" if self.farbe == v else v
        elif was == "alles":
            return self.alles()
        elif was == "sort":
            m = tk.Menu(self, tearoff=0)
            for k, n in SORTEN:
                m.add_command(label=n, command=lambda k=k: self.setze("sort", k))
            m.tk_popup(e.x_root, e.y_root)
            return
        elif was == "nach":
            self.nach = v
        elif was in ("ja", "nein", "ende"):
            c = self.check
            if was == "ende":
                self.check = None
            elif c:
                if was == "nein":
                    c["weg"].append(c["uids"][c["i"]])
                c["i"] += 1
        self.neu()

    def setze(self, k, v):
        setattr(self, k, v)
        self.neu()

    def doppelt(self, e):
        t = self.treffer(e)
        if t and t[0] == "spule":
            self.uid = t[1]
            self.app.use_spool()

    def rechts(self, e):
        t = self.treffer(e)
        if t and t[0] == "spule":
            self.uid = t[1]
            self.seite_zeigen()
            self.neu()
            self.app.spool_menu(e.x_root, e.y_root)

    def alles(self):
        self.mat = self.farbe = self.fach = ""
        self.app.rg_sel = None
        self.app.search.set("")
        if not self.uid:
            self.seite_zeigen()
        self.neu()

    def zeige_fach(self, s):
        """„Im Regal zeigen“: Fach der Spule hervorheben."""
        self.mat = self.farbe = ""
        self.app.search.set("")
        self.fach, self.uid = s.get("fach", ""), s["uid"]
        self.seite_zeigen()
        self.neu()

    def mehr(self):
        a, m = self.app, tk.Menu(self, tearoff=0)
        m.add_command(label="Als Liste anzeigen (mehrere auswählen)", command=lambda: a.lager_liste(True))
        m.add_separator()
        m.add_command(label="QR-Etiketten", command=lambda: a.qr_labels())
        m.add_command(label="Fehlende Etiketten", command=a.qr_missing)
        m.add_command(label="Musterplättchen", command=a.make_swatches)
        if a.advent_zeit():
            m.add_command(label="🎄 Adventskalender", command=a.advent_dialog)
        m.add_separator()
        m.add_command(label="Import (CSV)", command=a.import_csv)
        m.add_command(label="CSV-Export", command=a.export_csv)
        m.tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    def check_start(self):
        l = sorted([s for s in self.alle() if s.get("remaining_g", 0) > 0], key=lambda s: (self.rang(s), s["id"]))
        self.check = None if self.check or not l else {"i": 0, "uids": [s["uid"] for s in l], "weg": []}
        self.cv.yview_moveto(0)
        self.neu()

    # ---------- Rechte Seite
    def seite_zeigen(self):
        a, p, k, fm = self.app, self.app.pal, self.app.k, self.fm
        for w in self.seite.winfo_children():
            w.destroy()
        s = self.gewaehlt()
        if not s and not self.fach:
            self.uid = None
            self.seite.pack_forget()
            return
        if not self.seite.winfo_manager():
            self.seite.pack(side="right", fill="y", before=self.sb)
        bg = p["field"]
        self.seite.configure(bg=bg)
        innen = tk.Frame(self.seite, bg=bg)
        innen.pack(fill="both", expand=True, padx=round(18 * k), pady=round(14 * k))
        oben = tk.Frame(innen, bg=bg)
        oben.pack(fill="x")
        Knopf(oben, a, "✕", self.zu, grund="field", breite=round(42 * k)).pack(side="right", anchor="n")

        def titel(t):
            tk.Label(oben, text=t, bg=bg, fg=p["ink"], font=(FONT, 16, "bold"), justify="left", anchor="w",
                     wraplength=round(235 * k)).pack(side="left", fill="x")

        def zwei(paare):
            g = tk.Frame(innen, bg=bg)
            g.pack(fill="x", pady=(round(8 * k), 0))
            for i in (0, 1):
                g.columnconfigure(i, weight=1, uniform="k")
            for i, (t, fn, art) in enumerate(paare):
                Knopf(g, a, t, fn, art, "field", breite=10).grid(row=i // 2, column=i % 2, sticky="ew", padx=(0, 4) if i % 2 == 0 else (4, 0), pady=3)

        if s:
            titel(f"{s.get('material', '')} {s.get('color_name', '')}".strip() or fm.spool_label(s))
            d = round(130 * k)
            c = tk.Canvas(innen, height=d + 10, width=10, bg=bg, highlightthickness=0, bd=0)
            c.halten = []
            c.pack(fill="x", pady=(round(12 * k), round(6 * k)))
            c.bind("<Configure>", lambda e: (c.delete("all"), a.maler.spule(c, e.width / 2 - d / 2, 4, d, s.get("color"), s.get("color2", ""), bg)))
            tk.Label(innen, text=fm.fmt_g(s["remaining_g"]), bg=bg, fg=p["acc"], font=(FONT, 26, "bold")).pack()
            Knopf(innen, a, "Verbrauch buchen", a.use_spool, "haupt", "field").pack(fill="x", pady=(round(10 * k), 0))
            zwei([("Nachwiegen", a.weigh_spool, "normal"), ("Getrocknet", a.mark_dried, "normal"),
                  ("Geöffnet" if s.get("sealed") else "Eingeschweißt", a.toggle_sealed, "normal"), ("Bearbeiten", a.edit_spool, "normal"),
                  ("Duplizieren", a.dup_spool, "normal"), ("Löschen", a.del_spool, "rot"),
                  ("Mehr …", lambda: a.spool_menu(self.winfo_pointerx(), self.winfo_pointery()), "normal")])
            tage, faellig = fm.dry_status(s, a.store.settings)
            zeilen = [("Hersteller", s.get("brand", "")), ("Nummer", s["id"]), ("Platz", self.platz(s.get("fach", ""))),
                      ("Lagerort", s.get("location", "")),
                      ("Trocken", "eingeschweißt" if s.get("sealed") else f"seit {tage} Tagen" + (", fällig" if faellig else "")),
                      ("Düse / Bett", f"{s['temp_nozzle']:g} / {s.get('temp_bed') or 0:g} °C" if s.get("temp_nozzle") else ""),
                      ("Preis", f"{fm.fmt_eur(fm.price_per_g(s) * 1000)} pro kg" if s.get("price") else ""),
                      ("Bewertung", fm.stars(s.get("rating"))), ("Notiz", s.get("note", ""))]
        else:
            drin = fm.fach_spools(a.store.spools, self.fach)
            titel(fm.slot_title(self.fach))
            drucker, aus = fm.is_printer_slot(self.fach), self.fach in a.store.settings.get("fach_off", [])
            cap = int(a.store.settings.get("fach_capacity", 6))
            tk.Label(innen, text="Nicht als Lager genutzt." if aus else ("Belegt" if drin else "Frei") if drucker else f"{len(drin)} von {cap} Plätzen belegt",
                     bg=bg, fg=p["muted"], font=(FONT, 11), anchor="w").pack(fill="x", pady=round(8 * k))
            if not aus:
                Knopf(innen, a, "Spule hierher legen …", a.regal_move, "haupt", "field").pack(fill="x")
            if not drucker or drin:
                Knopf(innen, a, "Zurück ins Regal" if drucker else "Fach wieder nutzen" if aus else "Fach abschalten",
                      a.regal_toggle, grund="field").pack(fill="x", pady=round(8 * k))
            zeilen = [(self.app.fm_kurz(x), fm.fmt_g(x["remaining_g"])) for x in drin]
        dl = tk.Frame(innen, bg=bg)
        dl.pack(fill="x", pady=(round(12 * k), 0))
        dl.columnconfigure(1, weight=1)
        for i, (n, v) in enumerate([z for z in zeilen if str(z[1])]):
            tk.Label(dl, text=n, bg=bg, fg=p["muted"], font=(FONT, 11), anchor="w").grid(row=i, column=0, sticky="nw", pady=1)
            tk.Label(dl, text=v, bg=bg, fg=p["ink"], font=(FONT, 11, "bold"), anchor="e", justify="right",
                     wraplength=round(185 * k)).grid(row=i, column=1, sticky="e", pady=1)

    def zu(self):
        self.uid, self.fach, self.app.rg_sel = None, "", None
        self.seite_zeigen()
        self.neu()

    # ---------- Zeichnen
    def farben(self):
        p = self.app.pal
        for w in (self, self.kopf, self.logo, self.txt, self.h1, self.sub, self.mitte, self.cv):
            w.configure(bg=p["bg"])
        self.h1.configure(fg=p["ink"])
        self.sub.configure(fg=p["muted"])
        self.logo.configure(image=self.app.theme_logo() or "")
        self.rahmen.configure(bg=p["acc"])
        for w in (self.innen, self.lupe, self.feld):
            w.configure(bg=p["card"])
        self.lupe.configure(fg=p["muted"])
        self.feld.configure(fg=p["ink"], insertbackground=p["ink"])
        for w in self.kopf.winfo_children():
            if isinstance(w, Knopf):
                w.malen()
        self.seite_zeigen()
        self.neu()

    def aktualisieren(self):
        """Nach jeder Änderung an den Daten."""
        self.sub.configure(text=self.app.lbl_sub.cget("text"))
        self.h1.configure(text=self.app.lbl_summary.cget("text"))
        self.seite_zeigen()
        self.neu()

    def neu(self):
        if self._job is None:
            self._job = self.after_idle(self.malen)

    def malen(self):
        self._job = None
        cv, p, k, fm, m = self.cv, self.app.pal, self.app.k, self.fm, self.app.maler
        B = cv.winfo_width()
        if B < 200:
            return
        cv.delete("all")
        cv.halten.clear()
        self.felder = []
        st = self.app.store.settings
        alle, low, aus = self.alle(), st["low_threshold_g"], set(st.get("fach_off", []))
        R = round(20 * k)
        W = B - 2 * R
        lk = round(10 * k)
        an = mix(p["card"], p["acc"], .16)
        on = p.get("on_acc", "#ffffff")

        def txt(x, y, t, groesse=11, fett=False, farbe=None, anker="nw", breite=0):
            f = (FONT, groesse, "bold") if fett else (FONT, groesse)
            if breite:
                t = self.app.kuerzen(t, f, breite)
            return cv.create_text(x, y, text=t, font=f, fill=farbe or p["ink"], anchor=anker)

        def knopf(x, y, t, was, wert="", haupt=False, h=40):
            w = round(self.app.textbreite(t, (FONT, 11, "bold")) + 28 * k)
            h = round(h * k)
            m.kasten(cv, x, y, w, h, 9 * k, p["acc"] if haupt else p["card"], "" if haupt else mix(p["border"], p["ink"], .25))
            txt(x + w / 2, y + h / 2, t, 11, True, on if haupt else None, "center")
            self.felder.append((x, y, x + w, y + h, was, wert))
            return w

        def balken(x, y, w, h, anteil, farbe):
            m.kasten(cv, x, y, w, h, h / 2, p["border"])
            if anteil > 0:
                m.kasten(cv, x, y, max(h, w * min(1, anteil)), h, h / 2, farbe)

        y = 4
        # Filter: Material und Farben
        x = R
        mats = sorted({s.get("material", "") for s in alle if s.get("material")})
        for t in [""] + mats:
            n = sum(1 for s in alle if not t or s.get("material") == t)
            text = f"{t or 'Alle'} {n}"
            w = self.app.textbreite(text, (FONT, 11, "bold")) + 28 * k
            if x + w > R + W and x > R:
                x, y = R, y + 48 * k
            x += knopf(x, y, text, "mat", t, self.mat == t) + 8 * k
        gesehen = []
        for s in alle:
            c = hexa(s.get("color"))
            if c in gesehen:
                continue
            gesehen.append(c)
            if x + 40 * k > R + W:
                x, y = R, y + 48 * k
            if self.farbe == c:
                m.kasten(cv, x, y, 40 * k, 40 * k, 20 * k, p["acc"])
                m.punkt(cv, x + 3 * k, y + 3 * k, 34 * k, p["bg"], "")
            m.punkt(cv, x + 6 * k, y + 6 * k, 28 * k, c, "#82877e")
            self.felder.append((x, y, x + 40 * k, y + 40 * k, "farbe", c))
            x += 46 * k
        y += 56 * k

        # Regal-Check
        if self.check:
            c = self.check
            h = round(118 * k)
            m.kasten(cv, R, y, W, h, 14 * k, p["card"], p["acc"], 2)
            while c["i"] < len(c["uids"]) and not self.app.store.by_uid(c["uids"][c["i"]]):
                c["i"] += 1
            ix, iy = R + 16 * k, y + 12 * k
            if c["i"] < len(c["uids"]):
                s = self.app.store.by_uid(c["uids"][c["i"]])
                txt(ix, iy, f"Regal-Check, {c['i'] + 1} von {len(c['uids'])}", 12, True, p["acc"])
                m.spule(cv, ix, iy + 36 * k, 48 * k, s.get("color"), s.get("color2", ""), p["card"])
                txt(ix + 62 * k, iy + 36 * k, self.platz(s.get("fach", "")), 14, True)
                txt(ix + 62 * k, iy + 64 * k, f"{self.app.fm_kurz(s)}, {fm.fmt_g(s['remaining_g'])}", 11, farbe=p["muted"], breite=W - 420 * k)
                bx = R + W - 16 * k - self.app.textbreite("Stimmt" + "Fehlt" + "Beenden", (FONT, 11, "bold")) - 3 * 28 * k - 16 * k
                for t, was, haupt in (("Stimmt", "ja", True), ("Fehlt", "nein", False), ("Beenden", "ende", False)):
                    bx += knopf(bx, iy + 42 * k, t, was, "", haupt) + 8 * k
            else:
                weg = [s for s in (self.app.store.by_uid(u) for u in c["weg"]) if s]
                txt(ix, iy, "Regal-Check fertig", 14, True, p["acc"])
                txt(ix, iy + 32 * k, "Diese Spulen fehlen: " + ", ".join(f"{self.app.fm_kurz(s)} (Nr. {s['id']})" for s in weg) if weg else "Alles stimmt.",
                    11, breite=W - 32 * k)
                knopf(ix, iy + 58 * k, "Schließen", "ende", "", True, 36)
            y += h + 14 * k

        # Laufender Druck und Monat
        dr = self.druck()
        if dr:
            h = round(104 * k)
            m.kasten(cv, R, y, W, h, 14 * k, p["card"], p["acc"])
            txt(R + 16 * k, y + 10 * k, dr["lage"], 13, True, p["acc"])
            txt(R + W - 16 * k, y + 10 * k, f"{dr['p']:.0f} %", 13, True, p["acc"], "ne")
            balken(R + 16 * k, y + 40 * k, W - 32 * k, round(9 * k), dr["p"] / 100, p["acc"])
            txt(R + 16 * k, y + 54 * k, dr["name"], 12, True, breite=W - 32 * k)
            txt(R + 16 * k, y + 77 * k, dr["text"], 10, farbe=p["muted"])
            y += h + 14 * k

        # Drucker
        feucht = self.zahl("feucht")
        for name, plaetze in (("Kobra 4 (ACE)", ACE), ("Bambu Lab P1S", AMS)):
            txt(R, y + 6 * k, name, 14, True)
            if plaetze is ACE and feucht is not None:
                tr = (self.live.get("trocknet") or {}).get("state") == "on"
                txt(R + W, y + 9 * k, f"{feucht:.0f} % feucht" + (", trocknet" if tr else ", bitte trocknen" if feucht > 50 else ""), 11, True,
                    p["warn"] if feucht > 50 else p["acc"], "ne")
            y += 40 * k
            n = 5 if W > 760 * k else 3
            sw = (W - lk * (n - 1)) / n
            sh = round((104 if plaetze is ACE else 82) * k)
            for i, f in enumerate(plaetze):
                sx, sy = R + (i % n) * (sw + lk), y + (i // n) * (sh + lk)
                drin = fm.fach_spools(alle, f)
                s = drin[0] if drin else None
                laeuft = bool(dr and dr["slot"] == f)
                hell = laeuft or self.fach == f or (s and s["uid"] == self.uid)
                m.kasten(cv, sx, sy, sw, sh, 12 * k, an if hell else p["card"], p["acc"] if hell else p["border"], 2)
                txt(sx + 12 * k, sy + 8 * k, f.replace("P1S ", ""), 10, True, p["acc"])
                if laeuft:
                    txt(sx + sw - 12 * k, sy + 8 * k, f"druckt, {dr['p']:.0f} %", 10, True, p["acc"], "ne")
                if s:
                    r = round((46 if plaetze is ACE else 38) * k)
                    m.spule(cv, sx + 12 * k, sy + 34 * k, r, s.get("color"), s.get("color2", ""), p["bg"])
                    txt(sx + 22 * k + r, sy + 32 * k, f"{s.get('material', '')} {s.get('color_name', '')}", 11, breite=sw - r - 34 * k)
                    txt(sx + 22 * k + r, sy + 52 * k, fm.fmt_g(s["remaining_g"]), 14, True)
                    if laeuft:
                        balken(sx + 12 * k, sy + sh - 13 * k, sw - 24 * k, round(6 * k), dr["p"] / 100, p["acc"])
                    self.felder.append((sx, sy, sx + sw, sy + sh, "spule", s["uid"]))
                else:
                    cv.create_rectangle(sx + 12 * k, sy + 32 * k, sx + sw - 12 * k, sy + sh - 11 * k, outline="#82877e", dash=(3, 3))
                    txt(sx + sw / 2, sy + 32 * k + (sh - 43 * k) / 2, "+", 15, farbe=p["acc"], anker="center")
                    self.felder.append((sx, sy, sx + sw, sy + sh, "fach", f))
            y += ((len(plaetze) + n - 1) // n) * (sh + lk) + 6 * k

        # Regal links, Spulen rechts
        breit = W > 820 * k
        RW = round(min(400 * k, W * .36)) if breit else W
        y0 = y
        txt(R, y + 6 * k, "Regal", 14, True)
        y += 42 * k
        nc, nr = len(fm.KALLAX_COLS), fm.KALLAX_ROWS
        fr = round(6 * k)
        fw = (min(RW, 480 * k) - fr * (nc + 1)) / nc
        m.kasten(cv, R, y, fr + nc * (fw + fr), fr + nr * (fw + fr), 6 * k, "#e9eae4")
        for i, f in enumerate(fm.FAECHER):
            fx, fy = R + fr + (i % nc) * (fw + fr), y + fr + (i // nc) * (fw + fr)
            drin = fm.fach_spools(alle, f)
            self.felder.append((fx, fy, fx + fw, fy + fw, "fach", f))
            if f in aus and not drin:
                m.kasten(cv, fx, fy, fw, fw, 3 * k, "#d3d5cd", p["acc2"] if self.fach == f else "#c9cbc3", 2)
                txt(fx + 8 * k, fy + 5 * k, f, 10, True, "#5b6056")
                txt(fx + fw / 2, fy + fw / 2, "aus", 10, farbe="#5b6056", anker="center")
                continue
            hell = self.fach == f or (self.gefiltert() and any(self.passt(s) for s in drin)) or any(s["uid"] == self.uid for s in drin)
            m.kasten(cv, fx, fy, fw, fw, 3 * k, an if hell else p["card"], p["acc"] if hell else p["border"], 2)
            txt(fx + 8 * k, fy + 5 * k, f, 10, True, p["acc"])
            if drin:
                txt(fx + fw - 8 * k, fy + 5 * k, str(len(drin)), 10, farbe=p["muted"], anker="ne")
                bw = min(24 * k, (fw - 16 * k - 3 * (len(drin) - 1)) / len(drin))
                bt, bb = fy + 28 * k, fy + fw - 8 * k
                for j, s in enumerate(drin):
                    bx = fx + 8 * k + j * (bw + 3)
                    voll = max(0, min(1, s["remaining_g"] / (s.get("net_g") or 1000)))
                    cv.create_rectangle(bx, bt, bx + bw, bb, fill=p["border"], outline="#82877e")
                    cv.create_rectangle(bx, bb - (bb - bt) * voll, bx + bw, bb, fill=hexa(s.get("color")), outline="#82877e")
            else:
                txt(fx + fw / 2, fy + fw / 2 + 6 * k, "+", 16, farbe=p["acc"], anker="center")
        unten_l = y + fr + nr * (fw + fr) + 10 * k

        if breit:
            sx0, sw0, y = R + RW + 20 * k, W - RW - 20 * k, y0
        else:
            sx0, sw0, y = R, W, unten_l
        l = [s for s in alle if self.passt(s)]
        l.sort(key={"fach": lambda s: (self.rang(s), s["id"]), "rest": lambda s: s["remaining_g"],
                    "farbe": lambda s: (s.get("material", ""), s.get("color_name", "").lower()), "nr": lambda s: s["id"]}[self.sort])
        txt(sx0, y + 6 * k, f"{len(l)} von {len(alle)} Spulen" if self.gefiltert() else "Alle Spulen", 14, True)
        t = dict(SORTEN)[self.sort] + "  ▾"
        bw = self.app.textbreite(t, (FONT, 11, "bold")) + 28 * k
        knopf(sx0 + sw0 - bw, y, t, "sort", "", False, 36)
        if self.gefiltert():
            aw = self.app.textbreite("Alle zeigen", (FONT, 11, "bold")) + 28 * k
            knopf(sx0 + sw0 - bw - aw - 8 * k, y, "Alle zeigen", "alles", "", True, 36)
        y += 44 * k
        n = max(1, int((sw0 + lk) // (215 * k + lk)))
        kw, kh = (sw0 - lk * (n - 1)) / n, round(112 * k)
        for i, s in enumerate(l):
            kx, ky = sx0 + (i % n) * (kw + lk), y + (i // n) * (kh + lk)
            leer, gew = s["remaining_g"] < low, s["uid"] == self.uid
            m.kasten(cv, kx, ky, kw, kh, 12 * k, an if gew else p["card"], p["acc"] if gew else "#ff5a5f" if leer else p["border"], 2 if gew or leer else 1)
            m.spule(cv, kx + 12 * k, ky + 11 * k, 44 * k, s.get("color"), s.get("color2", ""), p["bg"])
            txt(kx + 66 * k, ky + 10 * k, f"{s.get('material', '')} {s.get('color_name', '')}", 12, True, breite=kw - 76 * k)
            tage, faellig = fm.dry_status(s, st)
            info = f"{s.get('brand', '')}, Nr. {s['id']}" + (", zu" if s.get("sealed") else ", trocknen!" if faellig else "")
            txt(kx + 66 * k, ky + 34 * k, info, 10, farbe=p["warn"] if faellig else p["muted"], breite=kw - 76 * k)
            txt(kx + 12 * k, ky + 64 * k, fm.fmt_g(s["remaining_g"]), 14, True, "#ff8084" if leer else p["acc"])
            txt(kx + kw - 12 * k, ky + 68 * k, self.platz(s.get("fach", "")), 11, True, anker="ne")
            balken(kx + 12 * k, ky + kh - 15 * k, kw - 24 * k, round(6 * k), s["remaining_g"] / (s.get("net_g") or 1000), balkenfarbe(s.get("color")))
            self.felder.append((kx, ky, kx + kw, ky + kh, "spule", s["uid"]))
        y += ((len(l) + n - 1) // n) * (kh + lk)
        if not l:
            txt(sx0 + sw0 / 2, y + 40 * k, "Davon liegt nichts im Lager." if alle else "Leg mit „+ Neue Spule“ deine erste Spule an.", 13,
                farbe=p["muted"], anker="center")
            y += 90 * k

        # Bestand
        if alle:
            y += 14 * k
            txt(sx0, y + 6 * k, "Bestand", 14, True)
            x = sx0 + sw0 if sw0 < 620 * k else sx0 + 620 * k
            for v, t in (("brand", "Hersteller"), ("material", "Material")):
                bw = self.app.textbreite(t, (FONT, 11, "bold")) + 28 * k
                x -= bw
                knopf(x, y, t, "nach", v, self.nach == v, 36)
                x -= 8 * k
            y += 46 * k
            tw = min(sw0, 620 * k)
            zeilen = []
            for g in sorted({s.get(self.nach, "") for s in alle}, key=str.lower):
                gr = [s for s in alle if s.get(self.nach, "") == g]
                zeilen.append((None, g or "ohne Angabe", gr))
                art = (lambda s: s.get("color_name", "")) if self.nach == "material" else (lambda s: f"{s.get('material', '')} {s.get('color_name', '')}")
                for a in sorted({art(s) for s in gr}, key=str.lower):
                    q = [s for s in gr if art(s) == a]
                    zeilen.append((q[0].get("color"), a, q))
            zh = round(30 * k)
            m.kasten(cv, sx0, y, tw, zh * len(zeilen) + 16 * k, 12 * k, p["card"], p["border"])
            y += 8 * k
            for c, name, q in zeilen:
                kopf = c is None
                if c:
                    m.punkt(cv, sx0 + 16 * k, y + 8 * k, 14 * k, c, "#82877e")
                txt(sx0 + (16 if kopf else 40) * k, y + zh / 2, name, 12 if kopf else 11, kopf, anker="w", breite=tw - 220 * k)
                txt(sx0 + tw - 110 * k, y + zh / 2, f"{len(q)} Stück" if kopf else str(len(q)), 11, kopf, anker="e")
                kg = f"{sum(s['remaining_g'] for s in q) / 1000:.2f} kg".replace(".", ",")
                txt(sx0 + tw - 16 * k, y + zh / 2, kg, 11, kopf, p["acc"] if kopf else None, "e")
                y += zh
            y += 20 * k
        cv.configure(scrollregion=(0, 0, B, max(y, unten_l) + 10 * k), yscrollincrement=round(40 * k))
