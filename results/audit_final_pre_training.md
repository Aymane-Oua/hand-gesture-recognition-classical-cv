# Audit final pré-entraînement — Hand Gesture Recognition

**Verdict : PRÊT POUR TRAINING avec les paramètres par défaut et la séparation officielle P01 + P02 / P03.**

Aucune erreur bloquante détectée dans l'état audité. Les avertissements ci-dessous portent sur la traçabilité historique, les possibilités de surcharge et la portée des mesures. Ce verdict confirme la préparation technique ; il ne prédit pas les performances et ne remplace pas la validation humaine des silhouettes.

## Périmètre et méthode

Lecture de config.py, preprocessing.py, features.py, train.py, evaluate.py et dataset/provenance.csv ; lecture complémentaire de collect_data.py, dataset_provenance.py et app.py pour suivre les paramètres et les règles communes. Contrôle de tous les PNG et du manifeste, chargement en mémoire via features.load_dataset(strict_size=True), résolution indépendante des compteurs et comparaison avec verify_dataset(). Seule la fonction de vérification a été appelée, sans exécuter le CLI collect_data.py.

Analyse AST, imports des huit modules, instanciation des quatre estimateurs sans apprentissage et contrôle des caractéristiques sur une image du train. Les méthodes fit et predict des deux classes de modèles étaient remplacées en mémoire par une fonction qui lève une exception, comme garde-fou. Aucun main(), entraînement, prédiction, calcul de score sur P03 ou enregistrement de modèle n'a été exécuté. La suite de tests générale n'a pas été lancée afin de conserver cet audit en lecture seule ; les contrôles exécutés sont ceux décrits ici.

La qualité visuelle complète des 921 images n'est pas réinspectée. La validation récente des quatre remplacements est documentée dans [l'audit dédié](audit_remplacement_4_images.md). Les labels sont ici vérifiés structurellement et par provenance, sans prétendre reconnaître automatiquement leur geste.

## Tableau des vérifications

