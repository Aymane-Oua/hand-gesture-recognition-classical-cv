# Hand Gesture Recognition — vision classique

Projet universitaire de reconnaissance de gestes de la main en temps réel avec Python, OpenCV, HOG, KNN et SVM. Le projet compare quatre configurations sur une séparation par participant, puis associe les gestes reconnus aux commandes d’un diaporama.

**État officiel :** 921 images réelles ; entraînement sur 671 images P01 + P02 ; évaluation finale sur 250 images P03. Les résultats sont archivés et ne servent pas au tuning. Aucun réseau de neurones, MediaPipe, YOLO ou détecteur préentraîné n’est utilisé.

## Objectifs et gestes

- Segmenter une main par différence avec un arrière-plan calibré.
- Comparer pixels bruts et HOG avec KNN et SVM.
- Mesurer la généralisation à un participant tenu à l’écart de l’apprentissage.
- Déclencher des commandes stabilisées dans une application OpenCV.

| Label | Geste | Commande |
|---|---|---|
| `fist` | Poing fermé | Pause |
| `one_finger` | Index levé | Sélectionner |
| `two_fingers` | Index et majeur levés | Suivant |
| `open_hand` | Main ouverte | Lecture |
| `thumbs_up` | Pouce levé | Valider |

L’absence de main est gérée par le seuil d’aire de segmentation : aucune commande n’est produite et l’historique est réinitialisé. Ce cas n’est pas une sixième classe apprise.

## Pipeline

```text
Webcam 640×480, miroir
  → ROI centrée 300×300, extraite avant annotation
  → niveaux de gris + flou gaussien 5×5
  → différence absolue avec le fond calibré
  → seuillage T=30
  → ouverture puis fermeture, noyau elliptique 5×5
  → plus grand contour d’aire ≥ 2500
  → masque isolé par bitwise_and
  → silhouette binaire 64×64, ratio conservé, centrage, INTER_NEAREST
  → pixels bruts (4096) ou HOG (1764)
  → KNN ou SVM
  → fenêtre temporelle de 5 images, majorité ≥ 3
  → commande unique jusqu’au retrait de la main
```

Technologies : Python, OpenCV, NumPy, scikit-image, scikit-learn, Matplotlib et joblib.

## Organisation

```text
.
├── app.py                     # Application temps réel
├── collect_data.py            # Collecte, transactions et vérification
├── config.py                  # Paramètres partagés
├── dataset_provenance.py       # Provenance et validation des PNG
├── preprocessing.py           # Segmentation et normalisation
├── segmentation_diagnostics.py # Observation visuelle optionnelle
├── features.py                # Pixels et HOG
├── train.py                   # CLI historique : entraînement + évaluation
├── evaluate.py                # Évaluation d’un modèle sauvegardé
├── inspect_dataset.py         # Galerie locale d’inspection
├── tests/                     # 79 méthodes de test identifiées
├── docs/                      # Architecture, protocole et préparation Git
├── results/                   # Rapports officiels, métriques et matrices
├── models/                    # M1–M4 et documentation
├── dataset/                   # 921 silhouettes réelles et provenance.csv
├── metadata/                  # Empreintes et provenance de publication
├── .gitattributes             # Git LFS limité à la vidéo
├── .gitignore
├── README.md
└── requirements.txt
```

Les modules restent à la racine : leurs imports, les tests et les chemins relatifs utilisent cette organisation. Toutes les commandes suivantes s’exécutent depuis le dossier contenant `config.py` et `dataset/`. Le corpus réel et les quatre modèles accompagnent le code. Les captures de diagnostic et les images synthétiques restent exclues.

## Installation sous Windows


L’exécution officielle a utilisé Python **3.14.0**. Les versions des bibliothèques sont conservées dans les rapports ; `requirements.txt` contient les dépendances directes sans verrouillage de versions.

```powershell
git clone https://github.com/Aymane-Oua/hand-gesture-recognition-classical-cv.git
cd hand-gesture-recognition-classical-cv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
```

Si l’activation PowerShell est indisponible, utiliser directement `.\.venv\Scripts\python.exe` à la place de `python`. La collecte et l’application demandent une webcam et une session graphique ; les tests utilisent des images synthétiques temporaires et une webcam simulée. Les quatre fichiers de `tests/` contiennent **79 méthodes de test**. Les **79 tests ont été réexécutés avec succès** lors de la préparation de cette publication. Ils ne constituent pas un test matériel de la webcam.

## Dataset et collecte

