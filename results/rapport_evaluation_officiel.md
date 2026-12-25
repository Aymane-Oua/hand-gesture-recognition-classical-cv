# Évaluation officielle finale — participant_03

**Verdict : ÉVALUATION RÉUSSIE.**

Les quatre modèles sauvegardés ont été évalués sans réentraînement sur exactement 250 images réelles de P03. Aucun tuning, changement d’hyperparamètre ni sélection de modèle n’a été effectué. Ce verdict décrit le bon déroulement du protocole ; il ne constitue pas un seuil de qualité prédictive.

Début UTC : 2026-12-25T22:26:20.490591+00:00. Fin UTC : 2026-12-25T22:26:34.405941+00:00.

## Protocole et contrôles

- Quatre fichiers models/M1.joblib à models/M4.joblib chargés ; leurs SHA-256 correspondent exactement au rapport du training.
- Tous les modèles ont été entraînés exclusivement sur P01+P02, 671 images, cinq classes, seed 42 lorsque applicable. Inventaires d’entraînement et métadonnées vérifiés.
- Le dataset et le manifeste sont identiques à l’état figé au training. Leurs empreintes et les empreintes du code ont été vérifiées.
- Test exclusivement P03 : 250 chemins uniques, aucune intersection avec les chemins ou empreintes de fichiers du train, aucune image synthétique ou invalide.
- 50 PNG par geste, dont 25 en session1 et 25 en session2 ; dimensions 64×64, 2D uint8, binaires 0/255, non vides.
- Même code d’extraction et mêmes paramètres persistés qu’au training. Les PNG déjà segmentés sont utilisés directement, sans nouvelle segmentation, miroir, augmentation ou normalisation ajustée sur P03.
- Pixels : 4096 composantes float32 /255. HOG : 1764 composantes float32 ; 9 orientations, cellules (8,8), blocs (2,2), L2-Hys.
- Les méthodes fit des deux classes de modèles sont bloquées en mémoire pendant l’évaluation. 0 fit, 1000 appels predict, soit 250 par modèle. Aucun modèle ou source n’a été réécrit.

| Geste | session1 | session2 | Total test |
|---|---:|---:|---:|
| fist | 25 | 25 | 50 |
| one_finger | 25 | 25 | 50 |
| two_fingers | 25 | 25 | 50 |
| open_hand | 25 | 25 | 50 |
| thumbs_up | 25 | 25 | 50 |

## Comparaison des quatre configurations

| Modèle | Configuration figée | Accuracy | Precision macro | Recall macro | F1 macro | Correct / 250 | Temps moyen (ms/image) |
|---|---|---:|---:|---:|---:|---:|---:|
| M1 | Raw Pixels + KNN (k=5) | 0.6040 | 0.6345 | 0.6040 | 0.5786 | 151 | 19.3563 |
| M2 | Raw Pixels + SVM RBF (C=10, gamma=scale) | 0.6320 | 0.7240 | 0.6320 | 0.6097 | 158 | 2.1599 |
| M3 | HOG + KNN (k=5) | 0.6720 | 0.6670 | 0.6720 | 0.6657 | 168 | 9.5806 |
| M4 | HOG + SVM RBF (C=10, gamma=scale) | 0.6480 | 0.7230 | 0.6480 | 0.6472 | 162 | 3.0153 |

Les métriques sont dans [0,1]. Precision, Recall et F1 macro donnent le même poids aux cinq gestes ; zero_division=0. Toutes les classes sont présentes. Les matrices et leurs totaux ont été recoupés avec l’accuracy et les métriques par classe.

La comparaison est descriptive. Aucun modèle n’est retenu, remplacé ou réglé à partir de ces résultats. La configuration M4 prédéfinie dans config.py est inchangée ; aucun alias final_model.joblib n’a été créé.

### Temps d’inférence

Une seule passe de 250 images par modèle, dans l’ordre fixe des classes puis des noms triés. perf_counter_ns encadre pour chaque image extract_features puis predict, sans cache de features. La moyenne inclut donc l’extraction et la classification unitaires. Les bibliothèques natives sont limitées à un thread pour les quatre modèles ; cela ne modifie aucun hyperparamètre sauvegardé. Aucune optimisation ou répétition du benchmark guidée par les résultats.