| Vérification | Résultat | Constat |
|---|---|---|
| Inventaire des PNG et manifeste | PASS | 1171 PNG référencés exactement une fois, 0 fichier absent, 0 PNG non référencé. dataset/.gitkeep est un fichier de structure sans image, volontairement hors manifeste. |
| Origines et exclusions | PASS | 921 real et 250 synthetic ; le chargeur conserve exactement les 921 real. Les 250 synthétiques sont exclus des deux ensembles. |
| Métadonnées participant / label / fichier | PASS | Aucune contradiction entre colonnes du manifeste, chemins, métadonnées de capture et résolution de provenance. |
| Sessions documentées et quotas | PASS | session1 et session2 présentes pour chacun des trois participants ; 30/30 cellules à au moins 25 ; 15/15 totaux geste/participant à au moins 50. |
| Sessions inconnues | WARNING | 102 images P01 restent sans session prouvée : fist 50, two_fingers 22, thumbs_up 30. Incluses au train, jamais réaffectées à une session connue et inutiles pour atteindre les quotas de sessions. |
| Validité technique | PASS | 921/921 PNG réels lisibles, 2D uint8, 64×64, pixels exclusivement 0/255, non vides. Les 250 PNG synthétiques sont aussi techniquement valides mais exclus. |
| Doublons exacts réels | PASS | 0 groupe identique par SHA-256 de fichier et 0 groupe identique après décodage des pixels, sur les 921 images réelles. |
| Séparation officielle par défaut | PASS | P01 (352) + P02 (319) = 671 train ; P03 (250) = 250 test. Aucune intersection de participant ou de chemin ; aucun doublon exact entre ensembles. |
| Recherche de proximité train/test | PASS | 167750 paires comparées ; 0 paire avec au plus 81 pixels différents / 4096, sans recalage. Distance minimale : 105 pixels. Ce seuil indicatif ne prouve pas l'absence de captures apparentées après transformation. |
| M1 / M2 / M3 / M4 | PASS | Constructeurs inspectés et instanciés sans apprentissage ; paramètres conformes au tableau ci-dessous. |
| Dimensions et paramètres HOG | PASS | Extraction sur un PNG du train : pixels (4096,), HOG (1764,). HOG 9 orientations, cellules (8,8), blocs (2,2), L2-Hys. |
| Prétraitement partagé, valeurs par défaut | PASS | Collecte et app utilisent les mêmes fonctions de miroir, ROI, fond, segment_hand et normalisation. Le train charge les silhouettes déjà segmentées sans leur appliquer une seconde segmentation. |
| Traçabilité historique du prétraitement | WARNING | Le manifeste ne conserve pas le seuil, les noyaux, la ROI et la version du code de chaque capture. L'identité historique des réglages de toutes les images ne peut donc pas être démontrée. |
| Cohérence persistée et paramètres modifiables | WARNING | Les paramètres de train.py sont sauvegardés comme métadonnées sans retraiter les PNG ; les surcharges CLI de collecte/train/app peuvent diverger. app.py utilise les HOG_PARAMS courants et segment_hand utilise la SILHOUETTE_SIZE globale, sans contrôler leur égalité avec le bundle. |
| Métriques et matrices de confusion prévues | PASS | Accuracy, Precision macro, Recall macro, F1 macro avec zero_division=0 ; matrices avec l'ordre des cinq classes ; temps moyen extraction de features + prédiction. |
| Portée du temps d'inférence | WARNING | La mesure démarre sur un PNG 64×64 déjà segmenté : elle exclut caméra, segmentation, affichage et stabilisation ; une seule passe sans échauffement explicite. Ne pas l'interpréter comme la latence complète de l'application. |
| Garde-fous du protocole | WARNING | train.py autorise des participants CLI différents du protocole et le mode preliminary accepte P03. Le mode officiel empêche un même identifiant dans train et test, mais ne fige pas P01+P02/P03 et ne relance pas verify_dataset. evaluate.py ne confronte pas --participant-test aux participants_train du bundle. |
| Indépendance méthodologique du test | WARNING | Le code fait fit uniquement sur train et ne choisit pas M4 par le score test. Il produit néanmoins une planche HOG à partir de toutes les images et des exemples d'erreurs sur P03. Garder P03 hors réglage des hyperparamètres et hors cycles d'amélioration fondés sur ses scores. L'historique humain de ces choix et l'identité physique des personnes ne sont pas prouvables par le manifeste. |
| Reproductibilité et chemins | WARNING | Seed 42 et ordre de chargement déterministe ; chemins relatifs exigeant le lancement depuis la racine Python imbriquée. requirements.txt ne fixe pas les versions ; l'environnement installé est documenté ci-dessous. |
| Sauvegarde et syntaxe | PASS | joblib.dump prévu pour M4 et ses métadonnées. Analyse syntaxique et import réussis de huit modules. csv_path et md_path restent locaux à _evaluate_and_save_models ; aucun affichage hors portée dans main. |
| Contraintes de cet audit | PASS | Aucun fit ni predict exécuté, aucun modèle chargé depuis disque, aucune webcam ouverte. Contrôles en mémoire ; scripts, images et manifeste inchangés. Seul ce rapport est créé. |

PASS : contrôle satisfait dans l'état courant. WARNING : limite ou garde-fou recommandé, sans blocage observé avec la configuration officielle par défaut. FAIL : contrôle bloquant non satisfait. Aucun FAIL constaté.

## Inventaire et répartition

| Participant | Usage | session1 | session2 | Session inconnue | Total réel |
|---|---|---:|---:|---:|---:|
| participant_01 | Train | 125 | 125 | 102 | 352 |
| participant_02 | Train | 194 | 125 | 0 | 319 |
| participant_03 | Test | 125 | 125 | 0 | 250 |
| Total | | 444 | 375 | 102 | 921 |

Le manifeste comporte 1171 entrées : 921 images réelles et 250 synthétiques exclues. Statuts conservés : 819 valide, 102 session_a_verifier, 250 exclue_synthetique. Aucun fichier absent, aucune ligne de chemin en double, aucune image présente oubliée. Le fichier dataset/.gitkeep n'est pas une image admissible.

Les 102 anciennes images ne sont pas 105 dans l'état actuel. features.load_dataset conserve leur origine real et ignore l'absence de session pour l'inclusion au train ; verify_dataset les inclut au total par geste mais ne leur invente pas de session. Elles restent exclusivement chez P01.

