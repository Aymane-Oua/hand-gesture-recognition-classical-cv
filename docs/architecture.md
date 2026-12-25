# Architecture et exécution

## Organisation conservée

Les scripts Python se trouvent à la racine du dépôt. Un déplacement vers src/ nécessiterait de changer les imports absolus entre modules, les points d’entrée CLI et la résolution des chemins relatifs. Les tests ajoutent également la racine du projet à sys.path.

Cette préparation Git ne déplace donc aucun module. Elle ajoute docs/ pour la documentation et models/README.md pour les artefacts locaux. Le modèle de rapport existant reste dans report/ pour préserver les liens.

| Module | Responsabilité |
|---|---|
| config.py | Paramètres, cinq classes, séparation officielle, seed 42 |
| preprocessing.py | Webcam, ROI, fond calibré, segmentation et silhouette |
| dataset_provenance.py | Origines, sessions et validation des PNG |
| collect_data.py | Collecte transactionnelle et vérification |
| features.py | Pixels 4096, HOG 1764 et chargeur de données |
| train.py | Définitions M1–M4 et CLI historique combinant fit/évaluation |
| evaluate.py | Métriques, matrices, erreurs et mesure d’inférence |
| app.py | Application, stabilisation et commandes |
| inspect_dataset.py | Galerie locale et décisions d’inspection |
| tests/ | Contrôles automatisés sans webcam réelle |

## Chemins

Les valeurs dataset/, models/, results/ et report/ sont relatives au répertoire courant. Lancer les scripts depuis le dossier contenant config.py. Après un clone standard, ce dossier est la racine du dépôt. L’archive locale initiale peut avoir un dossier parent supplémentaire ; ce parent ne contient pas le dépôt Git.

Les modèles M1.joblib à M4.joblib et le manifeste sont des fichiers locaux exclus de Git. Le marqueur dataset/.gitkeep est déjà suivi et ne contient aucune donnée. models/.gitkeep et captures/.gitkeep sont également vides.

## Cohérence du pipeline

La collecte et l’application partagent les fonctions de preprocessing.py. Le training et l’évaluation reçoivent des silhouettes déjà segmentées et emploient features.extract_features. Les imports et les signatures ne sont pas changés durant la préparation Git.

Les options du CLI peuvent surcharger les paramètres par défaut : préserver les valeurs du protocole officiel. Les paramètres historiques par capture ne peuvent pas être déduits des silhouettes seules.

## Reproduction

Le CLI train.py entraîne les quatre configurations puis évalue sur le participant test et ne sauvegarde que M4. Le CLI evaluate.py traite un modèle sauvegardé par invocation. Les quatre sauvegardes de la phase fit-only officielle ont été produites par orchestration des fonctions existantes ; il n’existe pas de nouvelle commande fit-only dans cette version.

Les commandes documentées dans le README correspondent aux arguments actuels. Aucun de ces workflows n’est relancé durant la préparation du dépôt.
