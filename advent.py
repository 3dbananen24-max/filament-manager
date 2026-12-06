"""Filament-Adventskalender: vom 1. bis 24. Dezember schlägt die Ente jeden Tag ein kleines
Weihnachtsmodell vor und sucht die Spule aus, mit der du am besten Reste verbrauchst."""
import urllib.parse
from datetime import date

# Tag → (Idee, Suchbegriff für MakerWorld, ungefähre Gramm, passende Farben)
IDEAS = [
    ("Kleiner Weihnachtsstern zum Aufhängen", "christmas star ornament", 8, ["gelb", "gold", "weiß", "rot"]),
    ("Schneeflocken-Anhänger", "snowflake ornament", 5, ["weiß", "blau", "silber", "transparent"]),
    ("Mini-Tannenbaum", "mini christmas tree", 15, ["grün"]),
    ("Rentier-Figur", "reindeer", 12, ["braun", "beige", "orange"]),
    ("Christbaumkugel mit Muster", "christmas ball ornament", 10, ["rot", "gold", "silber", "blau"]),
    ("Lebkuchenmann", "gingerbread man", 8, ["braun", "orange", "beige"]),
    ("Weihnachtsmann-Mütze als Schlüsselanhänger", "santa hat keychain", 6, ["rot", "weiß"]),
    ("Kleiner Schneemann", "snowman", 14, ["weiß"]),
    ("Zuckerstange", "candy cane", 5, ["rot", "weiß"]),
    ("Teelicht-Halter mit Sternen", "star tealight holder", 25, ["weiß", "gold", "transparent"]),
    ("Geschenkanhänger zum Beschriften", "gift tag", 4, ["rot", "grün", "gold", "weiß"]),
    ("Kleines Lebkuchenhaus", "gingerbread house", 30, ["braun", "orange", "beige"]),
    ("Engel zum Aufhängen", "christmas angel ornament", 9, ["weiß", "gold", "silber"]),
    ("Pinguin mit Schal", "christmas penguin", 15, ["schwarz", "weiß"]),
    ("Glocke für den Baum", "christmas bell ornament", 8, ["gold", "gelb", "silber", "rot"]),
    ("Serviettenring mit Tannenzweig", "christmas napkin ring", 6, ["grün", "rot", "gold"]),
    ("Weihnachtliche Ente mit Mütze", "christmas duck", 12, ["gelb", "rot"]),
    ("Tannenzapfen", "pine cone ornament", 10, ["braun", "grün"]),
    ("Kerzenhalter", "christmas candle holder", 25, ["rot", "weiß", "gold"]),
    ("Plätzchen-Ausstecher", "cookie cutter christmas", 10, ["weiß", "rot", "grün"]),
    ("Schlitten", "santa sleigh", 20, ["rot", "braun"]),
    ("Kleines Geschenkpäckchen zum Füllen", "gift box christmas", 18, ["rot", "grün", "gold", "blau"]),
    ("Krippen-Figur oder Stern von Bethlehem", "nativity star", 15, ["gold", "gelb", "weiß"]),
    ("Weihnachtsbaum-Spitze", "christmas tree topper", 25, ["gold", "gelb", "silber"]),
]

COLOR_WORDS = {
    "weiß": ["weiß", "weiss", "white", "natur"], "rot": ["rot", "red", "bordeaux"],
    "grün": ["grün", "gruen", "green", "oliv"], "gelb": ["gelb", "yellow"], "gold": ["gold"],
    "silber": ["silber", "silver", "grau", "grey", "gray"], "blau": ["blau", "blue"],
    "braun": ["braun", "brown", "holz", "wood"], "beige": ["beige", "haut", "sand"],
    "orange": ["orange"], "schwarz": ["schwarz", "black"], "transparent": ["transparent", "klar", "clear"],
}


def makerworld(keyword):
    return "https://makerworld.com/de/search/models?keyword=" + urllib.parse.quote(keyword)


def is_advent(d=None):
    d = d or date.today()
    return d.month == 12 and 1 <= d.day <= 24


def color_fits(spool, colors):
    name = (spool.get("color_name") or "").lower()
    return any(w in name for c in colors for w in COLOR_WORDS.get(c, [c]))


def pick_spool(spools, grams, colors):
    """Passende Farbe zuerst, dann die Spule mit dem kleinsten Rest, der noch reicht (Reste verbrauchen)."""
    need = grams * 1.15
    ok = [s for s in spools if s.get("remaining_g", 0) >= need]
    if not ok:
        return None
    return min(ok, key=lambda s: (not color_fits(s, colors), s.get("remaining_g", 0)))


def door(day, spools):
    name, kw, grams, colors = IDEAS[(day - 1) % len(IDEAS)]
    return {"day": day, "name": name, "grams": grams, "url": makerworld(kw),
            "spool": pick_spool(spools, grams, colors), "colors": colors}
