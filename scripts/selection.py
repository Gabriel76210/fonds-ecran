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

RACINE = Path(__file__).resolve().parent.parent
DOCS = RACINE / "docs"
SEMAINE = DOCS / "semaine.json"
HISTORIQUE = DOCS / "historique.json"

# Résolution cible (iPhone 15/16 Pro Max : 1290 x 2796). iOS redimensionne si besoin.
LARGEUR, HAUTEUR = 1290, 2796

# Thèmes par mois (hémisphère nord) : plus fin qu'une simple saison.
THEMES = {
    1:  ["snowy forest", "frozen lake", "winter mountains snow", "frost nature", "snowy pine trees", "winter sunrise landscape"],
    2:  ["snow mountain", "winter forest fog", "frozen waterfall", "frost leaves", "snowdrops flowers", "winter river"],
    3:  ["spring blossom", "early spring forest", "crocus flowers", "misty spring morning", "budding trees", "spring waterfall"],
    4:  ["cherry blossom", "spring meadow flowers", "tulip field", "green forest spring", "spring mountain lake", "rain forest moss"],
    5:  ["wildflower meadow", "lush green forest", "poppy field", "spring hills green", "fern forest", "mountain lake spring"],
    6:  ["summer meadow", "lavender field", "summer mountains", "turquoise sea cliffs", "sunflower field", "forest sunlight"],
    7:  ["summer beach", "alpine lake summer", "wheat field sunset", "tropical waterfall", "summer coast", "mountain summer flowers"],
    8:  ["summer sunset ocean", "golden field", "mountain lake reflection", "sea waves", "desert dunes", "starry night sky"],
    9:  ["early autumn forest", "vineyard autumn", "misty morning field", "autumn mountain", "golden hour forest", "mushrooms forest"],
    10: ["autumn forest", "fall foliage", "autumn leaves", "autumn lake reflection", "red maple trees", "foggy autumn"],
    11: ["foggy forest", "late autumn", "fallen leaves path", "misty mountains", "bare trees fog", "autumn rain nature"],
    12: ["first snow forest", "winter frost", "snowy mountains", "frozen nature", "snowy cabin forest", "winter night stars"],
}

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
    l, h = p.get("width", 0), p.get("height", 0)
    # Portrait franc et assez de pixels pour un écran Retina
    return h >= 1.4 * l and l >= 2000


def url_iphone(p: dict) -> str:
    base = p["urls"]["raw"]
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}w={LARGEUR}&h={HAUTEUR}&fit=crop&crop=entropy&fm=jpg&q=85"


AUJOURDHUI = DOCS / "aujourdhui.txt"


def ecrire_aujourdhui(donnees: dict, d: dt.date) -> bool:
    """Écrit le lien de la photo du jour (lu par le raccourci iPhone)."""
    jour = donnees.get("jours", {}).get(d.isoformat())
    if not jour:
        return False
    AUJOURDHUI.write_text(jour["url"], encoding="utf-8")  # sans retour à la ligne
    print(f"aujourdhui.txt -> {jour['jour']} {d}")
    return True


def main():
    # Lancé chaque nuit : si la semaine en cours a déjà sa sélection,
    # on met seulement à jour la photo du jour.
    aujourd_hui = dt.date.today()
    if "--forcer" not in sys.argv and ecrire_aujourdhui(charger(SEMAINE, {}), aujourd_hui):
        return

    cle = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    if not cle:
        sys.exit("UNSPLASH_ACCESS_KEY manquante (Settings > Secrets and variables > Actions).")

    lundi = aujourd_hui - dt.timedelta(days=aujourd_hui.weekday())
    dates = [lundi + dt.timedelta(days=i) for i in range(7)]

    historique = charger(HISTORIQUE, [])
    deja_vus = set(historique)

    jours = {}
    for i, d in enumerate(dates):
        themes = THEMES[d.month][:]
        random.shuffle(themes)
        choisie = None
        for theme in themes:
            try:
                lot = api("/photos/random", {"query": theme, "orientation": "portrait",
                                             "content_filter": "high", "count": 15}, cle)
            except Exception as e:  # quota, réseau…
                print(f"  ! {theme} : {e}")
                continue
            candidates = [p for p in lot if photo_valide(p, deja_vus)]
            if candidates:
                # privilégie les photos les plus appréciées
                candidates.sort(key=lambda p: p.get("likes", 0), reverse=True)
                choisie = random.choice(candidates[:5])
                choisie["_theme"] = theme
                break
        if not choisie:
            print(f"Aucune photo trouvée pour {d}")
            continue

        deja_vus.add(choisie["id"])
        historique.append(choisie["id"])
        # Règle Unsplash : signaler l'utilisation de la photo
        try:
            dl = choisie["links"]["download_location"]
            req = urllib.request.Request(dl, headers={"Authorization": f"Client-ID {cle}"})
            urllib.request.urlopen(req, timeout=30).read()
        except Exception:
            pass

        u = choisie["user"]
        jours[d.isoformat()] = {
            "jour": JOURS[i],
            "url": url_iphone(choisie),
            "miniature": choisie["urls"]["small"],
            "couleur": choisie.get("color", "#333333"),
            "description": (choisie.get("alt_description") or choisie.get("description") or "").strip().capitalize(),
            "theme": choisie["_theme"],
            "auteur": u.get("name", ""),
            "lien_auteur": f"{u['links']['html']}?{UTM}",
            "lien_photo": f"{choisie['links']['html']}?{UTM}",
        }
        print(f"{d} {JOURS[i]:9s} {choisie['_theme']:28s} {u.get('name', '')}")

    if len(jours) < 7:
        sys.exit(f"Seulement {len(jours)} photo(s) trouvée(s) : sélection non publiée.")

    donnees = {
        "semaine_du": lundi.isoformat(),
        "saison": saison_du_jour(aujourd_hui),
        "genere_le": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "resolution": f"{LARGEUR}x{HAUTEUR}",
        "jours": jours,
        # liste ordonnée, pratique pour le raccourci en secours
        "liste": [jours[d.isoformat()]["url"] for d in dates],
    }
    SEMAINE.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
    HISTORIQUE.write_text(json.dumps(historique[-400:], indent=0), encoding="utf-8")
    print("semaine.json écrit.")
    ecrire_aujourdhui(donnees, aujourd_hui)


if __name__ == "__main__":
    main()
