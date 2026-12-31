# Modèles entraînés M1–M4

Ce dossier contient les quatre modèles officiels entraînés, publiés avec Git classique. Leurs empreintes SHA-256 sont conservées dans `metadata/sha256_publication.csv` et dans les métadonnées officielles d’entraînement.

| Artefact | Features | Classificateur | Paramètres |
|---|---|---|---|
| M1.joblib | Pixels 4096 | KNN | n_neighbors=5 |
| M2.joblib | Pixels 4096 | SVM RBF | C=10, gamma=scale |
| M3.joblib | HOG 1764 | KNN | n_neighbors=5 |
| M4.joblib | HOG 1764 | SVM RBF | C=10, gamma=scale |

Les quatre modèles utilisent 671 images réelles de P01/P02. Seed 42 lorsque applicable. P03 est réservé au test final indépendant.

Chaque bundle contient l’estimateur entraîné, les features et leurs dimensions, les hyperparamètres, les classes, les participants du train, la date UTC, le seed, les paramètres de prétraitement et les empreintes de provenance.

Leurs métadonnées phase=fit_only et test_evaluated=false décrivent la phase de création et n’ont pas été modifiées par l’évaluation séparée. Les résultats du test sont archivés dans results/.

L’application peut utiliser explicitement le fichier local M4 :

```powershell
python app.py --model models/M4.joblib --camera 0
```

Aucun alias models/final_model.joblib n’a été créé pendant les étapes officielles. Le CLI historique train.py peut produire cet alias dans un dossier de reproduction distinct, mais il combine entraînement et évaluation.

Les modèles sont disponibles après clonage. M3 est le défaut de `python app.py --camera 0`. Charger uniquement des fichiers joblib de confiance.

Voir le [rapport d’entraînement](../results/rapport_entrainement_officiel.md) pour les empreintes et le [rapport d’évaluation](../results/rapport_evaluation_officiel.md) pour les performances.
