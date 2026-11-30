"""
Sélection hebdomadaire de fonds d'écran nature pour iPhone.

Lancé chaque lundi par GitHub Actions :
  - détermine le mois / la saison,
  - interroge l'API Unsplash (photos portrait, thèmes de saison),
  - retient 7 photos inédites (une par jour de la semaine),
  - écrit docs/semaine.json, lu par la page web et par le raccourci iPhone.

Variable d'environnement requise : UNSPLASH_ACCESS_KEY
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
DOCS = RACINE / "docs"
SEMAINE = DOCS / "semaine.json"
HISTORIQUE = DOCS / "historique.json"

# Résolution cible (iPhone 15/16 Pro Max : 1290 x 2796). iOS redimensionne si besoin.
LARGEUR, HAUTEUR = 1290, 2796

# Thèmes par mois (hémisphère nord) : paysages bruts, pas de fleurs.
THEMES = {
    1:  ["snowy mountain peaks", "frozen lake mountains", "snowy pine forest", "winter alpine landscape", "icy river winter", "snow covered valley"],
    2:  ["winter mountain ridge", "foggy winter forest", "frozen waterfall", "snowy cliffs", "winter fjord", "glacier landscape"],
    3:  ["early spring mountains", "misty forest morning", "river valley spring", "mountain stream", "green hills fog", "rocky coastline"],
    4:  ["green mountain valley", "forest waterfall", "mossy forest", "spring alpine lake", "canyon river", "rainforest trees"],
    5:  ["lush green forest", "mountain lake", "green valley mountains", "fern forest", "waterfall cliffs", "rolling hills landscape"],
    6:  ["summer mountains", "turquoise sea cliffs", "alpine lake summer", "forest sunlight", "rocky coast sunset", "mountain road landscape"],
    7:  ["alpine peaks summer", "ocean waves rocks", "tropical waterfall", "canyon landscape", "desert dunes", "milky way mountains"],
    8:  ["mountain lake reflection", "sea cliffs sunset", "starry night sky landscape", "volcanic landscape", "desert canyon", "pine forest mountains"],
    9:  ["early autumn forest", "autumn mountain valley", "misty morning landscape", "golden hour mountains", "forest path autumn", "lake fog autumn"],
    10: ["autumn forest", "fall foliage mountains", "autumn lake reflection", "autumn road forest", "foggy autumn hills", "larch forest autumn"],
    11: ["foggy forest", "misty mountains", "late autumn forest", "bare trees fog", "stormy sea", "moody mountain landscape"],
    12: ["snowy mountains", "first snow forest", "winter frost landscape", "snowy forest night", "frozen landscape", "winter night stars mountains"],
}

# Toute photo dont la description contient un de ces mots est écartée.
MOTS_EXCLUS = [
    "flower", "flowers", "blossom", "petal", "rose", "tulip", "daisy", "lavender", "poppy",
    "bouquet", "floral", "sunflower", "orchid", "lily", "pink",
    "woman", "girl", "man ", "person", "people", "child", "couple", "model", "portrait", "hand",
    "heart", "love", "cup", "coffee", "book", "candle",
]

# Change ce numéro pour forcer une nouvelle sélection de la semaine en cours.
VERSION = 3

SAISONS = {12: "Hiver", 1: "Hiver", 2: "Hiver", 3: "Printemps", 4: "Printemps", 5: "Printemps",
           6: "Été", 7: "Été", 8: "Été", 9: "Automne", 10: "Automne", 11: "Automne"}

JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
UTM = "utm_source=fonds_ecran_semaine&utm_medium=referral"


def saison_du_jour(d: dt.date) -> str:
    """Saison astronomique approchée (équinoxes/solstices vers le 21)."""
    m, j = d.month, d.day
    if (m == 3 and j >= 20) or m in (4, 5) or (m == 6 and j < 21):
        return "Printemps"
    if (m == 6 and j >= 21) or m in (7, 8) or (m == 9 and j < 22):
        return "Été"
    if (m == 9 and j >= 22) or m in (10, 11) or (m == 12 and j < 21):
        return "Automne"
    return "Hiver"


def api(chemin: str, params: dict, cle: str):
    url = "https://api.unsplash.com" + chemin + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": f"Client-ID {cle}", "Accept-Version": "v1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def charger(chemin: Path, defaut):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defaut


def photo_valide(p: dict, deja_vus: set) -> bool:
    if p.get("id") in deja_vus:
        return False
    texte = " ".join(str(p.get(k) or "") for k in ("alt_description", "description")).lower()
    texte += " " + " ".join(t.get("title", "") for t in p.get("tags", []) if isinstance(t, dict)).lower()
    if any(m in texte + " " for m in MOTS_EXCLUS):
        return False
    l, h = p.get("width", 0), p.get("height", 0)
    # Portrait franc et assez de pixels pour un écran Retina
    return h >= 1.4 * l and l >= 2000


def url_iphone(p: dict) -> str:
    base = p["urls"]["raw"]
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}w={LARGEUR}&h={HAUTEUR}&fit=crop&crop=entropy&fm=jpg&q=85"


AUJOURDHUI = DOCS / "aujourdhui.txt"
CALENDRIER = DOCS / "calendrier.json"   # toutes les photos prévues, par date
DOSSIER_JOURS = DOCS / "jours"           # un fichier texte par date, lu par l'iPhone
AVANCE = 14                              # nombre de jours préparés à l'avance


def choisir_photo(d: dt.date, cle: str, deja_vus: set):
    """Choisit une photo pour la date d (thèmes du mois), ou None."""
    themes = THEMES[d.month][:]
    random.shuffle(themes)
    for theme in themes:
        try:
            lot = api("/photos/random", {"query": theme, "orientation": "portrait",
                                         "content_filter": "high", "count": 15}, cle)
        except Exception as e:  # quota, réseau…
            print(f"  ! {theme} : {e}")
            continue
        candidates = [p for p in lot if photo_valide(p, deja_vus)]
        if not candidates:
            continue
        candidates.sort(key=lambda p: p.get("likes", 0), reverse=True)
        p = random.choice(candidates[:5])
        # Règle Unsplash : signaler l'utilisation de la photo
        try:
            req = urllib.request.Request(p["links"]["download_location"],
                                         headers={"Authorization": f"Client-ID {cle}"})
            urllib.request.urlopen(req, timeout=30).read()
        except Exception:
            pass
        u = p["user"]
        return p["id"], {
            "jour": JOURS[d.weekday()],
            "url": url_iphone(p),
            "miniature": p["urls"]["small"],
            "couleur": p.get("color", "#333333"),
            "description": (p.get("alt_description") or p.get("description") or "").strip().capitalize(),
            "theme": theme,
            "auteur": u.get("name", ""),
            "lien_auteur": f"{u['links']['html']}?{UTM}",
            "lien_photo": f"{p['links']['html']}?{UTM}",
        }
    return None


def main():
    # Peut tourner à n'importe quelle heure : il complète simplement
    # le calendrier pour que les 14 prochains jours aient leur photo.
    aujourd_hui = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    lundi = aujourd_hui - dt.timedelta(days=aujourd_hui.weekday())

    calendrier = charger(CALENDRIER, {})
    if not calendrier:  # première fois : on reprend la sélection existante
        calendrier = dict(charger(SEMAINE, {}).get("jours", {}))
    # on oublie ce qui est antérieur à la semaine en cours
    calendrier = {k: v for k, v in calendrier.items() if k >= lundi.isoformat()}

    voulues = sorted({lundi + dt.timedelta(days=i) for i in range(7)} |
                     {aujourd_hui + dt.timedelta(days=i) for i in range(AVANCE)})
    manquantes = [d for d in voulues if d.isoformat() not in calendrier]

    if manquantes:
        cle = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
        if not cle:
            sys.exit("UNSPLASH_ACCESS_KEY manquante (Settings > Secrets and variables > Actions).")
        historique = charger(HISTORIQUE, [])
        deja_vus = set(historique) | {v["url"] for v in calendrier.values()}
        for d in manquantes:
            res = choisir_photo(d, cle, deja_vus)
            if not res:
                print(f"Aucune photo trouvée pour {d} (nouvel essai au prochain passage)")
                continue
            pid, entree = res
            deja_vus.add(pid)
            historique.append(pid)
            calendrier[d.isoformat()] = entree
            print(f"{d} {entree['jour']:9s} {entree['theme']:28s} {entree['auteur']}")
        HISTORIQUE.write_text(json.dumps(historique[-400:], indent=0), encoding="utf-8")

    # 1) calendrier complet
    CALENDRIER.write_text(json.dumps(dict(sorted(calendrier.items())), ensure_ascii=False, indent=2),
                          encoding="utf-8")

    # 2) un fichier par date : docs/jours/AAAA-MM-JJ.txt (lu par le raccourci iPhone)
    DOSSIER_JOURS.mkdir(exist_ok=True)
    for f in DOSSIER_JOURS.glob("*.txt"):
        if f.stem not in calendrier:
            f.unlink()
    for k, v in calendrier.items():
        (DOSSIER_JOURS / f"{k}.txt").write_text(v["url"], encoding="utf-8")

    # 3) la semaine en cours pour la page web
    semaine = {k: calendrier[k] for k in sorted(calendrier)
               if lundi.isoformat() <= k < (lundi + dt.timedelta(days=7)).isoformat()}
    SEMAINE.write_text(json.dumps({
        "version": VERSION,
        "semaine_du": lundi.isoformat(),
        "saison": saison_du_jour(aujourd_hui),
        "genere_le": dt.datetime.now(ZoneInfo("Europe/Paris")).isoformat(timespec="seconds"),
        "resolution": f"{LARGEUR}x{HAUTEUR}",
        "jours": semaine,
        "liste": [v["url"] for v in semaine.values()],
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4) compatibilité : ancien fichier unique
    if aujourd_hui.isoformat() in calendrier:
        AUJOURDHUI.write_text(calendrier[aujourd_hui.isoformat()]["url"], encoding="utf-8")

    prets = sum(1 for d in voulues if d.isoformat() in calendrier)
    print(f"{prets}/{len(voulues)} jours prêts, jusqu'au {max(calendrier)}.")


if __name__ == "__main__":
    main()
