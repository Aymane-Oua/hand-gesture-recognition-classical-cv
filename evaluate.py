"""Évaluation des modèles : métriques, matrices de confusion, erreurs et temps.

Peut être importé par train.py ou exécuté seul pour ré-évaluer le modèle final
sauvegardé sur le participant réservé au test :
    python evaluate.py --participant-test participant_03
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

import config
from features import build_matrices, extract_features, load_dataset


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Calcule accuracy, précision macro, rappel macro et F1-score macro."""
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision),
        "recall_macro": float(recall),
        "f1_macro": float(f1),
    }


def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    title: str,
    output: str | Path,
) -> Path:
    """Trace et enregistre la matrice de confusion pour les cinq gestes."""
    labels = list(config.GESTURES)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    image = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=30, ha="left")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Geste prédit")
    ax.set_ylabel("Geste réel")
    ax.set_title(title)
    threshold = cm.max() / 2.0 if cm.max() else 0.0
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(
                j,
                i,
                str(cm[i, j]),
                ha="center",
                va="center",
                color="white" if cm[i, j] > threshold else "black",
            )
    fig.colorbar(image, ax=ax)
    fig.tight_layout()
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200)
    plt.close(fig)
    return output_path


def save_error_examples(
    images: Sequence[np.ndarray],
    y_true: np.ndarray,
    y_pred: np.ndarray,
    output: str | Path,
    max_examples: int = 12,
) -> Optional[Path]:
    """Enregistre une grille des silhouettes mal classées pour analyse d'erreurs."""
    errors = [i for i in range(len(y_true)) if y_true[i] != y_pred[i]][:max_examples]
    if not errors:
        return None
    cols = 4
    rows = int(np.ceil(len(errors) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 2.2, rows * 2.4))
    axes = np.atleast_1d(axes).ravel()
    for ax, idx in zip(axes, errors):
        ax.imshow(images[idx], cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"réel : {y_true[idx]}\nprédit : {y_pred[idx]}", fontsize=9)
        ax.axis("off")
    for ax in axes[len(errors):]:
        ax.axis("off")
    fig.tight_layout()
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200)
    plt.close(fig)
    return output_path


def mean_inference_time(
    model: Any,
    images: Sequence[np.ndarray],
    kind: str,
) -> float:
    """Mesure le temps moyen par image (extraction + prédiction) en secondes."""
    if not images:
        raise ValueError("Impossible de mesurer l'inférence sur une liste vide.")
    start = time.perf_counter()
    for image in images:
        features = extract_features(image, kind)
        model.predict(features.reshape(1, -1))
    return (time.perf_counter() - start) / len(images)


