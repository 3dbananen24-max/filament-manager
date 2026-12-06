"""Musterplättchen: kleine Farbproben zum Drucken, eine STL-Datei pro Spule.

Aufbau (60 × 32 mm):
- oben eine 2 mm dicke Fläche mit erhabener Schrift (Nr., Hersteller, Material, Farbe, Temperatur)
- unten eine Treppe mit 0,4 / 0,8 / 1,2 / 1,6 mm, damit man sieht, wie durchscheinend die Farbe ist
- ein Loch oben rechts für einen Schlüsselring

Kommt ohne Zusatz-Bibliotheken aus: die Schrift ist eine einfache 5×7-Pixelschrift aus kleinen Quadern.
Die Quader überlappen sich minimal, das vereinigt der Slicer beim Laden von selbst.
"""
import os
import struct

W, H = 60.0, 32.0          # Plättchen-Größe in mm
BASE = 2.0                 # Dicke der Schriftfläche
STEP_H = 8.0               # Höhe der Treppe (y-Richtung)
STEPS = (0.4, 0.8, 1.2, 1.6)
TEXT_Z = 0.6               # wie hoch die Schrift heraussteht
HOLE = (52.5, 24.5, 4.0)   # Schlüsselring-Loch: x, y, Kantenlänge
EPS = 0.02                 # Überlappung, damit keine Spalten entstehen

# 5×7-Pixelschrift: pro Zeichen 7 Zeilen, je 5 Bit (links = höchstes Bit)
FONT = {
    " ": [0, 0, 0, 0, 0, 0, 0],
    "A": [14, 17, 17, 31, 17, 17, 17], "B": [30, 17, 17, 30, 17, 17, 30], "C": [14, 17, 16, 16, 16, 17, 14],
    "D": [30, 17, 17, 17, 17, 17, 30], "E": [31, 16, 16, 30, 16, 16, 31], "F": [31, 16, 16, 30, 16, 16, 16],
    "G": [14, 17, 16, 23, 17, 17, 15], "H": [17, 17, 17, 31, 17, 17, 17], "I": [14, 4, 4, 4, 4, 4, 14],
    "J": [7, 2, 2, 2, 2, 18, 12], "K": [17, 18, 20, 24, 20, 18, 17], "L": [16, 16, 16, 16, 16, 16, 31],
    "M": [17, 27, 21, 21, 17, 17, 17], "N": [17, 17, 25, 21, 19, 17, 17], "O": [14, 17, 17, 17, 17, 17, 14],
    "P": [30, 17, 17, 30, 16, 16, 16], "Q": [14, 17, 17, 17, 21, 18, 13], "R": [30, 17, 17, 30, 20, 18, 17],
    "S": [15, 16, 16, 14, 1, 1, 30], "T": [31, 4, 4, 4, 4, 4, 4], "U": [17, 17, 17, 17, 17, 17, 14],
    "V": [17, 17, 17, 17, 17, 10, 4], "W": [17, 17, 17, 21, 21, 21, 10], "X": [17, 17, 10, 4, 10, 17, 17],
    "Y": [17, 17, 10, 4, 4, 4, 4], "Z": [31, 1, 2, 4, 8, 16, 31],
    "0": [14, 17, 19, 21, 25, 17, 14], "1": [4, 12, 4, 4, 4, 4, 14], "2": [14, 17, 1, 2, 4, 8, 31],
    "3": [31, 2, 4, 2, 1, 17, 14], "4": [2, 6, 10, 18, 31, 2, 2], "5": [31, 16, 30, 1, 1, 17, 14],
    "6": [6, 8, 16, 30, 17, 17, 14], "7": [31, 1, 2, 4, 8, 8, 8], "8": [14, 17, 17, 14, 17, 17, 14],
    "9": [14, 17, 17, 15, 1, 2, 12],
    "-": [0, 0, 0, 31, 0, 0, 0], "+": [0, 4, 4, 31, 4, 4, 0], "/": [1, 1, 2, 4, 8, 16, 16],
    ".": [0, 0, 0, 0, 0, 12, 12], ",": [0, 0, 0, 0, 12, 4, 8], ":": [0, 12, 12, 0, 12, 12, 0],
    "#": [10, 10, 31, 10, 31, 10, 10], "°": [12, 18, 18, 12, 0, 0, 0], "(": [2, 4, 8, 8, 8, 4, 2],
    ")": [8, 4, 2, 2, 2, 4, 8], "&": [12, 18, 20, 8, 21, 18, 13], "'": [4, 4, 8, 0, 0, 0, 0],
    "?": [14, 17, 1, 2, 4, 0, 4], "!": [4, 4, 4, 4, 4, 0, 4], "_": [0, 0, 0, 0, 0, 0, 31],
}
REPLACE = {"Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS", "É": "E", "È": "E", "Á": "A", "À": "A", "Ç": "C", "Ñ": "N"}