Le dataset officiel contient **921 images réelles**, organisées en cinq dossiers de gestes par participant. Chaque image admissible est un PNG 2D uint8, binaire 0/255, non vide, de dimensions 64×64.

| Participant | Affectation | session1 | session2 | Session inconnue | Total |
|---|---|---:|---:|---:|---:|
| P01 | Train | 125 | 125 | 102 | 352 |
| P02 | Train | 194 | 125 | 0 | 319 |
| P03 | Test final | 125 | 125 | 0 | 250 |
| **Total** | | **444** | **375** | **102** | **921** |

Les exigences officielles sont au moins 50 images par geste/participant et deux sessions par participant. L’objectif d’organisation de 25 images par geste/session est également atteint : **30/30 quotas**. Les 102 images P01 sans session prouvée restent au train, sans session inventée. Les 250 images synthétiques présentes localement sont exclues du corpus officiel.

Le dépôt inclut les 921 silhouettes réelles et `dataset/provenance.csv`, limité aux mêmes 921 fichiers. Les champs de provenance et les sessions inconnues sont conservés. Les 250 images synthétiques présentes dans la copie de travail locale restent exclues de Git. La sélection publique des PNG est explicite dans `.gitignore`. Une nouvelle collecte nécessitera une révision volontaire de cette sélection avant publication.

Les empreintes des images, du manifeste, des modèles figurent dans [metadata/sha256_publication.csv](metadata/sha256_publication.csv). La [provenance de publication](metadata/provenance_publication.json) relie le manifeste public au manifeste original. Les métadonnées d’entraînement conservent l’empreinte du manifeste utilisé à cette époque, qui comprenait aussi les lignes synthétiques exclues du fit.

Pour constituer un nouveau corpus, par exemple :

```powershell
python collect_data.py --participant participant_01 --session session1 --gesture fist
python collect_data.py --participant participant_01 --session session2 --gesture fist
```

Les choix de participant sont `participant_01`, `participant_02`, `participant_03` ; les sessions sont `session1` et `session2`. Reprendre la même commande conserve les compteurs et évite l’écrasement. Le collecteur bloque les nouvelles prises quand le geste/session atteint 25 images valides.

Touches : `b` calibre le fond avec la ROI vide ; `1..5` choisit un geste ; `p` change de participant ; `n` change de session ; `Espace` capture ; `d` annule uniquement une nouvelle capture de l’exécution et du participant/session actifs ; `q` quitte. Chaque enregistrement validé reçoit immédiatement une entrée de manifeste.

Pour un contrôle en lecture seule :

```powershell
python -B -c "from collect_data import verify_dataset; r = verify_dataset('dataset'); print('Images reelles:', r['total_valid']); print('Complet:', r['meets_targets']); print('Erreurs:', r['errors'])"
```

Le CLI `python collect_data.py --verify --strict` existe aussi, mais **réécrit le manifeste et produit des rapports**. Il ne convient pas à un audit strictement en lecture seule du corpus figé.

Une galerie locale peut être produite par `python inspect_dataset.py --dataset dataset --output results/inspection_gallery.html`. Elle utilise les images du dataset ; ses décisions sont destinées à l’inspection humaine, sans correction automatique des silhouettes.

## Entraînement des quatre configurations

| Modèle | Représentation | Classificateur | Paramètres |
|---|---|---|---|
| M1 | Pixels bruts, 4096 | KNN | `n_neighbors=5` |
| M2 | Pixels bruts, 4096 | SVM RBF | `C=10, gamma='scale'` |
| M3 | HOG, 1764 | KNN | `n_neighbors=5` |
| M4 | HOG, 1764 | SVM RBF | `C=10, gamma='scale'` |

HOG : 9 orientations, cellules 8×8, blocs 2×2, normalisation L2-Hys. Seed 42 lorsque applicable. Le prétraitement est partagé via `config.py` et `preprocessing.py` ; l’apprentissage consomme les silhouettes déjà segmentées.

L’entraînement officiel archivé a été réalisé en phase **fit uniquement**, puis les quatre modèles ont été sauvegardés séparément sous `models/M1.joblib` à `models/M4.joblib`. La procédure et les métadonnées sont dans le [rapport d’entraînement](results/rapport_entrainement_officiel.md). P03 n’a participé à aucun fit, tuning ou choix de modèle.

**Comportement du CLI actuel :** `train.py` entraîne les quatre configurations, puis les évalue automatiquement sur le participant test ; il sauvegarde uniquement M4 dans `final_model.joblib`. Il n’expose pas de mode fit-only sauvegardant les quatre modèles. Les deux phases officielles séparées ont été orchestrées avec les fonctions existantes, sans nouveau point d’entrée CLI.

