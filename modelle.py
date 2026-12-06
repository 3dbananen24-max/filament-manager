# -*- coding: utf-8 -*-
"""Modell-Bibliothek: STL/3MF/OBJ-Dateien finden, Vorschaubilder, doppelte Dateien, kleine 3D-Vorschau."""

import hashlib
import math
import os
import re
import struct
import zipfile

MODEL_EXT = (".stl", ".3mf", ".obj")
DEFAULT_TAGS = ["Deko", "Ersatzteil", "Geschenk", "Werkzeug", "Halter", "Spielzeug", "Küche", "Garten", "Organizer"]


def scan_models(folders, max_files=3000, max_depth=5):
    """Alle Modelldateien in den Ordnern (bis max_depth Ebenen tief)."""
    out, seen = [], set()
    for folder in folders:
        if not folder or not os.path.isdir(folder):
            continue
        base_depth = os.path.abspath(folder).count(os.sep)
        for root, dirs, files in os.walk(folder):
            if os.path.abspath(root).count(os.sep) - base_depth >= max_depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in ("node_modules", "$recycle.bin")]
            for fn in files:
                if not fn.lower().endswith(MODEL_EXT):
                    continue
                p = os.path.join(root, fn)
                key = os.path.normcase(os.path.abspath(p))
                if key in seen:
                    continue
                seen.add(key)
                try:
                    stt = os.stat(p)
                except OSError:
                    continue
                out.append({"path": p, "key": key, "name": os.path.splitext(fn)[0], "ext": fn.rsplit(".", 1)[-1].upper(),
                            "size": stt.st_size, "mtime": stt.st_mtime})
                if len(out) >= max_files:
                    return out
    out.sort(key=lambda m: -m["mtime"])
    return out


