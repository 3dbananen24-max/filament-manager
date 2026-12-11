"""Drucke direkt aus dem Filament-Manager starten – über die Anycubic-Cloud (wie der Anycubic Slicer).

Nutzt die Bibliothek ``anycubic_cloud_api`` aus dem Paket ``anycubic-cloud-mcp`` (GPL-3.0).
Anmeldung mit dem Token aus Anycubic Slicer Next (liegt auf dem eigenen PC in
%AppData%\\AnycubicSlicerNext\\AnycubicSlicerNext.conf). Das Token bleibt nur auf diesem PC.
"""
from __future__ import annotations

import asyncio
import os
import re
import zipfile

INSTALL_HINT = ("Für das Drucken fehlt ein Baustein.\n"
                "In der fertigen EXE ist er dabei. Beim Start mit Python einmal ausführen:\n"
                "pip install --no-deps anycubic-cloud-mcp==0.2.6 && pip install aiohttp aiofiles cryptography paho-mqtt bcrypt")


def available():
    try:
        import anycubic_cloud_api  # noqa: F401
        return True
    except Exception:
        return False


def slicer_conf_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming")
    return os.path.join(base, "AnycubicSlicerNext", "AnycubicSlicerNext.conf")


def slicer_token():
    """access_token aus Anycubic Slicer Next lesen (nur lokal auf diesem PC)."""
    p = slicer_conf_path()
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8", errors="ignore") as f:
        m = re.search(r'"access_token"\s*:\s*"([^"]+)"', f.read())
    return m.group(1) if m else ""


def prepare(path):
    """Druckdatei vorbereiten: G-Code direkt, aus einer geslicten 3MF die (größte) Platten-G-Code-Datei.
    Ergebnis: (Dateiname.gcode, Bytes)."""
    base = os.path.splitext(os.path.basename(path))[0]
    if path.lower().endswith(".3mf"):
        with zipfile.ZipFile(path) as z:
            gc = [i for i in z.infolist() if i.filename.lower().endswith(".gcode")]
            if not gc:
                raise ValueError("Diese 3MF ist nicht gesliced – bitte im Anycubic Slicer slicen und als G-Code oder geslicte 3MF speichern.")
            best = max(gc, key=lambda i: i.file_size)
            data = z.read(best)
        base = re.sub(r"\.gcode$", "", base, flags=re.I)
    elif re.search(r"\.(gcode|gco|g)$", path, re.I):
        with open(path, "rb") as f:
            data = f.read()
        base = re.sub(r"\.gcode$", "", base, flags=re.I)
    else:
        raise ValueError("Zum Drucken bitte eine geslicte Datei wählen (.gcode oder geslicte .3mf).")
    name = re.sub(r"[^\w .()\-]", "_", base).strip() or "Druck"
    return name[:80] + ".gcode", data


def materials(data):
    """Farben/Filamente der Druckdatei in Datei-Reihenfolge (aus ``; paint_info`` von Anycubic Slicer Next)."""
    from anycubic_cloud_api.data_models.gcode_file import AnycubicGcodeFile
    g = asyncio.run(AnycubicGcodeFile.async_read_from_file(file_bytes=data))
    try:
        lst = g.material_list
    except Exception:
        return []
    out = []
    for m in lst:
        col = m.get("paint_color") or [0, 0, 0]
        out.append({"paint_index": m.get("paint_index"), "material": str(m.get("material_type") or ""),
                    "color": "#%02X%02X%02X" % tuple(int(c) for c in col[:3]) if len(col) >= 3 else "",
                    "grams": float(m.get("filament_used") or 0)})
    return out


def _dist(a, b):
    try:
        a, b = a.lstrip("#"), b.lstrip("#")
        return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (0, 2, 4)) ** 0.5
    except Exception:
        return 999


def auto_slots(mats, ace):
    """Jeder Farbe der Datei das passendste geladene ACE-Fach geben (Farbe + Material), jedes Fach nur einmal."""
    used, out = set(), []
    for i, m in enumerate(mats):
        cand = [a for a in ace if a.get("loaded") and a["index"] not in used]
        if not cand:
            out.append(min(i, 3))
            continue
        a = min(cand, key=lambda a: _dist(a.get("color", ""), m.get("color", "")) +
                (0 if (a.get("material") or "").upper().startswith((m.get("material") or "?").upper()) else 60))
        used.add(a["index"])
        out.append(a["index"])
    return out


class Drucker:
    def __init__(self, token):
        if not token:
            raise ValueError("Kein Anycubic-Token eingetragen (Einstellungen → Drucker).")
        self.token = token

    async def _api(self, session):
        import aiohttp  # noqa: F401
        from anycubic_cloud_api import AnycubicAPI
        from anycubic_cloud_api.models.auth import AnycubicAuthMode
        api = AnycubicAPI(session=session, cookie_jar=session.cookie_jar)
        api.set_authentication(auth_token=self.token, auth_mode=AnycubicAuthMode.SLICER)
        if not await api.check_api_tokens():
            raise RuntimeError("Anmeldung bei der Anycubic-Cloud fehlgeschlagen – Token abgelaufen? "
                               "Anycubic Slicer einmal öffnen (angemeldet) und das Token neu übernehmen.")
        return api

    def _run(self, coro_fn):
        async def main():
            import aiohttp
            jar = aiohttp.CookieJar(unsafe=True)
            async with aiohttp.ClientSession(cookie_jar=jar) as s:
                return await coro_fn(await self._api(s))
        return asyncio.run(main())

    @staticmethod
    def _info(p):
        slots = []
        box = p.primary_multi_color_box
        if box:
            for i, sl in enumerate(box.slots):
                try:
                    slots.append({"index": i, "material": sl.material_type, "loaded": bool(sl.spool_loaded),
                                  "color": "#%02X%02X%02X" % (sl.color_red, sl.color_green, sl.color_blue)})
                except Exception:
                    slots.append({"index": i, "material": "", "loaded": False, "color": ""})
        return {"id": p.id, "name": p.name or p.machine_name or "Drucker", "model": p.machine_name or p.model or "",
                "online": bool(p.printer_online), "busy": bool(p.is_busy), "status": str(p.current_status or ""), "ace": slots}

    def printers(self):
        async def go(api):
            ps = await api.list_my_printers(ignore_init_errors=True)
            return [self._info(p) for p in ps if p is not None]
        return self._run(go)

    def start(self, printer_id, name, data, slot_list=None):
        """Datei hochladen (nur zum Drucken, nicht dauerhaft in der Cloud) und Druck starten."""
        async def go(api):
            p = await api.printer_info_for_id(printer_id, ignore_init_errors=True)
            if p is None:
                raise RuntimeError("Drucker nicht gefunden.")
            if not p.printer_online:
                raise RuntimeError("Der Drucker ist offline.")
            if p.is_busy:
                raise RuntimeError("Der Drucker ist gerade beschäftigt (druckt oder ist nicht bereit).")
            sl = slot_list if p.primary_multi_color_box else None
            r = await api.print_and_upload_no_cloud_save(printer=p, file_name=name, file_bytes=data, slot_index_list=sl)
            return getattr(r, "order_msg_id", "") or "ok"
        return self._run(go)