Commande réelle du workflow historique, pour une reproduction distincte autorisée :

```powershell
python train.py --mode official --participants-train participant_01 participant_02 --participant-test participant_03 --results results/reproduction --models-dir models/reproduction
```

Cette commande lance aussi l’évaluation ; elle n’est pas à exécuter pour régler les modèles sur les résultats finaux de P03. Les sous-dossiers de reproduction évitent d’écraser les livrables officiels.

## Évaluation officielle

Les quatre modèles sauvegardés ont été évalués sur **250 images de P03**, soit 50 par geste et 25 par geste/session. Aucun réentraînement, tuning ou choix de modèle n’a été effectué.

| Modèle | Accuracy | Precision macro | Recall macro | F1 macro | Temps moyen (ms/image) |
|---|---:|---:|---:|---:|---:|
| M1 | 60,40 % | 63,45 % | 60,40 % | 57,86 % | 19,36 |
| M2 | 63,20 % | 72,40 % | 63,20 % | 60,97 % | 2,16 |
| M3 | 67,20 % | 66,70 % | 67,20 % | 66,57 % | 9,58 |
| M4 | 64,80 % | 72,30 % | 64,80 % | 64,72 % | 3,02 |

Le temps inclut l’extraction des features et une prédiction unitaire sur silhouette, avec les pools natifs limités à un thread. Il exclut caméra, lecture disque, segmentation, affichage et stabilisation. Les scores sont descriptifs et ne servent pas à sélectionner une configuration.

- [Rapport final et analyse des erreurs](results/rapport_evaluation_officiel.md).
- [Comparaison CSV](results/comparaison_modeles.csv).
- Matrices de confusion : [M1](results/confusion_matrix_M1.png), [M2](results/confusion_matrix_M2.png), [M3](results/confusion_matrix_M3.png), [M4](results/confusion_matrix_M4.png).
- [Prédictions individuelles](results/predictions_evaluation_officiel.csv).
- [Métadonnées d’évaluation publiables](docs/metadata_evaluation_publiques.json).

La commande minimale valide est `python evaluate.py --model models/M4.joblib`. Elle utilise P03 par défaut et écrit dans `results/` par défaut. Pour conserver les résultats officiels, utiliser un dossier de reproduction distinct :

```powershell
python evaluate.py --model models/M4.joblib --participant-test participant_03 --results results/reproduction/M4
```

Il affiche les métriques et génère une matrice ainsi que des exemples d’erreurs. Le tableau officiel des quatre modèles reste celui archivé ci-dessus ; il n’est pas remplacé par une nouvelle exécution.

## Application temps réel

M3 est utilisé par défaut, avec le fichier `models/M3.joblib` inclus dans le dépôt :

```powershell
python app.py --camera 0
```

Retirer la main et appuyer sur `b` pour calibrer le fond. `s` enregistre les vues de diagnostic locales ; `q` quitte. Le collecteur et l’application partagent miroir, ROI, segmentation et extraction des features. Les paramètres du bundle sont utilisés par défaut ; les surcharges CLI peuvent changer le comportement.

Les quatre modèles restent sélectionnables, par exemple avec `--model models/M4.joblib`. Le choix de M3 pour l’application a été demandé après consultation des résultats P03 : ces résultats archivés restent inchangés et ne sont pas une nouvelle évaluation indépendante du choix effectué.

La résolution réelle est affichée, les échecs de lecture sont bornés et les captures sont créées sans écrasement. Les tests de l’application et du diagnostic utilisent une caméra simulée ; aucun essai physique n’est revendiqué par ces tests.

### Diagnostic visuel de segmentation

Pendant l’exécution, appuyer sur **`d`** pour activer ou désactiver le diagnostic sans redémarrer. Les calculs supplémentaires et les deux fenêtres de diagnostic sont désactivés au lancement. Calibrer le fond avec **`b`**, main retirée de la ROI.

La grille montre neuf panneaux : ROI originale, fond calibré en niveaux de gris filtrés, différence absolue, masque après threshold, opening, closing, tous les contours externes du masque final, candidat retenu avec sa Bounding Box et silhouette finale 64×64. Les bandeaux sont séparés des vignettes.

Les mesures indiquent l’état de calibration, le seuil de différence, l’aire minimale, l’aire retenue, le nombre de contours avant/après morphologie, les pixels blancs et les valeurs uniques des masques. Un rejet est expliqué : fond absent, aucun contour, aire insuffisante ou silhouette absente/vide.

