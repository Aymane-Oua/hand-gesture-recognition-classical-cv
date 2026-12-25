# Rapport d’entraînement officiel — fit uniquement

**Verdict : TRAINING RÉUSSI.**

Quatre modèles entraînés et sauvegardés, chacun sur les mêmes 671 images réelles : P01 352 et P02 319. Aucun PNG de P03 décodé ou transformé en features ; aucun fit, tuning, sélection ou calcul de métrique sur P03. Aucun predict exécuté. Les empreintes de P03 ont uniquement été lues pour contrôler la préservation de l’ensemble du dataset.

Début UTC : 2026-12-25T22:22:39.518357+00:00. Fin UTC : 2026-12-25T22:22:48.935653+00:00.

## Données et caractéristiques

| Geste | P01 | P02 | Total train |
|---|---:|---:|---:|
| fist | 100 | 55 | 155 |
| one_finger | 50 | 58 | 108 |
| two_fingers | 72 | 67 | 139 |
| open_hand | 50 | 89 | 139 |
| thumbs_up | 80 | 50 | 130 |

Pixels bruts : matrice **(671, 4096)**, float32 dans [0,1], division par 255.

HOG : matrice **(671, 1764)**, float32, orientations=9, pixels_per_cell=(8,8), cells_per_block=(2,2), block_norm=L2-Hys.

Toutes les images utilisées sont des PNG 64×64 2D uint8, binaires 0/255 et non vides, avec origine real. Les 250 images synthétiques des dossiers P02 sont exclues. L’ordre des données suit participants P01/P02, gestes de config.GESTURES, puis noms triés ; pixels et HOG correspondent aux mêmes images et labels.

102 captures P01 sans session prouvée sont conservées au train sans attribution automatique de session. Comptage par session :

| Participant | session1 | session2 | inconnue |
|---|---:|---:|---:|
| participant_01 | 125 | 125 | 102 |
| participant_02 | 194 | 125 | 0 |

## Modèles sauvegardés

| Modèle | Features | Configuration | Images au fit | Temps fit (s) | Rechargement | Fichier |
|---|---|---|---:|---:|---|---|
| M1 | pixels | KNN, n_neighbors=5 | 671 | 0.020444 | PASS | [M1.joblib](../models/M1.joblib) |
| M2 | pixels | SVM RBF, C=10, gamma=scale, random_state=42 | 671 | 2.023625 | PASS | [M2.joblib](../models/M2.joblib) |
| M3 | hog | KNN, n_neighbors=5 | 671 | 0.005115 | PASS | [M3.joblib](../models/M3.joblib) |
| M4 | hog | SVM RBF, C=10, gamma=scale, random_state=42 | 671 | 0.582932 | PASS | [M4.joblib](../models/M4.joblib) |

Les durées indiquées concernent fit uniquement, sans extraction des caractéristiques, sérialisation ni inférence. Extraction des deux matrices : 0.796955 s. Ces durées ne sont pas des mesures de performances sur le test.

## Paramètres et traçabilité

Seed NumPy/Python=42 ; random_state=42 pour SVC ; KNN n’expose pas de random_state. Chaque estimateur a reçu exactement un appel fit. Aucune recherche d’hyperparamètres ni sélection sur des scores. Les définitions viennent de train.get_model_definitions() ; train.main() et _evaluate_and_save_models() n’ont pas été exécutées car elles évaluent automatiquement sur P03.

Les images étant déjà segmentées, elles ne sont pas segmentées une seconde fois au train. Paramètres validés enregistrés : miroir actif, caméra 640×480, ROI 300, gaussien 5, seuil 30, morphologie 5, aire minimale 2500, silhouette 64×64. Leur identité historique pour chaque ancienne capture n’est pas démontrable par le manifeste.

Chaque joblib contient model, model_name, feature_type, dimension et paramètres des features, model_params, classes_, gestes, commandes, participants_train, date UTC, seed, nombre d’images, paramètres de prétraitement, versions, empreintes du code/dataset/manifeste et l’inventaire des 671 images avec provenance et SHA-256. Les clés usuelles feature_type, preprocessing_params et hog_params sont conservées pour le pipeline existant.

Les quatre modèles sont des candidats prescrits, sans classement de performance. Aucun alias final_model.joblib n’a été créé à cette étape.

## Contrôles et avertissements

- PASS : 671 données d’entrée par fit, exclusivement P01/P02 ; cinq classes présentes.
- PASS : dimensions, types, valeurs finies et hyperparamètres contrôlés.
- PASS : quatre sauvegardes joblib rechargées et reconnues comme entraînées ; n_features_in_, classes, nombre d’images et inventaire de provenance vérifiés sans predict.
- PASS : indices de support SVM compris dans les 671 lignes du train ; KNN n_samples_fit_=671.
- PASS : dataset et manifeste identiques avant/après ; huit fichiers de code inchangés.
- Aucun avertissement émis par les quatre appels fit.
- Information : 102 images réelles de P01 sans session prouvée incluses au train, sans affectation de session.
- Information : Les paramètres historiques de segmentation ne sont pas disponibles par capture ; les paramètres validés actuels sont enregistrés.
- Information : KNN conserve les 671 exemples d'entraînement ; son fit ne constitue pas une optimisation itérative.
- Information : Aucun score de performance n'est produit à cette étape ; la qualité prédictive reste à mesurer séparément.

Aucune erreur détectée. Les contrôles effectués sont des contrôles d’intégrité et de conformité des artefacts ; aucun score, temps d’inférence ou matrice de confusion n’a été calculé. La suite de tests générale n’a pas été lancée pour éviter des opérations étrangères à cette étape.

## Empreintes et environnement

Dataset et manifeste inclus, avant/après : e083130cd002ba4910be3bda2e00cfb0eafc348ca7854e426065ccc7247883f4.

SHA-256 du manifeste : 813d04b5a2d05760d4e9f6133a6759dbaf3d89a0bb30a6a834742dc55c7372f3.

SHA-256 de l’inventaire de train : 27fdfb67f98719facec68e67e7a710e8b5cd6dc08ecdaf44c07d6ad2b8446dc8.

| Modèle | SHA-256 | Taille (octets) |
|---|---|---:|
| M1 | 501c32a4da158e8be1a0fd6fe3b1373b4b9b0ff0b7d7d3abac637370cc38bf60 | 244244 |
| M2 | 4ecce8b1cde26f7da3747aed72d1f81aad4f929900d5942cd4dc834613c2c91b | 236997 |
| M3 | 95098202e93bd7a5d12142a10c393123f6fb39081c51be9442754ba04aa25377 | 546273 |
| M4 | 7278e143cbb4e47c915f19fc19552c684e2a9eb2f271d1f58d11de9f038126fe | 507177 |

| Bibliothèque | Version |
|---|---|
| python | 3.14.0 |
| numpy | 2.5.5 |
| opencv | 5.1.0 |
| scikit-learn | 1.10.0 |
| scikit-image | 0.26.0 |
| joblib | 1.6.0 |

[Métadonnées détaillées et inventaire des captures](entrainement_officiel_metadata.json).

Prochaine étape : validation des modèles sauvegardés, puis évaluation officielle séparée sur P03 après autorisation.