| Participant | Geste | session1 | session2 | Session inconnue | Total réel | Quotas 25/session |
|---|---|---:|---:|---:|---:|---|
| participant_01 | fist | 25 | 25 | 50 | 100 | PASS |
| participant_01 | one_finger | 25 | 25 | 0 | 50 | PASS |
| participant_01 | two_fingers | 25 | 25 | 22 | 72 | PASS |
| participant_01 | open_hand | 25 | 25 | 0 | 50 | PASS |
| participant_01 | thumbs_up | 25 | 25 | 30 | 80 | PASS |
| participant_02 | fist | 30 | 25 | 0 | 55 | PASS |
| participant_02 | one_finger | 33 | 25 | 0 | 58 | PASS |
| participant_02 | two_fingers | 42 | 25 | 0 | 67 | PASS |
| participant_02 | open_hand | 64 | 25 | 0 | 89 | PASS |
| participant_02 | thumbs_up | 25 | 25 | 0 | 50 | PASS |
| participant_03 | fist | 25 | 25 | 0 | 50 | PASS |
| participant_03 | one_finger | 25 | 25 | 0 | 50 | PASS |
| participant_03 | two_fingers | 25 | 25 | 0 | 50 | PASS |
| participant_03 | open_hand | 25 | 25 | 0 | 50 | PASS |
| participant_03 | thumbs_up | 25 | 25 | 0 | 50 | PASS |

Les exigences officielles de 50 images par geste/participant et deux sessions par participant sont satisfaites. L'objectif supplémentaire de 25 par geste/session est également atteint : 30/30. verify_dataset().meets_targets est vrai ; errors est vide ; le seul avertissement du vérificateur est la session inconnue des 102 images P01.

### Fuite entre ensembles

Les sélections suivent train.main() avec les constantes officielles. Intersection des identifiants participants : vide. Intersection des chemins : vide. Empreintes identiques entre ensembles : aucune. La recherche de proximité porte sur les pixels binaires sans translation, rotation ou miroir ; ce contrôle ne prouve pas une indépendance sémantique absolue et ne remplace pas les informations de collecte.

## Configurations imposées

| Modèle | Caractéristiques | Classificateur | Paramètres vérifiés | Résultat |
|---|---|---|---|---|
| M1 | Raw Pixels, 4096, float32 /255 | KNN | n_neighbors=5 | PASS |
| M2 | Raw Pixels, 4096, float32 /255 | SVM | kernel=rbf, C=10, gamma=scale, random_state=42 | PASS |
| M3 | HOG, 1764, float32 | KNN | n_neighbors=5 | PASS |
| M4 | HOG, 1764, float32 | SVM | kernel=rbf, C=10, gamma=scale, random_state=42 | PASS |

HOG : orientations=9, pixels_per_cell=(8,8), cells_per_block=(2,2), block_norm='L2-Hys'. Dimension : 7×7 blocs × 4 cellules × 9 = 1764. Le même code extract_features sert au pipeline temps réel. M4 est choisi explicitement par config.FINAL_MODEL_NAME avant les scores, sans sélection automatique sur le test.

## Prétraitement et cohérence

Paramètres partagés actuels : image caméra 640×480, miroir actif, ROI centrée 300×300, flou gaussien 5, seuil 30, morphologie elliptique 5 (ouverture puis fermeture), aire minimale 2500, silhouette 64×64.

Collecte : apply_mirror → extract_roi → capture_background → segment_hand → normalize_silhouette → PNG. Entraînement : validation du PNG existant → extraction pixels/HOG ; les paramètres de segmentation CLI de train.py ne changent pas les silhouettes chargées. Temps réel : lecture des preprocessing_params sauvegardés, mêmes fonctions de segmentation, puis même extraction.

normalize_silhouette conserve le ratio, centre avec bordure noire et emploie INTER_NEAREST. Le plus grand contour est isolé par masque et bitwise_and. Ces opérations restent sensibles au fond, à la lumière, aux ombres et aux objets plus grands que la main. no_hand est un rejet par segmentation/aire, pas une sixième classe apprise : un objet suffisamment grand peut être envoyé au classificateur.

L'identité des valeurs par défaut et de la configuration résolue par app.resolve_preprocessing_params sans surcharge a été contrôlée. L'identité historique des réglages de toutes les anciennes captures ne peut pas être reconstituée à partir des seules silhouettes et du manifeste.

## Métriques et sauvegarde prévues