def clean(text):
    t = (text or "").upper()
    for a, b in REPLACE.items():
        t = t.replace(a, b)
    return "".join(c if c in FONT else " " for c in t).strip()


def _box(tris, x0, y0, z0, x1, y1, z1):
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for a, b, c, n in ((0, 2, 1, (0, 0, -1)), (0, 3, 2, (0, 0, -1)), (4, 5, 6, (0, 0, 1)), (4, 6, 7, (0, 0, 1)),
                       (0, 1, 5, (0, -1, 0)), (0, 5, 4, (0, -1, 0)), (2, 3, 7, (0, 1, 0)), (2, 7, 6, (0, 1, 0)),
                       (1, 2, 6, (1, 0, 0)), (1, 6, 5, (1, 0, 0)), (3, 0, 4, (-1, 0, 0)), (3, 4, 7, (-1, 0, 0))):
        tris.append((n, p[a], p[b], p[c]))


def _text(tris, text, x, y_top, px, max_w):
    """Schreibt eine Zeile; y_top = Oberkante. Gibt die Breite zurück."""
    text = clean(text)
    adv = 6 * px
    n = max(0, min(len(text), int((max_w + px) // adv)))
    text = text[:n].rstrip()
    for i, ch in enumerate(text):
        rows = FONT[ch]
        cx = x + i * adv
        for r, bits in enumerate(rows):
            y1 = y_top - r * px
            c = 0
            while c < 5:                       # waagerechte Pixel-Reihen zu einem Quader zusammenfassen
                if bits & (16 >> c):
                    s = c
                    while c < 5 and bits & (16 >> c):
                        c += 1
                    _box(tris, cx + s * px - EPS, y1 - px - EPS, BASE - 0.2,
                         cx + c * px + EPS, y1 + EPS, BASE + TEXT_Z)
                else:
                    c += 1
    return len(text) * adv


def lines_for(spool):
    l1 = f"#{spool.get('id', '')} {spool.get('brand', '')}".strip()
    l2 = spool.get("material", "") or ""
    l3 = spool.get("color_name", "") or ""
    tn, tb = spool.get("temp_nozzle") or 0, spool.get("temp_bed") or 0
    l4 = (f"{tn:g}°/{tb:g}°" if tb else f"{tn:g}°") if tn else ""
    return [x for x in (l1, l2, l3, l4) if clean(x)]


def build(spool):
    tris = []
    hx, hy, hs = HOLE
    # Schriftfläche um das Loch herum aus vier Quadern
    _box(tris, 0, STEP_H - EPS, 0, W, hy + EPS, BASE)                 # unterhalb des Lochs
    _box(tris, 0, hy + hs - EPS, 0, W, H, BASE)                        # oberhalb
    _box(tris, 0, hy - EPS, 0, hx + EPS, hy + hs + EPS, BASE)           # links
    _box(tris, hx + hs - EPS, hy - EPS, 0, W, hy + hs + EPS, BASE)      # rechts
    # Treppe für die Durchsichtigkeit
    sw = W / len(STEPS)
    for i, h in enumerate(STEPS):
        _box(tris, i * sw - (EPS if i else 0), 0, 0, (i + 1) * sw + (EPS if i < len(STEPS) - 1 else 0), STEP_H, h)
    # Schrift
    lines = lines_for(spool)
    area_top, area_bot, left, margin_r = H - 2.5, STEP_H + 2.0, 2.5, 2.5
    n = max(len(lines), 1)
    gap = 1.2
    px = min(0.7, (area_top - area_bot - gap * (n - 1)) / (7 * n))
    px = max(px, 0.45)
    y = area_top
    for i, line in enumerate(lines):
        near_hole = y > hy - 0.5 and y - 7 * px < hy + hs + 0.5
        max_w = (hx - 1.5 - left) if near_hole else (W - margin_r - left)   # neben dem Loch nicht in den Ring schreiben
        _text(tris, line, left, y, px, max_w)
        y -= 7 * px + gap
    return tris


def write_stl(path, tris, name="Musterplaettchen"):
    with open(path, "wb") as f:
        f.write(name.encode("ascii", "replace")[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for n, a, b, c in tris:
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


def safe_name(text):
    t = "".join(ch if ch.isalnum() or ch in " -_" else " " for ch in text)
    return " ".join(t.split())[:60] or "Spule"


def make_swatches(spools, folder):
    """Legt pro Spule eine STL an. Gibt die Liste der Dateien zurück."""
    os.makedirs(folder, exist_ok=True)
    out = []
    for s in spools:
        label = f"{s.get('id', '')} {s.get('brand', '')} {s.get('material', '')} {s.get('color_name', '')}"
        path = os.path.join(folder, f"Muster {safe_name(label)}.stl")
        write_stl(path, build(s))
        out.append(path)
    return out