Une seconde fenêtre donne **tous** les contours externes des trois masques (brut, opening, closing), avec leurs aires et leurs boîtes `(x, y, largeur, hauteur)` dans la ROI. Utiliser **`[`** et **`]`** pour changer de page. Les identifiants sont locaux à chaque trame et étape, sans suivi temporel. L’astérisque marque le candidat choisi ; il peut rester rejeté si son aire est insuffisante.

L’opening est recalculé à partir du masque brut avec le même noyau, uniquement pour observation. Le closing, la sélection et la silhouette affichés viennent du résultat original : le diagnostic ne change aucun seuil, paramètre ou choix de contour. Le mode actif ajoute un coût d’affichage et ne sert pas à mesurer les performances du mode normal.

Sans calibration ou pendant une erreur de lecture, le diagnostic l’indique explicitement et ne présente pas les anciens masques comme une nouvelle mesure. **`b`**, **`s`** et **`q`** gardent leur comportement. La touche `s` sauvegarde toujours les vues habituelles ; ce mode n’enregistre pas automatiquement les fenêtres de diagnostic ni les données intermédiaires.

Les quatre modèles sont inclus dans le dépôt. Voir [models/README.md](models/README.md) pour leurs caractéristiques et leurs empreintes. Charger uniquement des fichiers joblib provenant d’une source de confiance.

## Limites

- Segmentation sensible à l’éclairage, au déplacement de caméra, aux ombres et aux objets du fond.
- Résultats limités à un seul participant test ; ils ne garantissent pas la généralisation à d’autres personnes ou lieux.
- Confusions importantes sur `open_hand` et `one_finger`, notamment vers `thumbs_up`.
- Le rejet « aucune main » repose sur la segmentation, sans classe négative apprise.
- Les paramètres historiques de segmentation ne sont pas enregistrés pour chaque ancienne capture.
- Dépendances non verrouillées ; versions de l’exécution officielle dans les rapports.
- Le CLI historique combine fit et évaluation et ne reproduit pas à lui seul les quatre sauvegardes séparées de la phase officielle.
- Le jeu final P03 doit rester hors des cycles de tuning. Toute évolution guidée par ses scores nécessite une nouvelle validation et un nouveau test indépendant.

## Documentation, équipe et accès

- [Index de documentation](docs/README.md).
- [Architecture et chemins](docs/architecture.md).
- [Protocole scientifique et résultats](docs/protocole.md).
- [Audit de préparation GitHub](docs/preparation_github.md).
- Réalisé par : **Ouabdelmoumen Aymane** et **Trougouty Ilyass**.
- Établissement : **ENIAD — École Nationale de l'Intelligence Artificielle et du Digital**.
- Filière : **Ingénierie de l'Intelligence Artificielle**.
- Professeur : **Pr. Ali EL Habchi**.
- Année universitaire : **2026–2027**.
- Le rapport académique est conservé localement pour une remise séparée via Google Classroom.
- Dépôt : [Aymane-Oua/hand-gesture-recognition-classical-cv](https://github.com/Aymane-Oua/hand-gesture-recognition-classical-cv).

Aucun fichier de licence n’est actuellement fourni ; les conditions de redistribution du code restent à préciser. L’équipe a autorisé la publication des images et silhouettes utiles à la documentation et aux résultats. La présente préparation inclut les 921 silhouettes réelles et les quatre modèles officiels pour leur publication demandée par l’équipe.

## Politique Git

Le dépôt publie le code, les tests, la documentation technique, les résultats expérimentaux, les CSV, les matrices de confusion et les aperçus de silhouettes autorisés. Le rapport académique complet (MD, DOCX et PDF) est réservé à la remise via Google Classroom et ne doit pas être ajouté à un commit GitHub. Les 921 images réelles, leur manifeste et M1–M4 sont autorisés explicitement par `.gitignore`. Les synthétiques, environnements, secrets locaux, captures de diagnostic, sauvegardes et audits internes restent ignorés. La démonstration vidéo reste locale.

Les rapports historiques restent inchangés. Leurs liens vers des images privées peuvent ne pas fonctionner sur GitHub. Les documents contenant des chemins personnels restent locaux ; une copie d’évaluation sans chemins machine est fournie dans `docs/`. Les détails de la sélection sont dans l’audit Git.

L’aperçu historique `results/preliminary_erreurs_M4.png` est conservé dans le dépôt avec l’autorisation de l’équipe. Il illustre une exploration préliminaire et ne doit pas être confondu avec les résultats officiels sur P03. L’historique existant est préservé.
