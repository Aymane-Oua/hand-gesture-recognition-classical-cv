# Traçabilité de publication

`sha256_publication.csv` contient les empreintes des 921 PNG réels, du manifeste public, des quatre modèles. Les chemins sont relatifs à la racine du dépôt.

`provenance_publication.json` documente la sélection des 921 lignes réelles depuis le manifeste original de 1 171 lignes. Tous les champs de ces lignes sont conservés, dont les 102 sessions inconnues de P01. La sauvegarde originale reste locale.

Les métadonnées officielles d’entraînement sont conservées dans `results/entrainement_officiel_metadata.json`. Leur empreinte du manifeste décrit l’état historique utilisé lors du fit. L’empreinte du manifeste public diffère du manifeste historique à cause du retrait des seules lignes synthétiques.

Les modèles sont inchangés. Aucun entraînement ni recalcul des résultats officiels n’est effectué pour cette publication.