Cette mesure exclut lecture disque, vérification PNG, caméra, segmentation RGB, affichage, stabilisation et écriture des rapports. Aucun échauffement n’a été exclu : les premiers appels sont inclus. Les temps dépendent de la machine et de sa charge ; ils ne mesurent pas la latence complète caméra→commande.

| Modèle | Moyenne (ms) | Médiane (ms) | P95 (ms) |
|---|---:|---:|---:|
| M1 | 19.3563 | 17.9204 | 26.8394 |
| M2 | 2.1599 | 1.9847 | 2.9253 |
| M3 | 9.5806 | 8.6971 | 13.8880 |
| M4 | 3.0153 | 2.5461 | 5.7185 |

## Analyse par classe et erreurs observées

### M1

| Geste réel | Precision | Recall | F1 | Correct / 50 | Erreurs |
|---|---:|---:|---:|---:|---:|
| fist | 0.7903 | 0.9800 | 0.8750 | 49 | 1 |
| one_finger | 0.7222 | 0.5200 | 0.6047 | 26 | 24 |
| two_fingers | 0.5111 | 0.4600 | 0.4842 | 23 | 27 |
| open_hand | 0.6875 | 0.2200 | 0.3333 | 11 | 39 |
| thumbs_up | 0.4615 | 0.8400 | 0.5957 | 42 | 8 |

Classe(s) avec le plus de faux négatifs : open_hand (39 erreurs sur 50 pour chacune).

Confusions non nulles, sous la forme geste réel → prédit :

- open_hand → thumbs_up : 19.
- two_fingers → thumbs_up : 16.
- one_finger → thumbs_up : 13.
- open_hand → two_fingers : 12.
- one_finger → two_fingers : 9.
- two_fingers → one_finger : 9.
- open_hand → fist : 8.
- thumbs_up → fist : 3.
- thumbs_up → open_hand : 3.
- one_finger → fist : 2.
- two_fingers → open_hand : 2.
- fist → thumbs_up : 1.
- thumbs_up → one_finger : 1.
- thumbs_up → two_fingers : 1.

[Matrice M1](confusion_matrix_M1.png)

![Matrice de confusion M1](confusion_matrix_M1.png)

Lignes = gestes réels ; colonnes = gestes prédits.

| Réel / Prédit | fist | one_finger | two_fingers | open_hand | thumbs_up |
|---|---:|---:|---:|---:|---:|
| fist | 49 | 0 | 0 | 0 | 1 |
| one_finger | 2 | 26 | 9 | 0 | 13 |
| two_fingers | 0 | 9 | 23 | 2 | 16 |
| open_hand | 8 | 0 | 12 | 11 | 19 |
| thumbs_up | 3 | 1 | 1 | 3 | 42 |

### M2

| Geste réel | Precision | Recall | F1 | Correct / 50 | Erreurs |
|---|---:|---:|---:|---:|---:|
| fist | 0.7143 | 1.0000 | 0.8333 | 50 | 0 |
| one_finger | 0.9500 | 0.3800 | 0.5429 | 19 | 31 |
| two_fingers | 0.7381 | 0.6200 | 0.6739 | 31 | 19 |
| open_hand | 0.7778 | 0.2800 | 0.4118 | 14 | 36 |
| thumbs_up | 0.4400 | 0.8800 | 0.5867 | 44 | 6 |

Classe(s) avec le plus de faux négatifs : open_hand (36 erreurs sur 50 pour chacune).

Confusions non nulles, sous la forme geste réel → prédit :

- open_hand → thumbs_up : 21.
- one_finger → thumbs_up : 20.
- open_hand → fist : 15.
- two_fingers → thumbs_up : 15.
- one_finger → two_fingers : 10.
- thumbs_up → fist : 4.
- two_fingers → open_hand : 3.
- one_finger → fist : 1.
- thumbs_up → open_hand : 1.
- thumbs_up → two_fingers : 1.
- two_fingers → one_finger : 1.

[Matrice M2](confusion_matrix_M2.png)

![Matrice de confusion M2](confusion_matrix_M2.png)

Lignes = gestes réels ; colonnes = gestes prédits.

