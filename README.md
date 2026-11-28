# Fonds de la semaine (iPhone)

Chaque lundi, 7 photos nature au format iPhone sont choisies selon le mois
(neige et givre en hiver, fleurs au printemps, mer et champs en été, brume et feuilles en automne).
Chaque matin, le fond d'écran du jour est appliqué automatiquement.

```
GitHub (chaque lundi)  ──►  semaine.json + page web  ──►  Raccourci iPhone (chaque matin)
  scripts/selection.py        docs/ (GitHub Pages)         « Fond du jour »
```

---

## 1. Clé Unsplash (gratuite, 2 min)

1. Crée un compte sur https://unsplash.com/developers, puis clique **Your apps > New Application**.
2. Accepte les conditions, nomme l'app (ex. « Fonds de la semaine »).
3. Copie l'**Access Key** (pas la Secret Key).

## 2. Dépôt GitHub

1. Sur GitHub : **New repository** → nom `fonds-ecran`, **Public** (requis pour GitHub Pages gratuit).
2. **Add file > Upload files** : glisse tout le contenu de ce dossier (y compris `.github`).
   Astuce : si l'explorateur masque `.github`, crée le fichier à la main via
   **Add file > Create new file** avec le chemin `.github/workflows/selection.yml` et colle son contenu.
3. **Settings > Secrets and variables > Actions > New repository secret**
   - Name : `UNSPLASH_ACCESS_KEY`
   - Secret : ta clé Unsplash
4. **Settings > Actions > General > Workflow permissions** : coche **Read and write permissions**.
5. **Settings > Pages** : Source = *Deploy from a branch*, Branch = `main`, dossier `/docs`.
6. **Actions > Sélection de la semaine > Run workflow** pour créer la première sélection.

La page est alors en ligne à : `https://<ton-pseudo>.github.io/fonds-ecran/`

## 3. « Appli » sur l'iPhone

Ouvre l'adresse ci-dessus dans **Safari** → bouton Partager → **Sur l'écran d'accueil**.
Elle s'ouvre en plein écran avec son icône, comme une appli.

## 4. Raccourci « Fond du jour »

App **Raccourcis** → **+** → nomme-le exactement **Fond du jour** (la page l'appelle par ce nom).

Actions, dans l'ordre :

| # | Action | Réglage |
|---|--------|---------|
| 1 | **Si** | *Entrée du raccourci* **a une valeur** |
| 2 | **Définir la variable** | nom `Lien` ← *Entrée du raccourci* |
| 3 | **Sinon** | |
| 4 | **Obtenir le contenu de l'URL** | `https://<ton-pseudo>.github.io/fonds-ecran/semaine.json` |
| 5 | **Date actuelle** puis **Formater la date** | Format : *Personnalisé* → `yyyy-MM-dd` |
| 6 | **Obtenir la valeur du dictionnaire** | clé `jours` dans *Contenu de l'URL* |
| 7 | **Obtenir la valeur du dictionnaire** | clé = *Date formatée* dans *Valeur du dictionnaire* |
| 8 | **Obtenir la valeur du dictionnaire** | clé `url` dans *Valeur du dictionnaire* |
| 9 | **Définir la variable** | nom `Lien` ← *Valeur du dictionnaire* |
| 10 | **Fin de si** | |
| 11 | **Obtenir le contenu de l'URL** | URL = variable `Lien` |
| 12 | **Définir le fond d'écran** | image = *Contenu de l'URL* ; choisir **Écran verrouillé + Écran d'accueil** ; développer l'action et **désactiver « Afficher l'aperçu »** |

Dans les réglages du raccourci (ⓘ) : active **Recevoir : Texte** pour l'entrée
(si on te propose « Si aucune entrée : Continuer », garde-le).

Test : lance-le une fois à la main. iOS te demandera d'autoriser l'accès à `github.io`
et `images.unsplash.com` → **Toujours autoriser**.

## 5. Automatisation quotidienne

Raccourcis → onglet **Automatisation** → **+** → **Heure de la journée** (ex. 6 h 30, Tous les jours)
→ **Exécuter immédiatement** (et désactive « Avertir lors de l'exécution » si proposé)
→ action **Exécuter le raccourci** → *Fond du jour*.

Le fond change alors tout seul chaque matin. Depuis la page, tu peux aussi toucher
n'importe quelle photo de la semaine → **Mettre en fond d'écran** pour l'appliquer tout de suite.

---

## Personnaliser

- **Thèmes par mois** : dictionnaire `THEMES` dans `scripts/selection.py` (mots-clés en anglais, plus de résultats).
- **Résolution** : `LARGEUR, HAUTEUR` (par défaut 1290 × 2796, iOS adapte aux autres modèles).
- **Jour/heure de la sélection** : ligne `cron` dans `.github/workflows/selection.yml`.
- Les photos déjà utilisées sont mémorisées (`docs/historique.json`) pour éviter les répétitions.

Photos : [Unsplash](https://unsplash.com) — les auteurs sont crédités dans la page, conformément aux règles de l'API.