def thumbnail_3mf(path):
    """PNG-Vorschaubild aus einer 3MF-Datei (Slicer legen es dort ab) – oder None."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            pref = [n for n in names if n.lower().endswith(".png") and "thumbnail" in n.lower()]
            pref += [n for n in names if re.search(r"plate_\d+\.png$", n.lower())]
            pref += [n for n in names if n.lower().endswith(".png")]
            for n in pref:
                data = z.read(n)
                if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) < 4_000_000:
                    return data
    except Exception:
        return None
    return None


def png_size(data):
    try:
        return struct.unpack(">II", data[16:24])
    except Exception:
        return (0, 0)


def file_fingerprint(path, size):
    """Schneller Fingerabdruck: Größe + Anfang + Ende der Datei."""
    h = hashlib.sha1(str(size).encode())
    try:
        with open(path, "rb") as f:
            h.update(f.read(65536))
            if size > 131072:
                f.seek(-65536, os.SEEK_END)
                h.update(f.read(65536))
    except OSError:
        return None
    return h.hexdigest()


def find_duplicates(models):
    """Gruppen gleicher Dateien (gleiche Größe und gleicher Inhalt am Anfang/Ende)."""
    by_size = {}
    for m in models:
        by_size.setdefault(m["size"], []).append(m)
    groups = []
    for size, ms in by_size.items():
        if len(ms) < 2 or size == 0:
            continue
        by_fp = {}
        for m in ms:
            fp = file_fingerprint(m["path"], size)
            if fp:
                by_fp.setdefault(fp, []).append(m)
        groups += [g for g in by_fp.values() if len(g) > 1]
    groups.sort(key=lambda g: -g[0]["size"] * (len(g) - 1))
    return groups


# ----------------------------------------------------------------- kleine 3D-Vorschau
def _stl_triangles(path, limit):
    with open(path, "rb") as f:
        head = f.read(84)
        if len(head) < 84:
            return []
        n = struct.unpack("<I", head[80:84])[0]
        size = os.path.getsize(path)
        if 84 + n * 50 == size:                                      # binäre STL
            step = max(1, n // limit)
            tris = []
            for i in range(0, n, step):
                f.seek(84 + i * 50 + 12)
                v = struct.unpack("<9f", f.read(36))
                tris.append(((v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])))
            return tris
    with open(path, "r", encoding="utf-8", errors="ignore") as f:     # ASCII-STL
        verts = [tuple(float(x) for x in m.groups()) for m in
                 re.finditer(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", f.read(40_000_000))]
    tris = [tuple(verts[i:i + 3]) for i in range(0, len(verts) - 2, 3)]
    step = max(1, len(tris) // limit)
    return tris[::step]


def _3mf_triangles(path, limit):
    with zipfile.ZipFile(path) as z:
        name = next((n for n in z.namelist() if n.lower().endswith(".model") and "3d/" in n.lower()), None)
        if not name:
            return []
        txt = z.read(name).decode("utf-8", errors="ignore")
    tris = []
    for mesh in re.finditer(r"<(?:\w+:)?mesh>(.*?)</(?:\w+:)?mesh>", txt, re.S):
        body = mesh.group(1)
        verts = [(float(a), float(b), float(c)) for a, b, c in
                 re.findall(r'<(?:\w+:)?vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"', body)]
        for a, b, c in re.findall(r'<(?:\w+:)?triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"', body):
            try:
                tris.append((verts[int(a)], verts[int(b)], verts[int(c)]))
            except IndexError:
                pass
    step = max(1, len(tris) // limit)
    return tris[::step]


def _obj_triangles(path, limit):
    verts, tris = [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("f "):
                idx = [int(x.split("/")[0]) for x in line.split()[1:]]
                idx = [i - 1 if i > 0 else len(verts) + i for i in idx]
                for k in range(1, len(idx) - 1):
                    try:
                        # OBJ ist meist Y-oben → in Z-oben drehen
                        a, b, c = verts[idx[0]], verts[idx[k]], verts[idx[k + 1]]
                        tris.append(tuple((v[0], -v[2], v[1]) for v in (a, b, c)))
                    except IndexError:
                        pass
    step = max(1, len(tris) // limit)
    return tris[::step]


def load_triangles(path, limit=5000):
    ext = path.lower().rsplit(".", 1)[-1]
    try:
        if ext == "stl":
            return _stl_triangles(path, limit)
        if ext == "3mf":
            return _3mf_triangles(path, limit)
        if ext == "obj":
            return _obj_triangles(path, limit)
    except Exception:
        return []
    return []


def project(tris, w, h, pad=12):
    """Schräg von oben (isometrisch) projizieren → [(Punkte, Helligkeit)] von hinten nach vorne sortiert."""
    if not tris:
        return [], None
    c30, s30 = math.cos(math.radians(30)), math.sin(math.radians(30))
    light = (-0.4, -0.5, 0.77)
    out = []
    xs, ys = [], []
    for t in tris:
        pts = [((x - y) * c30, (x + y) * s30 - z) for x, y, z in t]
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        shade = abs((nx * light[0] + ny * light[1] + nz * light[2]) / ln)
        depth = sum(x + y - z * 0.01 for x, y, z in t)
        out.append((depth, pts, shade))
        for px, py in pts:
            xs.append(px)
            ys.append(py)
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    sc = min((w - 2 * pad) / ((maxx - minx) or 1), (h - 2 * pad) / ((maxy - miny) or 1))
    ox = (w - (maxx - minx) * sc) / 2 - minx * sc
    oy = (h - (maxy - miny) * sc) / 2 - miny * sc
    out.sort(key=lambda o: -o[0])
    polys = [([(px * sc + ox, py * sc + oy) for px, py in pts], shade) for _, pts, shade in out]
    return polys, sc


def shade_color(base, k):
    base = base.lstrip("#")
    r, g, b = int(base[0:2], 16), int(base[2:4], 16), int(base[4:6], 16)
    k = 0.35 + 0.65 * k
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))
