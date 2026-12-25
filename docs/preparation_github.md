# Contrôles de préparation et publication GitHub

L’équipe a validé la préparation et autorisé la publication des images et silhouettes utiles à la documentation et aux résultats. L’aperçu results/preliminary_erreurs_M4.png est conservé et son historique existant est préservé.

## Dépôt et synchronisation

- Dépôt : [Aymane-Oua/hand-gesture-recognition-classical-cv](https://github.com/Aymane-Oua/hand-gesture-recognition-classical-cv).
- Branche : main.
- Remote origin : https://github.com/Aymane-Oua/hand-gesture-recognition-classical-cv.git.
- Le fetch a réussi. Avant le nouveau commit, HEAD et origin/main pointent sur 0ebf70a57b161cbbdc15efb1f3ac5c223b40645d : aucun commit distant manquant.
- Message retenu : chore: organize hand gesture recognition project.
- Push normal sur origin/main ; aucune commande forcée, suppression de commit ou réécriture d’historique.

Ce document consigne les contrôles avant commit. L’identifiant du commit créé et le résultat effectif du push sont fournis dans le compte rendu de publication.

## Organisation

```text
.
├── *.py                 # Modules et points d’entrée existants
├── tests/               # Deux suites, 34 tests
├── docs/                # Architecture, protocole, métadonnées publiques
├── report/rapport.md    # Modèle de rapport universitaire
├── results/             # Rapports, CSV, matrices et aperçu autorisé
├── models/README.md     # Documentation sans modèles binaires
├── README.md
├── requirements.txt
└── .gitignore
```

Les modules restent à la racine pour préserver les imports et les chemins relatifs. Aucun code source n’est modifié par cette finalisation. Les corrections antérieures validées sont conservées dans le commit.

Le README décrit les commandes réellement disponibles. Il précise que train.py combine entraînement et évaluation et ne sauvegarde que M4 ; les quatre sauvegardes officielles séparées ont été produites par orchestration des fonctions existantes.

## Vérifications avant commit

| Contrôle | Résultat |
|---|---|
| Tests automatisés | PASS : 34 tests, 3,338 secondes, OK |
| Imports | PASS : neuf modules importés sans appeler leurs main |
| Syntaxe Python | PASS : modules et tests analysés |
| git diff --check | PASS |
| git status et git diff | PASS : changements attendus, aucune suppression utile |
| Branche et remote | PASS : main, origin attendu |
| Mise à jour distante | PASS : fetch réussi, aucune divergence avant commit |
| Fichiers publiables | PASS : 61 chemins, liste ci-dessous |
| Secrets et chemins personnels | PASS : aucun signal dans les textes publiables ; contrôle repris sur l’index avant commit |
| Préservation | PASS : empreintes du dataset, manifeste, modèles et résultats comparées avant/après |
| Aperçu historique | PASS : autorisation de l’équipe, fichier conservé intact |
| Taille | PASS : aucun fichier sélectionné supérieur à 1 Mio |

La recherche heuristique couvre les clés privées, tokens courants, affectations sensibles, URLs avec identifiants et chemins utilisateur Windows/macOS/Linux. Elle ne constitue pas une garantie exhaustive.

Les tests emploient des fichiers temporaires et une webcam simulée. Aucun entraînement, tuning ou nouvelle évaluation de P03 n’a été lancé durant cette finalisation.

## Exclusions

- dataset/ : corpus complet et manifeste locaux, publication non nécessaire.
- dataset_public/ et synthetic_examples/ : données externes ou générées.
- Modèles joblib/pkl/pickle, y compris les sous-dossiers.
- Environnements, __pycache__, fichiers pyc et caches.
- Fichiers .env et secrets locaux.
- captures/ et diagnostics locaux de webcam.
- Archives de sauvegarde et anciennes copies de provenance.
- Galeries HTML locales dépendant du dataset non publié.
- Trois originaux contenant des chemins personnels : results/audit_manifest_apres_suppression.md, results/verification_5_labels.md, results/evaluation_officielle_metadata.json.

Le JSON d’évaluation original reste inchangé. La copie docs/metadata_evaluation_publiques.json conserve tous les résultats et réduit uniquement les trois chemins de bibliothèques à leurs noms de fichiers.

Les exclusions génériques des aperçus d’erreurs et de HOG ont été retirées. results/preliminary_erreurs_M4.png reste dans le dépôt. Les marqueurs .gitkeep déjà suivis sont vides.

## Fichiers de la version préparée

Les 61 chemins incluent les fichiers déjà suivis et les nouveaux documents et résultats :

```text
.gitignore
README.md
app.py
captures/.gitkeep
collect_data.py
config.py
dataset/.gitkeep
dataset_provenance.py
docs/README.md
docs/architecture.md
docs/metadata_evaluation_publiques.json
docs/preparation_github.md
docs/protocole.md
evaluate.py
features.py
inspect_dataset.py
models/.gitkeep
models/README.md
preprocessing.py
report/.gitkeep
report/rapport.md
requirements.txt
results/.gitkeep
results/audit_apres_suppression.md
results/audit_final_pre_training.md
results/audit_preparation_collecte.md
results/audit_remplacement_4_images.csv
results/audit_remplacement_4_images.md
results/audit_visuel_24_nouvelles.csv
results/audit_visuel_24_nouvelles.md
results/audit_visuel_complet.csv
results/audit_visuel_complet.md
results/comparaison_modeles.csv
results/confusion_matrix_M1.png
results/confusion_matrix_M2.png
results/confusion_matrix_M3.png
results/confusion_matrix_M4.png
results/entrainement_officiel_metadata.json
results/inspection_a_verifier.csv
results/predictions_evaluation_officiel.csv
results/preliminary_confusion_matrix_M1.png
results/preliminary_confusion_matrix_M2.png
results/preliminary_confusion_matrix_M3.png
results/preliminary_confusion_matrix_M4.png
results/preliminary_erreurs_M4.png
results/preliminary_metrics.csv
results/preliminary_metrics.md
results/rapport_corrections_collecte.md
results/rapport_entrainement_officiel.md
results/rapport_evaluation_officiel.md
results/rapport_synchronisation_manifest.md
results/sessions_a_verifier.csv
results/tests_systeme.csv
results/verification_apres_corrections.md
results/verification_dataset.csv
results/verification_officielle.csv
results/verification_officielle.md
results/verification_sessions.csv
tests/test_capture_transactions.py
tests/test_pipeline.py
train.py
```

## Préservation et limites

Les images, le manifeste, les quatre modèles et les résultats officiels restent identiques. Aucun rapport officiel n’a été réécrit pour préparer cette publication.

Les rapports historiques peuvent pointer vers des fichiers locaux non publiés. Le README fournit les liens publics vers les rapports, matrices et métadonnées nettoyées.

requirements.txt n’est pas verrouillé ; les versions officielles sont conservées dans les rapports. Les membres de l’équipe, l’établissement, l’accès privé et la licence du code restent à préciser. L’autorisation de publication des silhouettes ne remplace pas une licence générale de redistribution du code.
