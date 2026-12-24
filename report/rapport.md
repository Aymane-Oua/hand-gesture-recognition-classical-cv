# Rapport technique — Reconnaissance de gestes de la main en temps réel

> **Consigne de dépôt** : ce rapport technique est le **seul livrable à déposer**
> dans le devoir prévu. Chaque membre du groupe dépose individuellement une
> copie identique de ce même rapport. Date limite : semaine des examens finaux.
> Aucune soutenance ni vidéo de démonstration n'est demandée.
>
> Remplacez chaque mention `[À COMPLÉTER]` uniquement par des données réelles
> vérifiées (exécutions, captures, noms et liens). Supprimez ensuite cet encadré
> avant l'export final (PDF/DOCX).

---

## 1. Informations générales et accès au projet

- **Établissement / Module** : `[À COMPLÉTER]`
- **Date de remise** : `[À COMPLÉTER]`
- **Membres du groupe (noms et prénoms)** :
  - `[À COMPLÉTER — Nom Prénom 1]`
  - `[À COMPLÉTER — Nom Prénom 2]`
  - `[À COMPLÉTER — Nom Prénom 3]`
  *(Adaptez le nombre de lignes au groupe réel.)*
- **Lien du dépôt Git** *(code, `requirements.txt`, `README.md`)* : `[À COMPLÉTER]`
- **Lien privé d'accès au dataset et aux modèles sauvegardés (`models/final_model.joblib`)** : `[À COMPLÉTER]`

---

## 2. Objectif et contraintes respectées

L'objectif est de reconnaître cinq gestes de la main (ainsi que l'absence de
main) à partir d'un flux webcam et de déclencher les commandes d'un diaporama,
en utilisant exclusivement des méthodes classiques de vision par ordinateur et
de Machine Learning (`opencv-python`, `numpy`, `matplotlib`, `scikit-image`,
`scikit-learn`, `joblib`). Aucun détecteur préentraîné ni réseau de neurones
(MediaPipe, YOLO, CNN) n'a été utilisé.

| Label | Geste | Commande |
|---|---|---|
| `fist` | Poing fermé | Pause |
| `one_finger` | Index levé | Sélectionner |
| `two_fingers` | Index et majeur levés | Suivant |
| `open_hand` | Main ouverte, doigts écartés | Lecture |
| `thumbs_up` | Pouce levé | Valider |
| *(aucune main)* | Aucun contour `>= 2 500 px²` | Aucune commande, historique réinitialisé |

**Conditions de prise de vue** : caméra fixe, arrière-plan stable et contrasté,
une seule main dans la ROI, poignet visible, avant-bras occupant le moins de
place possible.

---

## 3. Chaîne de traitement et choix de paramètres

```text
Webcam (640×480, effet miroir identique partout)
  → ROI carrée 300×300 (extraction .copy() avant annotation)
  → niveaux de gris + filtre gaussien
  → différence absolue avec l'arrière-plan calibré (touche b)
  → seuillage binaire (seuil T)
  → ouverture puis fermeture morphologiques (noyau elliptique)
  → plus grand contour externe + bitwise_and avec le masque nettoyé
  → normalisation 64×64 (ratio conservé, INTER_NEAREST, copyMakeBorder noir)
  → pixels bruts (4 096) ou HOG (1 764)
  → k-NN ou SVM
  → stabilisation deque(maxlen=5) + Counter (majorité ≥ 3)
  → déclenchement unique de la commande
```

### Paramètres retenus et justification

| Étape | Paramètre (`config.py`) | Valeur retenue | Commentaire / comparaison |
|---|---|---|---|
| Acquisition | Résolution / miroir | `640×480`, `MIRROR_FRAME=True` | Identique en collecte, évaluation et temps réel. |
| ROI | Taille | `300×300` centrée `(170,90)-(470,390)` | Extraite avec `.copy()` avant tout dessin. |
| Flou gaussien | Noyau | `[À COMPLÉTER — ex. 5×5 retenu après comparaison 3×3 vs 5×5]` | Même noyau appliqué au fond et à chaque frame. |
| Seuillage | Seuil `T` | `[À COMPLÉTER — ex. 30 retenu après comparaison 15 / 30 / 50]` | `T` trop bas : bruit ; `T` trop haut : doigts rognés. |
| Morphologie | Noyau elliptique | `[À COMPLÉTER — ex. 5×5 ou 3×3]` | Ouverture (parasites) puis fermeture (trous). |
| Contour | Aire minimale | `2 500 px²` (ajustable) | En dessous : affichage « Aucune main ». |
| Normalisation | Taille / interpolation | `64×64`, `INTER_NEAREST` | Préserve le ratio et la binarité stricte `{0, 255}`. |
| Pixels bruts | Dimension | `4 096` valeurs dans `[0, 1]` | Représentation de référence (baseline). |
| HOG | Paramètres `skimage` | `9` orientations, cellules `8×8`, blocs `2×2`, `L2-Hys` | Dimension vérifiée : `7 × 7 × 4 × 9 = 1 764`. |

