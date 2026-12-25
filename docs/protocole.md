# Protocole scientifique figé

## Corpus et séparation

- 921 images réelles techniquement valides.
- Train : participant_01, 352 images ; participant_02, 319 images ; total 671.
- Test final : participant_03, 250 images, 50 par geste.
- Deux sessions connues par participant ; objectif de 25 images par geste/session atteint dans les 30 cellules.
- 102 images P01 sans session prouvée, conservées au train sans attribution inventée.
- 250 silhouettes synthétiques présentes localement exclues du corpus officiel.
- Cinq labels : fist, one_finger, two_fingers, open_hand, thumbs_up.

## Apprentissage

M1 : pixels bruts + KNN k=5. M2 : pixels bruts + SVM RBF C=10, gamma=scale. M3 : HOG + KNN k=5. M4 : HOG + SVM RBF C=10, gamma=scale. Seed 42 lorsque applicable.

Pixels : 4096 valeurs float32 /255. HOG : 1764 valeurs ; 9 orientations, cellules 8×8, blocs 2×2, L2-Hys.

Les quatre modèles ont reçu uniquement les 671 exemples du train lors de fit. P03 n’a servi ni au fit, ni au tuning, ni à la sélection.

## Résultats finaux

| Modèle | Accuracy | Precision macro | Recall macro | F1 macro | Temps moyen (ms) |
|---|---:|---:|---:|---:|---:|
| M1 | 0,6040 | 0,6345 | 0,6040 | 0,5786 | 19,36 |
| M2 | 0,6320 | 0,7240 | 0,6320 | 0,6097 | 2,16 |
| M3 | 0,6720 | 0,6670 | 0,6720 | 0,6657 | 9,58 |
| M4 | 0,6480 | 0,7230 | 0,6480 | 0,6472 | 3,02 |

Le temps couvre extraction des features + prédiction unitaire, sur silhouettes en mémoire, avec les pools natifs limités à un thread. Il ne couvre pas le traitement complet de la webcam.

Les scores sont descriptifs ; aucune configuration n’est sélectionnée à partir de P03. Les classes open_hand et one_finger présentent les difficultés principales. Le protocole ne mesure pas le rejet no_hand et ne permet pas d’extrapoler à toute population.

## Sources de référence

- [CSV officiel](../results/comparaison_modeles.csv).
- [Rapport du fit](../results/rapport_entrainement_officiel.md).
- [Rapport du test final](../results/rapport_evaluation_officiel.md).
- [Métadonnées publiables](metadata_evaluation_publiques.json).

Les résultats préliminaires conservés dans results/preliminary_* correspondent à une ancienne exploration et ne sont pas l’évaluation officielle. Les audits historiques peuvent décrire des effectifs antérieurs au corpus figé.

Les résultats de P03 doivent rester finaux. Une évolution guidée par ces scores demande une nouvelle validation et un nouveau test indépendant ; ne pas ajuster les hyperparamètres ou les images pour améliorer ces mêmes scores.