evaluate.compute_metrics prévoit accuracy_score et precision_recall_fscore_support(average='macro', zero_division=0). Les cinq classes sont présentes dans le test actuel, de sorte que la moyenne macro couvre les cinq gestes ; aucune valeur de performance n'a été calculée durant cet audit.

evaluate.mean_inference_time encadre la boucle extract_features puis model.predict avec time.perf_counter et divise par le nombre d'images. train.py convertit les secondes en millisecondes. Les matrices de confusion emploient config.GESTURES ; les comparatifs CSV et Markdown sont prévus pour M1 à M4.

train.py sauvegarde via joblib le modèle M4, feature_type, hog_params, preprocessing_params, gestes, commandes, seed et participants. L'écriture effective n'a pas été exécutée et les droits futurs d'écriture ne sont pas testés par création d'un fichier modèle.

## Risques et recommandations, sans application

1. **Conserver le protocole officiel** — config.py:100 et train.py:210 ; conserver les valeurs P01+P02/P03. Renforcer à terme le mode official pour refuser toute autre combinaison, interdire P03 en preliminary et vérifier les participants_train du bundle dans evaluate.main() (evaluate.py:196). Les options actuelles restent dangereuses si utilisées pour contourner le protocole.
2. **Éviter les métadonnées de prétraitement trompeuses** — train.py:294 et collect_data.save_capture() (collect_data.py:464). Documenter à l'avenir les paramètres effectifs et la version du code par collecte ; ne pas prétendre que les surcharges train retraitent les données. Les sessions inconnues doivent rester inconnues.
3. **Contrôler le bundle en temps réel** — app.resolve_preprocessing_params() (app.py:230), features.py:29 et preprocessing.segment_hand() (preprocessing.py:262). Comparer les paramètres HOG et la taille de silhouette sauvegardés aux paramètres réellement utilisés ; valider les surcharges CLI. Aucun écart bloquant observé avec les valeurs actuelles.
4. **Préserver le test final** — train.py:278 produit actuellement une planche HOG de tout le corpus ; save_error_examples expose ensuite les erreurs de P03. Utiliser une validation interne aux participants du train pour les choix de modèle et de paramètres. Une inspection visuelle de qualité sans scores ne démontre pas à elle seule un ajustement sur le test, mais les scores de P03 ne doivent pas servir à des itérations de réglage.
5. **Mesurer séparément les latences** — evaluate.py:109. Nommer le temps actuel « extraction des features + classification sur silhouette » ; prévoir, si nécessaire, une mesure caméra→commande distincte et des répétitions.
6. **Figer l'environnement** — requirements.txt contient des noms sans versions. Conserver les versions listées ci-dessous pour reproduire le futur entraînement. Exécuter depuis le dossier qui contient train.py et dataset/, soit la racine Python imbriquée du dépôt.
7. **Conserver les limites du contrôle** — la provenance physique des personnes et l'absence d'ajustement humain passé sur P03 ne sont pas déductibles des fichiers. Le chargement strict détecte les PNG invalides mais train.main() ne relance pas les quotas ; cet audit vaut pour l'état courant.

Aucune correction n'a été appliquée.

## Environnement et préservation

Python : 3.14.0 (tags/v3.14.0:ebf955d, Oct  7 2025, 10:15:03) [MSC v.1944 64 bit (AMD64)].

| Bibliothèque | Version installée |
|---|---|
| numpy | 2.5.5 |
| cv2 | 5.1.0 |
| sklearn | 1.10.0 |
| skimage | 0.26.0 |
| joblib | 1.6.0 |
| matplotlib | 3.11.2 |

Le contrôle avant/après des 1488 fichiers du projet, hors .git, .venv et __pycache__, ne montre aucune modification durant les vérifications. Empreinte de cet inventaire (chemins et SHA-256 de contenu) : `5724f2ba2570cdddbd3272ddde62c178d3677dfa318a499809b3eaf1b12499d1`. Un second contrôle après rédaction doit retrouver cette même empreinte en excluant seulement ce nouveau rapport.

**Décision finale : PRÊT POUR TRAINING.** Le dataset est COMPLET et les configurations sont conformes. Cette décision porte sur l'état courant et l'exécution officielle par défaut. L'entraînement et l'évaluation de P03 restent à lancer uniquement après validation du rapport par l'utilisateur.