| Réel / Prédit | fist | one_finger | two_fingers | open_hand | thumbs_up |
|---|---:|---:|---:|---:|---:|
| fist | 50 | 0 | 0 | 0 | 0 |
| one_finger | 1 | 19 | 10 | 0 | 20 |
| two_fingers | 0 | 1 | 31 | 3 | 15 |
| open_hand | 15 | 0 | 0 | 14 | 21 |
| thumbs_up | 4 | 0 | 1 | 1 | 44 |

### M3

| Geste réel | Precision | Recall | F1 | Correct / 50 | Erreurs |
|---|---:|---:|---:|---:|---:|
| fist | 0.8000 | 0.8800 | 0.8381 | 44 | 6 |
| one_finger | 0.6316 | 0.4800 | 0.5455 | 24 | 26 |
| two_fingers | 0.5870 | 0.5400 | 0.5625 | 27 | 23 |
| open_hand | 0.6667 | 0.6800 | 0.6733 | 34 | 16 |
| thumbs_up | 0.6500 | 0.7800 | 0.7091 | 39 | 11 |

Classe(s) avec le plus de faux négatifs : one_finger (26 erreurs sur 50 pour chacune).

Confusions non nulles, sous la forme geste réel → prédit :

- two_fingers → one_finger : 13.
- one_finger → two_fingers : 9.
- open_hand → two_fingers : 9.
- one_finger → open_hand : 7.
- fist → thumbs_up : 6.
- thumbs_up → open_hand : 6.
- two_fingers → thumbs_up : 6.
- one_finger → fist : 5.
- one_finger → thumbs_up : 5.
- open_hand → thumbs_up : 4.
- thumbs_up → fist : 4.
- two_fingers → open_hand : 4.
- open_hand → fist : 2.
- open_hand → one_finger : 1.
- thumbs_up → two_fingers : 1.

[Matrice M3](confusion_matrix_M3.png)

![Matrice de confusion M3](confusion_matrix_M3.png)

Lignes = gestes réels ; colonnes = gestes prédits.

| Réel / Prédit | fist | one_finger | two_fingers | open_hand | thumbs_up |
|---|---:|---:|---:|---:|---:|
| fist | 44 | 0 | 0 | 0 | 6 |
| one_finger | 5 | 24 | 9 | 7 | 5 |
| two_fingers | 0 | 13 | 27 | 4 | 6 |
| open_hand | 2 | 1 | 9 | 34 | 4 |
| thumbs_up | 4 | 0 | 1 | 6 | 39 |

### M4

| Geste réel | Precision | Recall | F1 | Correct / 50 | Erreurs |
|---|---:|---:|---:|---:|---:|
| fist | 0.5769 | 0.9000 | 0.7031 | 45 | 5 |
| one_finger | 0.8800 | 0.4400 | 0.5867 | 22 | 28 |
| two_fingers | 0.8485 | 0.5600 | 0.6747 | 28 | 22 |
| open_hand | 0.8286 | 0.5800 | 0.6824 | 29 | 21 |
| thumbs_up | 0.4810 | 0.7600 | 0.5891 | 38 | 12 |

Classe(s) avec le plus de faux négatifs : one_finger (28 erreurs sur 50 pour chacune).

Confusions non nulles, sous la forme geste réel → prédit :

- open_hand → thumbs_up : 15.
- one_finger → thumbs_up : 13.
- one_finger → fist : 12.
- thumbs_up → fist : 10.
- two_fingers → fist : 8.
- two_fingers → thumbs_up : 8.
- fist → thumbs_up : 5.
- open_hand → fist : 3.
- open_hand → two_fingers : 3.
- two_fingers → one_finger : 3.
- two_fingers → open_hand : 3.
- one_finger → two_fingers : 2.
- thumbs_up → open_hand : 2.
- one_finger → open_hand : 1.

[Matrice M4](confusion_matrix_M4.png)

![Matrice de confusion M4](confusion_matrix_M4.png)

Lignes = gestes réels ; colonnes = gestes prédits.

| Réel / Prédit | fist | one_finger | two_fingers | open_hand | thumbs_up |
|---|---:|---:|---:|---:|---:|
| fist | 45 | 0 | 0 | 0 | 5 |
| one_finger | 12 | 22 | 2 | 1 | 13 |
| two_fingers | 8 | 3 | 28 | 3 | 8 |
| open_hand | 3 | 0 | 3 | 29 | 15 |
| thumbs_up | 10 | 0 | 0 | 2 | 38 |