### Comparaison expérimentale des seuils et noyaux

> *Comment remplacer* : exécutez `python preprocessing.py --camera 0`, appuyez
> sur `b` (ROI vide), placez une main ouverte, appuyez sur `c` et insérez
> `results/comparaison_seuils_noyaux.png`.

- **Figure** : `[À COMPLÉTER — insérer results/comparaison_seuils_noyaux.png]`
- **Observation** : `[À COMPLÉTER — décrire l'effet de T=15/30/50 et des noyaux 3×3 vs 5×5 sur les doigts et les espaces inter-doigts]`

---

## 4. Constitution du dataset et protocole expérimental

- **Consentement des participants** : `[À COMPLÉTER — confirmer l'accord explicite de tous les participants et l'accès privé]`
- **Effectifs réels vérifiés** *(commande : `python collect_data.py --verify --strict`)* :

| Participant | Sessions distinctes | `fist` | `one_finger` | `two_fingers` | `open_hand` | `thumbs_up` | Total |
|---|---|---|---|---|---|---|---|
| `participant_01` (train) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| `participant_02` (train) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| `participant_03` (test) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| **Total** | — | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |

- **Séparation stricte** : `participant_01` + `participant_02` pour
  l'entraînement (`[À COMPLÉTER]` images) ; `participant_03` réservé au test
  (`[À COMPLÉTER]` images). Le participant de test n'a servi à aucun réglage.
- **Anti-doublon** : délai minimal `0,4 s` et différence minimale `2 %` de
  pixels entre captures consécutives d'une même classe/session.

---

## 5. Visualisations HOG et résultats comparatifs (`M1` à `M4`)

### 5.1 Visualisations HOG des cinq gestes

> *Comment remplacer* : après `python features.py --dataset dataset` (ou
> `python train.py`), insérez `results/hog_par_geste.png`.

- `[À COMPLÉTER — insérer results/hog_par_geste.png]`

### 5.2 Tableau comparatif sur le participant de test (`participant_03`)

> *Comment remplacer* : copiez le tableau généré dans `results/metrics.md`
> après l'exécution réelle de `python train.py`.

| Modèle | Caractéristiques | Classificateur | Accuracy | Précision macro | Rappel macro | F1 macro | Temps moyen (ms/img) |
|---|---|---|---|---|---|---|---|
| `M1` | `pixels` (4 096) | k-NN (`k=5`) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| `M2` | `pixels` (4 096) | SVM RBF (`C=10`, `gamma="scale"`) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| `M3` | `hog` (1 764) | k-NN (`k=5`) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| `M4` *(final)* | `hog` (1 764) | SVM RBF (`C=10`, `gamma="scale"`) | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |

### 5.3 Matrices de confusion et exemples mal classés

> *Comment remplacer* : insérez les cinq images générées dans `results/`.

- `M1` : `[À COMPLÉTER — results/confusion_matrix_M1.png]`
- `M2` : `[À COMPLÉTER — results/confusion_matrix_M2.png]`
- `M3` : `[À COMPLÉTER — results/confusion_matrix_M3.png]`
- `M4` : `[À COMPLÉTER — results/confusion_matrix_M4.png]`
- Exemples mal classés par `M4` : `[À COMPLÉTER — results/erreurs_M4.png]`

### 5.4 Analyse factorielle et explication des erreurs

> *Comment remplacer* : reprenez les deltas affichés dans `results/metrics.md`.

