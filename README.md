# Reconnaissance de gestes de la main en temps réel

Mini-projet Python modulaire de vision par ordinateur classique et de Machine
Learning (OpenCV, NumPy, Matplotlib, scikit-image, scikit-learn, joblib).
**Aucun détecteur préentraîné ni réseau de neurones (MediaPipe, YOLO, etc.)
n'est utilisé.**

## Gestes reconnus et commandes (diaporama)

| Label | Geste | Commande |
|---|---|---|
| `fist` | Poing fermé | Pause |
| `one_finger` | Index levé | Sélectionner |
| `two_fingers` | Index et majeur levés | Suivant |
| `open_hand` | Main ouverte, doigts écartés | Lecture |
| `thumbs_up` | Pouce levé | Valider |
| *(absence de main)* | Aucun contour `>= MIN_CONTOUR_AREA` | Aucune commande, historique réinitialisé |

## Chaîne de traitement

```text
Webcam (640×480, miroir)
  → ROI carrée centrée 300×300 (copie avant annotation)
  → niveaux de gris + flou gaussien (5×5)
  → différence absolue avec l'arrière-plan calibré (touche b)
  → seuillage binaire (T = 30)
  → morphologie elliptique : ouverture puis fermeture (5×5)
  → plus grand contour externe + bitwise_and avec le masque nettoyé
  → silhouette binaire normalisée 64×64 (INTER_NEAREST + copyMakeBorder)
  → pixels bruts (4 096) ou HOG (1 764 : 9 orientations, 8×8, 2×2, L2-Hys)
  → k-NN (k = 5) ou SVM RBF (C = 10, gamma = scale)
  → stabilisation deque(maxlen=5) + Counter (majorité ≥ 3)
  → commande unique (réarmée au retrait de la main)
```

Conditions de prise de vue recommandées : caméra fixe, arrière-plan stable et
contrasté, une seule main dans la ROI, poignet visible et avant-bras le moins
présent possible.

## Architecture du dépôt

| Fichier / dossier | Responsabilité |
|---|---|
| `config.py` | Paramètres centralisés (ROI, flou, seuil, morphologie, aire min, HOG, chemins relatifs, graine aléatoire `42`, `PreprocessingConfig`). |
| `preprocessing.py` | Webcam, miroir, extraction ROI, calibration, segmentation, morphologie, extraction par `bitwise_and`, normalisation `64×64` et comparaison des seuils/noyaux. |
| `features.py` | Vecteurs pixels bruts (`4 096`), descripteurs HOG (`1 764`), chargement déterministe du dataset, matrices alignées et visualisation HOG par geste. |
| `collect_data.py` | Collecte webcam (anti-doublon, suppression de la dernière capture, sélection participant/geste/session) et vérification du dataset (`--verify`). |
| `train.py` | Entraînement et comparaison stricte de `M1` à `M4` (`participant_01` + `02` / `participant_03`), export CSV/Markdown, figures et sauvegarde `joblib` de `M4`. |
| `evaluate.py` | Métriques macro, matrices de confusion, exemples mal classés, temps moyen d'inférence (extraction + prédiction) et ré-évaluation du modèle final. |
| `app.py` | Application temps réel, stabilisation temporelle, déclenchement unique des commandes, diaporama OpenCV et sauvegardes dans `results/`. |
| `tests/test_pipeline.py` | Suite de 17 tests unitaires exécutables sans webcam sur images synthétiques. |
| `results/` | Tableaux (`metrics.csv`, `metrics.md`), figures, captures et grille `tests_systeme.csv`. |
| `report/rapport.md` | Modèle complet du rapport technique à compléter avec vos résultats réels. |
| `dataset/`, `models/` | Données et modèles privés, **exclus du dépôt Git** via `.gitignore`. |

## Installation

```powershell
cd mini-projet-gestes-main
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(Sous Linux/macOS : `source .venv/bin/activate`.)*

Dépendances installées :

```bash
pip install opencv-python numpy matplotlib scikit-image scikit-learn joblib
```

## Guide d'exécution étape par étape

### 1. Tester la calibration et comparer seuils / noyaux (phase 2)

```powershell
python preprocessing.py --camera 0
```

Touches : `b` = calibrer (ROI vide), `t` = seuil `T` (`15 / 30 / 50`),
`g` = noyau gaussien (`3×3 / 5×5`), `m` = noyau morphologique (`3×3 / 5×5`),
`c` = sauvegarder la grille de comparaison dans `results/`, `q` = quitter.

### 2. Lancer les tests unitaires sans webcam (phase 3)

```powershell
python -m unittest discover -s tests -v
```

### 3. Collecter et vérifier le dataset (phase 4)

Collecter au moins **50 images par geste**, **3 participants**, **2 sessions
minimum par participant** (soit **≥ 750 images** `64×64` binaires PNG) avec le
consentement des participants :

```powershell
python collect_data.py --participant participant_01 --session session1
python collect_data.py --participant participant_01 --session session2
python collect_data.py --participant participant_02 --session session1
python collect_data.py --participant participant_02 --session session2
python collect_data.py --participant participant_03 --session session1
python collect_data.py --participant participant_03 --session session2
```

Touches : `b` = calibrer, `1..5` = geste, `p` = participant, `n` = session,
`ESPACE` = capturer, `d` / `Retour` = supprimer la dernière capture, `q` = quitter.

Vérifier labels, formats, dimensions, binarité, sessions et effectifs :

```powershell
python collect_data.py --verify
python collect_data.py --verify --strict
```

Générer la visualisation HOG des cinq gestes :

```powershell
python features.py --dataset dataset --output results/hog_par_geste.png
```

### 4. Entraîner et comparer `M1` à `M4` (phase 5)

Séparation stricte : `participant_01` + `participant_02` (entraînement) et
`participant_03` (test, jamais utilisé pour régler les paramètres).

```powershell
python train.py
python evaluate.py --participant-test participant_03
```

Sorties générées dans `results/` : `metrics.csv`, `metrics.md`,
`confusion_matrix_M1..M4.png`, `hog_par_geste.png`, `erreurs_M4.png`, et
modèle final `M4` dans `models/final_model.joblib`.

### 5. Lancer l'application temps réel (phase 6)

```powershell
python app.py --model models/final_model.joblib --camera 0
```

Touches : `b` = calibrer/recalibrer (ROI vide), `s` = sauvegarder les captures
dans `results/`, `q` = quitter (affiche le FPS moyen mesuré).

Renseigner ensuite les essais réels dans `results/tests_systeme.csv` et
reporter les résultats vérifiés dans `report/rapport.md`.

## Confidentialité et Git

Les dossiers `dataset/participant_*/`, `models/*.joblib` et les caches Python
sont exclus par `.gitignore`. Vérifiez toujours `git status` avant un commit
afin de ne jamais publier de données personnelles ni de modèles volumineux.