### Lecture transversale et limites

Nombre de faux négatifs cumulés sur les quatre configurations (200 décisions par geste, sur les mêmes 50 images et non 200 observations indépendantes) :

| Geste | Erreurs cumulées / 200 décisions |
|---|---:|
| open_hand | 112 |
| one_finger | 109 |
| two_fingers | 91 |
| thumbs_up | 37 |
| fist | 12 |

Les deux classes cumulant le plus de faux négatifs sont open_hand (112/200 décisions) et one_finger (109/200), suivies de two_fingers (91/200). La confusion open_hand → thumbs_up représente 59 décisions sur les quatre configurations ; one_finger → thumbs_up en représente 51, et two_fingers → thumbs_up 45. Pour open_hand, le rappel varie de 0,22 à 0,68 ; pour one_finger, de 0,38 à 0,52. En comparaison descriptive à classificateur fixé, HOG augmente l’accuracy de 6,8 points pour KNN (M3 − M1) et de 1,6 point pour SVM (M4 − M2). Ces observations ne sont utilisées pour aucune sélection ou modification.

Les confusions quantifient les erreurs de classification constatées ; elles ne prouvent pas qu’un label est faux ou qu’une segmentation est défectueuse. Aucune nouvelle décision de relabellisation ou de qualité visuelle n’est inférée automatiquement. Les formes binaires, l’angle de la main et les différences entre personnes ou sessions sont des causes possibles, dont l’attribution causale demanderait une étude distincte.

Un seul participant de test limite la portée de généralisation à d’autres personnes et lieux. Les images successives d’une session peuvent être corrélées. Cette évaluation porte sur cinq gestes avec main présente ; elle ne mesure pas le rejet no_hand ni les fausses détections sur une webcam.

Ces scores de P03 constituent l’évaluation finale indépendante du protocole figé. Ils ne doivent pas servir à régler les hyperparamètres, choisir un modèle, remplacer des images ou répéter des cycles d’amélioration sur ce même test. Une évolution ultérieure doit disposer d’une validation distincte et d’un nouveau test indépendant.

## Intégrité et livrables

| Modèle | SHA-256 avant/après |
|---|---|
| M1 | 501c32a4da158e8be1a0fd6fe3b1373b4b9b0ff0b7d7d3abac637370cc38bf60 |
| M2 | 4ecce8b1cde26f7da3747aed72d1f81aad4f929900d5942cd4dc834613c2c91b |
| M3 | 95098202e93bd7a5d12142a10c393123f6fb39081c51be9442754ba04aa25377 |
| M4 | 7278e143cbb4e47c915f19fc19552c684e2a9eb2f271d1f58d11de9f038126fe |

Dataset, manifeste inclus : e083130cd002ba4910be3bda2e00cfb0eafc348ca7854e426065ccc7247883f4.

Manifeste : 813d04b5a2d05760d4e9f6133a6759dbaf3d89a0bb30a6a834742dc55c7372f3.

Toutes les empreintes des fichiers préexistants ont été comparées avant/après. Seuls les livrables de cette évaluation ont été créés.

- [Comparaison des modèles CSV](comparaison_modeles.csv).
- [Prédictions individuelles et durées, 1000 lignes](predictions_evaluation_officiel.csv).
- [Métadonnées, inventaire P03 et matrices numériques](evaluation_officielle_metadata.json).

Environnement : Windows-11-10.0.26300-SP0. Versions : {"python": "3.14.0", "numpy": "2.5.5", "opencv": "5.1.0", "scikit-learn": "1.10.0", "scikit-image": "0.26.0", "joblib": "1.6.0"}.

Avertissements d’exécution : quatre FutureWarning de scikit-learn, un par calcul des métriques par classe, annonçant le changement futur de la valeur par défaut average=None vers average='binary'. Aucun impact sur les résultats de cette exécution : cinq valeurs par classe ont été obtenues et les métriques macro utilisent explicitement average='macro'. Les assertions de cohérence entre matrices et métriques ont réussi. Aucun avertissement de prédiction ni erreur d’exécution.

**ÉVALUATION RÉUSSIE.** Aucun entraînement ni modification du modèle, dataset, manifeste ou code source.
