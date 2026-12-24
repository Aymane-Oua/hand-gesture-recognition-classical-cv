# Comparaison des modèles (M1 à M4)

| Modèle | Caractéristiques | Classificateur | Accuracy | Précision macro | Rappel macro | F1 macro | Temps moyen (ms/img) |
|---|---|---|---|---|---|---|---|
| `M1` | `pixels` | `KNeighborsClassifier` | 0.5882 | 0.6200 | 0.5909 | 0.5723 | 76.23 |
| `M2` | `pixels` | `SVC` | 0.7059 | 0.7050 | 0.7055 | 0.7002 | 4.98 |
| `M3` | `hog` | `KNeighborsClassifier` | 0.7843 | 0.8156 | 0.7836 | 0.7824 | 60.25 |
| `M4` | `hog` | `SVC` | 0.7843 | 0.7818 | 0.7818 | 0.7765 | 6.95 |

## Analyse factorielle (calculée sur les résultats mesurés)

- **Effet des caractéristiques (HOG − pixels bruts)** :
  - k-NN (`M3 - M1`) : Δ accuracy = +0.1961, Δ F1 macro = +0.2101, Δ temps = -15.98 ms/img.
  - SVM (`M4 - M2`) : Δ accuracy = +0.0784, Δ F1 macro = +0.0763, Δ temps = +1.98 ms/img.
- **Effet du classificateur (SVM − k-NN)** :
  - Pixels (`M2 - M1`) : Δ accuracy = +0.1176, Δ F1 macro = +0.1279, Δ temps = -71.25 ms/img.
  - HOG (`M4 - M3`) : Δ accuracy = +0.0000, Δ F1 macro = -0.0059, Δ temps = -53.30 ms/img.
