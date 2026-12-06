# -*- coding: utf-8 -*-
"""druck.ente – die kleine Assistenten-Ente unten im Fenster.

Watschelt beim Start ins Bild und winkt, gibt Tipps, sagt was gerade druckt und tanzt dabei auf dem
Fortschrittsbalken mit, quakt beim Antippen, schläft ein wenn man länger nichts macht, trägt je nach
Jahreszeit Schal oder Sonnenbrille (oder ein freigeschaltetes Outfit) und winkt zum Abschied.
Kann auf Wunsch auch sprechen (Windows-Sprachausgabe).
"""

import base64
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave
import webbrowser
import urllib.parse
from datetime import date, datetime
import tkinter as tk

YELLOW, YELLOW_DARK, ORANGE = "#ffd23f", "#e0a800", "#f28c28"

# Outfit → (Erfolg, der es freischaltet, Beschreibung)
OUTFITS = {
    "Weihnachtsmütze": ("Erster Druck", "für den ersten Druck"),
    "Fliege": ("Sammler", "für 10 Spulen im Lager"),
    "Sonnenbrille": ("Regenbogen", "für 5 verschiedene Farben"),
    "Zauberhut": ("Druck-Maschine", "für 100 Drucke"),
    "Krone": ("Zehn Kilo verdruckt", "für 10 kg verdruckt"),
}

TIPS = [
    "PETG und TPU ziehen schnell Feuchtigkeit – nach dem Öffnen am besten in eine Box mit Trockenmittel.",
    "Fäden beim Druck? Oft hilft 5 °C weniger Düsentemperatur oder etwas mehr Retraction.",
    "Haftet der erste Layer nicht? Druckbett mit Spülmittel und warmem Wasser putzen wirkt Wunder.",
    "Knistert das Filament beim Drucken, ist es feucht – ab in den Trockner!",
    "Wenn du eine Spule wiegst, kennt der Filament-Manager den echten Rest.",
    "Rechtsklick auf eine Spule zeigt alle Aktionen – auch den Preisverlauf.",
    "Mit „Fach vorschlagen“ suche ich dir ein freies Fach im Kallax, am liebsten neben gleichem Material.",
    "Kleine Reste? Perfekt für Schlüsselanhänger, Clips oder Kabelhalter.",
    "Silk-PLA mag es etwas wärmer und langsamer, dann glänzt es am schönsten.",
    "Tipp: Leg dir für Lieblingsfarben einen Mindestbestand an, dann landen sie von selbst auf der Einkaufsliste.",
]

STOPWORDS = {"stl", "3mf", "obj", "step", "the", "and", "for", "with", "model", "models", "print", "printed", "final",
             "mit", "und", "der", "die", "das", "von", "für", "fuer", "makerworld", "plate", "part", "parts", "teil",
             "remix", "ver", "version", "copy", "kopie", "new", "neu", "test", "body", "file", "files", "free", "printable",
             "support", "supports", "without", "ohne", "small", "large", "mini", "big", "set", "kit", "pla", "petg", "tpu"}


def season_outfit(d=None):
    m = (d or date.today()).month
    if m in (12, 1, 2):
        return "Schal"
    if m in (6, 7, 8):
        return "Sonnenbrille"
    return ""


def unlocked_outfits(achs):
    done = {a[0] for a in achs if a[2]}
    return [o for o, (need, _) in OUTFITS.items() if need in done]


def model_keywords(folders, days=120, limit=400):
    """Häufige Stichwörter aus den Namen heruntergeladener 3D-Modelle (STL/3MF/OBJ/STEP)."""
    counts, cutoff, seen = {}, time.time() - days * 86400, 0
    for folder in folders:
        if not folder or not os.path.isdir(folder):
            continue
        try:
            for root, dirs, files in os.walk(folder):
                if root.count(os.sep) - folder.count(os.sep) > 1:       # nur 2 Ebenen tief
                    dirs[:] = []
                for fn in files:
                    if not fn.lower().endswith((".stl", ".3mf", ".obj", ".step", ".stp")):
                        continue
                    try:
                        if os.path.getmtime(os.path.join(root, fn)) < cutoff:
                            continue
                    except OSError:
                        continue
                    seen += 1
                    words = set(re.split(r"[^a-zäöüß]+", os.path.splitext(fn)[0].lower()))
                    for w in words:
                        if len(w) >= 3 and w not in STOPWORDS:
                            counts[w] = counts.get(w, 0) + 1
                    if seen >= limit:
                        raise StopIteration
        except StopIteration:
            break
        except OSError:
            continue
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def makerworld_url(keyword):
    return "https://makerworld.com/de/search/models?keyword=" + urllib.parse.quote(keyword)