- **Effet des caractéristiques (HOG vs pixels bruts)** : `[À COMPLÉTER — comparer M3−M1 et M4−M2]`
- **Effet du classificateur (SVM vs k-NN)** : `[À COMPLÉTER — comparer M2−M1 et M4−M3]`
- **Explication des erreurs observées sur `erreurs_M4.png`** : `[À COMPLÉTER — paires de gestes confondues, posture, éclairage, segmentation]`

---

## 6. Captures des étapes de traitement et de reconnaissance temps réel

> *Comment remplacer* : dans `python app.py`, appuyez sur `s` pour chaque cas
> afin d'enregistrer les planches dans `results/`.

### 6.1 Étapes de traitement

Planche regroupant : ROI, différence avec l'arrière-plan, masque avant et après
morphologie, contour retenu et silhouette normalisée `64×64`.

- `[À COMPLÉTER — insérer results/capture_<geste>_<date>.png]`

### 6.2 Détection et reconnaissance des cinq gestes + absence de main

| Cas | Capture (`results/`) | Commande attendue | Observation |
|---|---|---|---|
| `fist` | `[À COMPLÉTER]` | Pause | `[À COMPLÉTER]` |
| `one_finger` | `[À COMPLÉTER]` | Sélectionner | `[À COMPLÉTER]` |
| `two_fingers` | `[À COMPLÉTER]` | Suivant | `[À COMPLÉTER]` |
| `open_hand` | `[À COMPLÉTER]` | Lecture | `[À COMPLÉTER]` |
| `thumbs_up` | `[À COMPLÉTER]` | Valider | `[À COMPLÉTER]` |
| Absence de main | `[À COMPLÉTER]` | Aucune (`Aucune main`, classificateur non appelé) | `[À COMPLÉTER]` |

---

## 7. Tests du système complet, FPS et limites

### 7.1 Résultats des essais temps réel

> *Comment remplacer* : complétez `results/tests_systeme.csv` puis reportez le
> tableau et le taux de réussite global (les échecs de segmentation comptent
> comme des erreurs du système complet).

| Condition | Participant | Geste attendu | Geste reconnu | Commentaire |
|---|---|---|---|---|
| Standard | `participant_01` (connu) | `fist` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_01` (connu) | `one_finger` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_01` (connu) | `two_fingers` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_01` (connu) | `open_hand` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_01` (connu) | `thumbs_up` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_03` (inconnu) | `fist` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_03` (inconnu) | `one_finger` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_03` (inconnu) | `two_fingers` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_03` (inconnu) | `open_hand` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Standard | `participant_03` (inconnu) | `thumbs_up` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Légère rotation | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Variation de distance | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Changement d'éclairage | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Nouvel arrière-plan après recalibration | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |
| Absence de main | `[À COMPLÉTER]` | `Aucune main` | `[À COMPLÉTER]` | `[À COMPLÉTER]` |

### 7.2 Performance mesurée

- **Matériel utilisé** *(CPU, OS, webcam)* : `[À COMPLÉTER]`
- **FPS moyen mesuré** *(affiché par `app.py` à la fermeture)* : `[À COMPLÉTER]`
- **Temps moyen d'inférence `M4`** *(extraction + prédiction, `results/metrics.md`)* : `[À COMPLÉTER]`

### 7.3 Limites observées et pistes d'amélioration

- `[À COMPLÉTER — sensibilité aux ombres / variations d'éclairage / exposition automatique webcam]`
- `[À COMPLÉTER — sensibilité à la présence de l'avant-bras ou aux grandes rotations]`
- `[À COMPLÉTER — pistes classiques possibles : modélisation de fond adaptative, ajout de sessions/participants, validation croisée Leave-One-Participant-Out]`

---

## 8. Vérifications logicielles effectuées

- **Tests unitaires automatisés** : `python -m unittest discover -s tests -v` —
  **17 tests exécutés, OK** (acquisition/ROI, flou, morphologie, extraction
  `bitwise_and`, aire minimale, normalisation `64×64`, pixels bruts, HOG,
  alignement des matrices, visualisation HOG, collecte/anti-doublon/vérification,
  métriques et export CSV/Markdown, résolution des paramètres, stabilisation et
  commandes du diaporama).
- **Contrôle de confidentialité Git** : `.gitignore` exclut
  `dataset/participant_*/`, `models/*.joblib`, `.venv/` et `__pycache__/`.