def write_comparison_csv(
    rows: Sequence[Dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Écrit le tableau comparatif des modèles au format CSV."""
    if not rows:
        raise ValueError("Aucune ligne de métriques à enregistrer.")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def _effect_lines(rows: Sequence[Dict[str, Any]]) -> List[str]:
    """Sépare l'effet des caractéristiques de celui du classificateur."""
    by_name = {row["modele"]: row for row in rows}
    required = {"M1", "M2", "M3", "M4"}
    if not required <= set(by_name.keys()):
        return []
    m1, m2, m3, m4 = by_name["M1"], by_name["M2"], by_name["M3"], by_name["M4"]
    return [
        "",
        "## Analyse factorielle (calculée sur les résultats mesurés)",
        "",
        "- **Effet des caractéristiques (HOG − pixels bruts)** :",
        f"  - k-NN (`M3 - M1`) : Δ accuracy = {m3['accuracy'] - m1['accuracy']:+.4f}"
        f", Δ F1 macro = {m3['f1_macro'] - m1['f1_macro']:+.4f}"
        f", Δ temps = {m3['temps_moyen_ms'] - m1['temps_moyen_ms']:+.2f} ms/img.",
        f"  - SVM (`M4 - M2`) : Δ accuracy = {m4['accuracy'] - m2['accuracy']:+.4f}"
        f", Δ F1 macro = {m4['f1_macro'] - m2['f1_macro']:+.4f}"
        f", Δ temps = {m4['temps_moyen_ms'] - m2['temps_moyen_ms']:+.2f} ms/img.",
        "- **Effet du classificateur (SVM − k-NN)** :",
        f"  - Pixels (`M2 - M1`) : Δ accuracy = {m2['accuracy'] - m1['accuracy']:+.4f}"
        f", Δ F1 macro = {m2['f1_macro'] - m1['f1_macro']:+.4f}"
        f", Δ temps = {m2['temps_moyen_ms'] - m1['temps_moyen_ms']:+.2f} ms/img.",
        f"  - HOG (`M4 - M3`) : Δ accuracy = {m4['accuracy'] - m3['accuracy']:+.4f}"
        f", Δ F1 macro = {m4['f1_macro'] - m3['f1_macro']:+.4f}"
        f", Δ temps = {m4['temps_moyen_ms'] - m3['temps_moyen_ms']:+.2f} ms/img.",
    ]


def write_comparison_markdown(
    rows: Sequence[Dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Écrit le tableau comparatif et l'analyse factorielle en Markdown."""
    if not rows:
        raise ValueError("Aucune ligne de métriques à enregistrer.")
    lines = [
        "# Comparaison des modèles (M1 à M4)",
        "",
        "| Modèle | Caractéristiques | Classificateur | Accuracy | "
        "Précision macro | Rappel macro | F1 macro | Temps moyen (ms/img) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['modele']}` | `{r['representation']}` | "
            f"`{r['classificateur']}` | {r['accuracy']:.4f} | "
            f"{r['precision_macro']:.4f} | {r['recall_macro']:.4f} | "
            f"{r['f1_macro']:.4f} | {r['temps_moyen_ms']:.2f} |"
        )
    lines.extend(_effect_lines(rows))
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    """Ré-évalue le modèle final sauvegardé sur un participant de test."""
    parser = argparse.ArgumentParser(
        description="Évaluer le modèle final sauvegardé."
    )
    parser.add_argument("--dataset", default=str(config.DATASET_DIR))
    parser.add_argument("--model", default=str(config.FINAL_MODEL_PATH))
    parser.add_argument("--participant-test", default=config.PARTICIPANT_TEST)
    parser.add_argument("--results", default=str(config.RESULTS_DIR))
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {model_path}. Lancez d'abord train.py."
        )

    saved = joblib.load(model_path)
    model = saved["model"]
    kind = saved["feature_type"]

    images, y, participants, _ = load_dataset(args.dataset, strict_size=True)
    test_idx = [i for i, p in enumerate(participants) if p == args.participant_test]
    if not test_idx:
        raise SystemExit(
            f"Aucune image trouvée pour le participant {args.participant_test!r}."
        )

    test_images = [images[i] for i in test_idx]
    y_test = y[test_idx]
    x_test = build_matrices(test_images)[kind]
    y_pred = model.predict(x_test)

    metrics = compute_metrics(y_test, y_pred)
    metrics["temps_moyen_ms"] = mean_inference_time(model, test_images, kind) * 1000.0
    print(
        f"Modèle final ({kind}) sur {args.participant_test} "
        f"({len(y_test)} images) :"
    )
    for name, value in metrics.items():
        fmt = f"{value:.2f}" if name == "temps_moyen_ms" else f"{value:.4f}"
        print(f"  {name} : {fmt}")

    results_dir = Path(args.results)
    cm_path = plot_confusion_matrix(
        y_test,
        y_pred,
        "Matrice de confusion - modèle final",
        results_dir / "confusion_matrix_final.png",
    )
    err_path = save_error_examples(
        test_images,
        y_test,
        y_pred,
        results_dir / "erreurs_final.png",
    )
    print(f"Matrice de confusion : {cm_path}")
    print(f"Exemples d'erreurs : {err_path if err_path else 'aucune erreur'}")


if __name__ == "__main__":
    main()