def _quack_wav():
    """Erzeugt einmalig ein kleines „Quak-Quak“ als WAV-Datei."""
    path = os.path.join(tempfile.gettempdir(), "druckente_quak.wav")
    if os.path.exists(path):
        return path
    rate, frames = 22050, bytearray()
    total = int(rate * 0.42)
    for i in range(total):
        t = i / rate
        v = 0.0
        for start, dur in ((0.0, 0.16), (0.22, 0.18)):
            if start <= t < start + dur:
                p = (t - start) / dur
                f = 620 - 300 * p                                   # Ton fällt ab
                env = math.sin(math.pi * p) ** 0.6
                ph = 2 * math.pi * f * (t - start)
                v += env * (0.55 * math.sin(ph) + 0.3 * math.sin(2 * ph) + 0.2 * math.sin(3 * ph) +
                            0.12 * (1 if math.sin(ph * 0.5) > 0 else -1))
        frames += struct.pack("<h", int(max(-1, min(1, v * 0.5)) * 32000))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return path


def _clean_for_speech(text):
    text = re.sub(r"[^\w\s.,!?;:€%°()\-–„“\"'/]", "", text)        # Emojis raus
    return re.sub(r"\s+", " ", text).strip()


class Duck:
    H = 92                     # Höhe des Streifens unten

    def __init__(self, app, parent):
        self.app = app
        self.cv = tk.Canvas(parent, height=self.H, highlightthickness=0, bd=0, bg=app.pal["bg"])
        self.cv.pack(fill="x", side="bottom")
        self.x, self.dir, self.frame = None, 1, 0
        self.mode, self.mode_until = "enter", 0
        self.hop = 0.0
        self.wave_until = self.quack_until = self.flap_until = 0
        self.blink = 0
        self.bubble, self.bubble_job = None, None
        self.speech = None
        self.last_input = time.time()
        self.next_tip = time.time() + 20 * 60
        self.live_done = set()
        self.keywords, self.kw_time = None, 0
        self.closing = None
        self.cv.bind("<Button-1>", self.click)
        self.cv.bind("<Motion>", self.hover)
        for ev in ("<Motion>", "<Key>", "<Button>", "<MouseWheel>"):
            app.bind_all(ev, self.activity, add="+")
        self.tick()

    # ------------------------------------------------------------ Einstellungen
    @property
    def st(self):
        return self.app.store.settings

    def enabled(self):
        return self.st.get("duck_enabled", True)

    def outfit(self):
        o = self.st.get("duck_outfit", "Automatisch")
        if o == "Automatisch":
            return season_outfit()
        if o == "Keins":
            return ""
        if o in OUTFITS and o not in unlocked_outfits(self.app.achievements_cached()):
            return season_outfit()
        return o

    def home_x(self):
        return max(self.cv.winfo_width() - 70, 80)

    # ------------------------------------------------------------ Druck läuft?
    def live_print(self):
        now = time.time() * 1000
        for h in self.app.store.history[:5]:
            if not h.get("live") or not h.get("hours") or h.get("failed"):
                continue
            dur = h["hours"] * 3600 * 1000
            p = (now - h.get("t", 0)) / dur if dur else 1
            if p < 1.15:                                   # kurz nach Ende noch „fertig“ zeigen
                return h, max(0.0, min(p, 1.0))
        return None, 0

    # ------------------------------------------------------------ Eingaben
    def activity(self, e=None):
        was_asleep = self.mode == "sleep"
        self.last_input = time.time()
        if was_asleep:
            self.mode = "idle"
            self.hop = 6
            self.say(random.choice(["Huch – bin wach! 🦆", "Oh, du bist wieder da!", "Gähn … weiter geht's!"]), 4)

    def hover(self, e):
        self.cv.config(cursor="hand2" if self.x is not None and abs(e.x - self.x) < 40 else "")

    def click(self, e):
        if not self.enabled() or self.x is None or abs(e.x - self.x) > 40:
            return
        self.quack()
        trick = random.choice(["hop", "spin", "flap"])
        if trick == "hop":
            self.hop = 16
        elif trick == "spin":
            self.mode, self.mode_until = "spin", time.time() + 0.9
        else:
            self.flap_until = time.time() + 1.2
            self.hop = 8
        self.say(self.something_to_say(), 9)

    # ------------------------------------------------------------ Sprechen & Quaken
    def quack(self):
        self.quack_until = time.time() + 0.45
        if not self.st.get("duck_sound", True):
            return
        try:
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(_quack_wav(), winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                self.app.bell()
        except Exception:
            pass

    VOICES = {"Katja (Frau)": "de-DE-KatjaNeural", "Amala (junge Frau)": "de-DE-AmalaNeural",
              "Seraphina (Frau)": "de-DE-SeraphinaMultilingualNeural", "Conrad (Mann)": "de-DE-ConradNeural",
              "Killian (junger Mann)": "de-DE-KillianNeural"}
    SPEED_NATURAL = {"Sehr langsam": "-30%", "Langsam": "-18%", "Normal": "+0%", "Schnell": "+15%"}
    SPEED_WINDOWS = {"Sehr langsam": -5, "Langsam": -3, "Normal": 0, "Schnell": 2}

    def speak(self, text, force=False):
        """Liest den Text vor: natürliche Stimme (Internet) oder Windows-Stimme als Ersatz."""
        if not (force or self.st.get("duck_voice")) or sys.platform != "win32":
            return
        text = _clean_for_speech(text)
        if not text:
            return
        self.stop_speaking()
        self._speak_id = getattr(self, "_speak_id", 0) + 1
        sid = self._speak_id
        speed = self.st.get("duck_voice_speed", "Langsam")
        win_rate = self.SPEED_WINDOWS.get(speed, -3)
        if self.st.get("duck_voice_engine", "Natürlich") == "Natürlich":
            voice = self.VOICES.get(self.st.get("duck_voice_name", "Katja (Frau)"), "de-DE-KatjaNeural")
            rate = self.SPEED_NATURAL.get(speed, "-18%")

            def run():
                path = None
                try:
                    import asyncio
                    import edge_tts
                    path = os.path.join(tempfile.gettempdir(), f"druckente_{sid % 4}.mp3")

                    async def go():
                        await edge_tts.Communicate(text, voice, rate=rate).save(path)
                    asyncio.run(go())
                except Exception:
                    path = None
                try:                                         # zurück in den Haupt-Thread (Tk ist nicht threadsicher)
                    if path:
                        self.app.call_main(self._play, path, sid, text, win_rate)
                    else:
                        self.app.call_main(self._speak_windows, text, sid, win_rate)
                except Exception:
                    pass

            threading.Thread(target=run, daemon=True).start()
        else:
            self._speak_windows(text, sid, win_rate)

    def _play(self, path, sid, text, win_rate):
        if sid != self._speak_id:                      # inzwischen schon was Neues gesagt
            return
        try:
            import ctypes
            mci = ctypes.windll.winmm.mciSendStringW
            mci("close duckvoice", None, 0, None)
            if mci(f'open "{path}" type mpegvideo alias duckvoice', None, 0, None) != 0:
                raise OSError("MCI")
            mci("play duckvoice", None, 0, None)
        except Exception:
            self._speak_windows(text, sid, win_rate)

    def _speak_windows(self, text, sid, rate=-3):
        if sid != self._speak_id:
            return
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "try { $v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'de-DE' } | "
              "Select-Object -First 1; if ($v) { $s.SelectVoice($v.VoiceInfo.Name) } } catch {}; "
              f"$s.Rate = {rate}; $s.Speak('" + text.replace("'", "''") + "')")
        try:
            self.speech = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                 base64.b64encode(ps.encode("utf-16-le")).decode("ascii")],
                creationflags=0x08000000, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    def stop_speaking(self):
        try:
            if self.speech and self.speech.poll() is None:
                self.speech.kill()
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.winmm.mciSendStringW("close duckvoice", None, 0, None)
            except Exception:
                pass

    def say(self, text, seconds=7, url=None, speak=True, title=None):
        """Sprechblase über der Ente."""
        if not self.enabled() or self.x is None:
            return
        self.close_bubble()
        p = self.app.pal
        b = tk.Toplevel(self.app)
        b.overrideredirect(True)
        b.transient(self.app)
        b.configure(bg=p["border"])
        inner = tk.Frame(b, bg=p["card"], padx=12, pady=9)
        inner.pack(padx=1, pady=1)
        if title:
            tk.Label(inner, text=title, bg=p["card"], fg=p["acc"], font=("Segoe UI", 10, "bold"),
                     justify="left", anchor="w").pack(anchor="w")
        tk.Label(inner, text=text, bg=p["card"], fg=p["ink"], font=("Segoe UI", 10), wraplength=330,
                 justify="left").pack(anchor="w")
        if url:
            link = tk.Label(inner, text="👉 Anschauen", bg=p["card"], fg=p["acc"], cursor="hand2",
                            font=("Segoe UI", 10, "underline"))
            link.pack(anchor="w", pady=(4, 0))
            link.bind("<Button-1>", lambda e: (webbrowser.open(url), self.close_bubble()))
        for w in [b, inner] + list(inner.winfo_children()):
            if not (url and isinstance(w, tk.Label) and w.cget("text") == "👉 Anschauen"):
                w.bind("<Button-1>", lambda e: self.close_bubble())
        b.update_idletasks()
        bx = self.cv.winfo_rootx() + int(self.x) - b.winfo_width() + 30
        by = self.cv.winfo_rooty() - b.winfo_height() + 8
        bx = max(self.app.winfo_rootx() + 6, bx)
        b.geometry(f"+{bx}+{max(by, 0)}")
        self.bubble = b
        self.bubble_job = self.app.after(int(seconds * 1000), self.close_bubble)
        if speak:
            self.speak(text if len(text) < 260 else (title or text[:200]))

    def close_bubble(self):
        if self.bubble_job:
            try:
                self.app.after_cancel(self.bubble_job)
            except Exception:
                pass
            self.bubble_job = None
        if self.bubble:
            try:
                self.bubble.destroy()
            except tk.TclError:
                pass
            self.bubble = None

    def news(self, text):
        self.flap_until = time.time() + 1.5
        self.quack()
        self.say(text, 30, title="Quak! Das ist neu im Filament-Manager:", speak=False)
        self.speak("Quak! Es gibt eine neue Version. Schau mal, was neu ist!")

    # ------------------------------------------------------------ Was sagt die Ente?
    def greeting(self):
        h = datetime.now().hour
        hi = "Guten Morgen" if h < 11 else "Hallo" if h < 18 else "Guten Abend" if h < 23 else "Noch wach?"
        return f"{hi}! 🦆 " + random.choice([
            "Schön, dass du da bist.", "Lass uns was Schönes drucken!", "Ich pass auf deine Spulen auf.",
            "Klick mich an, dann hab ich einen Tipp für dich."])

    def model_tip(self):
        st = self.st
        if not st.get("duck_models", True):
            return None
        if self.keywords is None or time.time() - self.kw_time > 1800:
            folders = self.app.model_folders()
            self.keywords, self.kw_time = model_keywords(folders), time.time()
        if not self.keywords:
            return None
        kw, n = random.choice(self.keywords[:6])
        return (f"Du hast in letzter Zeit {n}× Modelle mit „{kw}“ geladen. Auf MakerWorld gibt es bestimmt noch mehr davon, "
                f"die dir gefallen könnten!", makerworld_url(kw))

    def something_to_say(self):
        app, st = self.app, self.app.store
        low_g = st.settings.get("low_threshold_g", 150)
        options = []
        h, p = self.live_print()
        if h:
            left = max(h["hours"] * (1 - p), 0)
            options += [f"Gerade druckt „{h.get('name', 'dein Modell')}“ – ungefähr {int(p * 100)} %, noch etwa "
                        f"{int(left)} h {int(left % 1 * 60)} min (geschätzt)."] * 3
        low = [s for s in st.spools if 0 < s.get("remaining_g", 0) < low_g and not s.get("ordered")]
        if low:
            s = random.choice(low)
            options.append(f"Bei {s.get('brand', '')} {s.get('material', '')} {s.get('color_name', '')} sind nur noch "
                           f"{int(s['remaining_g'])} g drauf – vielleicht nachkaufen?")
        dry = app.dry_due()
        if dry:
            options.append(f"{len(dry)} Spule(n) sollten mal wieder in den Trockner. Mir ist das zu feucht! 💧")
        open_o = [o for o in st.orders if o.get("status") in ("Offen", "Druckt")]
        if open_o:
            o = open_o[0]
            options.append(f"Für {o.get('customer') or 'jemanden'} wartet noch „{o.get('name', '')}“. Schaffen wir das heute?")
        unpaid = [o for o in st.orders if o.get("status") in ("Fertig", "Abgeholt") and not o.get("paid")]
        if unpaid:
            options.append(f"{len(unpaid)} fertige(r) Auftrag/Aufträge sind noch nicht bezahlt. Kleiner Stups gefällig?")
        ordered = [s for s in st.spools if s.get("ordered")]
        if ordered:
            options.append(f"{len(ordered)} Spule(n) sind unterwegs zu uns. Ich freu mich schon! 📦")
        if st.queue:
            options.append(f"In der Warteschlange stehen {len(st.queue)} Druck(e). Welcher ist als Nächstes dran?")
        options += random.sample(TIPS, 3)
        return random.choice(options)

    def maybe_tip(self):
        if time.time() < self.next_tip or self.mode == "sleep" or self.bubble:
            return
        self.next_tip = time.time() + random.randint(18, 30) * 60
        if not self.st.get("duck_tips", True):
            return
        mt = self.model_tip() if random.random() < 0.35 else None
        if mt:
            self.say(mt[0], 14, url=mt[1])
        else:
            self.say(self.something_to_say(), 10)

    # ------------------------------------------------------------ Abschied
    def goodbye(self, done):
        if not self.enabled() or self.x is None:
            done()
            return
        self.closing = done
        self.wave_until = time.time() + 1.6
        self.mode = "idle"
        self.say(random.choice(["Tschüss! Bis bald! 👋", "Bis später – ich pass auf die Spulen auf!", "Quak quak, tschüss!"]),
                 3, speak=True)
        self.app.after(1500, self._final)

    def _final(self):
        self.close_bubble()
        if self.speech and self.speech.poll() is None:
            pass                                      # Sprechen darf zu Ende laufen
        if self.closing:
            self.closing()

    # ------------------------------------------------------------ Animation
    def tick(self):
        try:
            self._tick()
        except tk.TclError:
            return
        except Exception:
            pass
        self.app.after(70, self.tick)

    def _tick(self):
        cv = self.cv
        cv.delete("all")
        if not self.enabled():
            if self.x is not None:
                self.close_bubble()
            self.x = None
            cv.configure(height=1)
            return
        cv.configure(height=self.H)
        w = cv.winfo_width()
        if w < 50:
            return
        self.frame += 1
        now = time.time()
        p = self.app.pal
        base_y = self.H - 10

        # Fortschrittsbalken beim Drucken
        h, prog = self.live_print()
        target = self.home_x()
        if h:
            x0, x1, y = 24, w - 150, base_y - 2
            cv.create_rectangle(x0, y - 4, x1, y + 4, fill=p["head"], outline=p["border"])
            cv.create_rectangle(x0, y - 4, x0 + (x1 - x0) * prog, y + 4, fill=p["acc"], outline="")
            left = max(h["hours"] * (1 - prog), 0)
            txt = (f"🖨  {h.get('name', 'Druck')} – {int(prog * 100)} %  ·  noch ca. {int(left)} h {int(left % 1 * 60):02d} min"
                   if prog < 1 else f"🎉  {h.get('name', 'Druck')} sollte fertig sein!")
            cv.create_text(x0, 14, text=txt, anchor="w", fill=p["muted"], font=("Segoe UI", 9))
            target = x0 + (x1 - x0) * prog
            if prog >= 1 and h["uid"] not in self.live_done:
                self.live_done.add(h["uid"])
                self.hop, self.flap_until = 18, now + 2
                self.quack()
                self.say(f"Fertig! „{h.get('name', 'Dein Druck')}“ sollte jetzt durch sein. 🎉", 10)

        # Zustand
        if self.x is None:
            self.x = w + 40
            self.mode = "enter"
        if self.mode == "enter":
            if abs(self.x - target) < 4:
                self.mode = "idle"
                self.wave_until = now + 2.2
                self.say(self.greeting(), 7)
        elif self.mode == "spin" and now > self.mode_until:
            self.mode = "idle"
        if self.mode in ("idle",) and now - self.last_input > self.st.get("duck_sleep_min", 5) * 60 and not h:
            self.mode = "sleep"
            self.close_bubble()
        walking = abs(self.x - target) > 3 and self.mode != "sleep"
        if walking:
            step = max(4 if self.mode == "enter" else 2.5, abs(self.x - target) / 30)
            d = -1 if target < self.x else 1
            self.x += d * min(step, abs(self.x - target))
            self.dir = 1 if d < 0 else -1
        elif self.mode == "spin":
            self.dir = 1 if (self.frame // 2) % 2 else -1
        else:
            self.dir = 1
        self.hop = max(self.hop - 2.2, 0)
        dancing = bool(h) and prog < 1 and not walking
        y_off = -abs(math.sin(self.hop / 3)) * self.hop
        if dancing:
            y_off -= abs(math.sin(self.frame / 2.5)) * 5
        if self.mode == "idle" and not walking:
            y_off -= math.sin(self.frame / 9) * 1.2                     # leichtes Atmen
        if self.blink <= 0 and random.random() < 0.02:
            self.blink = 3
        self.blink -= 1
        state = {
            "walk": walking, "sleep": self.mode == "sleep",
            "wave": now < self.wave_until, "flap": now < self.flap_until or dancing,
            "quack": now < self.quack_until, "blink": self.blink > 0,
            "tilt": math.sin(self.frame / 3) * 4 if dancing else 0,
        }
        self.draw(self.x, base_y + y_off, state)
        if self.mode == "sleep":
            for i, (dx, dy, s) in enumerate(((-6, -66, 9), (2, -76, 11), (12, -86, 13))):
                if (self.frame // 8 + i) % 4 != 3:
                    cv.create_text(self.x + dx, base_y + dy + 6, text="z", fill=p["muted"], font=("Segoe UI", s, "bold"))
        self.maybe_tip()

    def draw(self, x, y, s):
        cv, d = self.cv, self.dir
        tilt = s.get("tilt", 0)

        def X(dx):
            return x + dx * d

        def poly(pts, **kw):
            flat = []
            for dx, dy in pts:
                flat += [X(dx) + tilt * (dy / -60), y + dy]
            return cv.create_polygon(flat, **kw)

        def oval(dx0, dy0, dx1, dy1, **kw):
            a, b = X(dx0), X(dx1)
            sh0, sh1 = tilt * (dy0 / -60), tilt * (dy1 / -60)
            return cv.create_oval(min(a, b) + sh0, y + dy0, max(a, b) + sh1, y + dy1, **kw)

        # Schatten & Füße
        cv.create_oval(x - 26, y + 1, x + 24, y + 7, fill=self.app.pal["border"], outline="")
        step = (self.frame // 3) % 2 if s["walk"] else 0
        oval(-12, -3 - 3 * step, 0, 3 - 3 * step, fill=ORANGE, outline="")
        oval(2, -3 - 3 * (1 - step) * s["walk"], 14, 3 - 3 * (1 - step) * s["walk"], fill=ORANGE, outline="")
        # Schwanz, Körper
        poly([(18, -22), (34, -34), (28, -12)], fill=YELLOW, outline=YELLOW_DARK)
        oval(-26, -32, 26, 0, fill=YELLOW, outline=YELLOW_DARK)
        # Kopf
        oval(-26, -60, 2, -32, fill=YELLOW, outline=YELLOW_DARK)
        # Schnabel
        if s["quack"] and (self.frame // 2) % 2 == 0:
            poly([(-24, -48), (-40, -52), (-25, -45)], fill=ORANGE, outline="#c46a12")
            poly([(-24, -43), (-38, -38), (-24, -39)], fill=ORANGE, outline="#c46a12")
        else:
            poly([(-24, -49), (-39, -44), (-24, -39)], fill=ORANGE, outline="#c46a12")
        # Auge
        if s["sleep"] or s["blink"]:
            cv.create_line(X(-17), y - 49, X(-10), y - 49, fill="#1d2128", width=2)
        else:
            oval(-17, -53, -11, -46, fill="#1d2128", outline="")
            oval(-15, -52, -13, -50, fill="white", outline="")
        # Bäckchen
        oval(-20, -42, -14, -38, fill="#ffb48a", outline="")
        # Flügel
        if s["wave"]:
            a = math.sin(self.frame / 1.8) * 8
            poly([(-2, -22), (6 + a / 2, -52 - a), (18, -24)], fill=YELLOW, outline=YELLOW_DARK)
        elif s["flap"]:
            a = 6 if (self.frame // 2) % 2 else -2
            poly([(-4, -20), (14, -34 - a), (20, -16)], fill=YELLOW, outline=YELLOW_DARK)
        else:
            oval(-6, -24, 18, -8, fill=YELLOW, outline=YELLOW_DARK)
        self.draw_outfit(X, oval, poly, y, s)

    def draw_outfit(self, X, oval, poly, y, s):
        o, cv = self.outfit(), self.cv
        if o == "Schal":
            poly([(-24, -36), (2, -36), (4, -30), (-22, -29)], fill="#d62828", outline="#9d0208")
            poly([(-2, -33), (8, -33), (12, -14), (4, -13)], fill="#d62828", outline="#9d0208")
            for i in range(3):
                cv.create_line(X(-18 + i * 7), y - 35, X(-18 + i * 7), y - 30, fill="#ffffff", width=2)
        elif o == "Sonnenbrille" and not s["sleep"]:
            oval(-21, -54, -9, -45, fill="#1d2128", outline="")
            oval(-6, -54, 3, -46, fill="#1d2128", outline="")
            cv.create_line(X(-9), y - 51, X(-6), y - 51, fill="#1d2128", width=2)
            cv.create_line(X(-15), y - 52, X(-13), y - 50, fill="#ffffff", width=1)
        elif o == "Weihnachtsmütze":
            poly([(-25, -56), (1, -56), (-4, -76), (8, -84)], fill="#d62828", outline="#9d0208")
            oval(4, -88, 12, -80, fill="white", outline="#dddddd")
            poly([(-27, -60), (3, -60), (3, -54), (-27, -54)], fill="white", outline="#dddddd")
        elif o == "Krone":
            poly([(-22, -57), (-22, -70), (-16, -63), (-11, -73), (-6, -63), (0, -70), (0, -57)],
                 fill="#f5c518", outline="#b8860b")
            oval(-13, -64, -9, -60, fill="#d62828", outline="")
        elif o == "Zauberhut":
            poly([(-28, -57), (4, -57), (-10, -92)], fill="#5a3e9b", outline="#3c2a6b")
            poly([(-30, -59), (6, -59), (6, -55), (-30, -55)], fill="#3c2a6b", outline="")
            cv.create_text(X(-11), y - 72, text="★", fill="#f5c518", font=("Segoe UI", 9, "bold"))
        elif o == "Fliege":
            poly([(-12, -32), (-20, -37), (-20, -27)], fill="#1f6feb", outline="#174ea6")
            poly([(-12, -32), (-4, -37), (-4, -27)], fill="#1f6feb", outline="#174ea6")
            oval(-14, -34, -10, -30, fill="#174ea6", outline="")
