"""Entraînement et comparaison des quatre modèles classiques (M1 à M4).

Séparation stricte imposée :
    - Entraînement : participant_01 et participant_02 (>= 500 images).
    - Test         : participant_03 (>= 250 images), jamais utilisé pour régler
                     les paramètres.

Modèles comparés (hyperparamètres initiaux prescrits) :
    M1 : pixels bruts (4096) + k-NN (n_neighbors=5)
    M2 : pixels bruts (4096) + SVM (kernel="rbf", C=10, gamma="scale")
    M3 : HOG (1764)          + k-NN (n_neighbors=5)
    M4 : HOG (1764)          + SVM (kernel="rbf", C=10, gamma="scale") [final]

Usage :
    python train.py

Sorties dans results/ et models/ :
    - results/metrics.csv et results/metrics.md
    - results/confusion_matrix_M1.png à confusion_matrix_M4.png
    - results/hog_par_geste.png
    - results/erreurs_M4.png
    - models/final_model.joblib
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

import config
from evaluate import (
    compute_metrics,
    mean_inference_time,
    plot_confusion_matrix,
    save_error_examples,
    write_comparison_csv,
    write_comparison_markdown,
)
from features import (
    HOG_PARAMS,
    build_matrices,
    count_by_class,
    load_dataset,
    save_hog_visualizations,
)

ModelFactory = Callable[[], Any]


def get_model_definitions() -> Dict[str, Tuple[str, ModelFactory]]:
    """Retourne les quatre configurations prescrites M1 à M4."""
    return {
        "M1": (
            "pixels",
            lambda: KNeighborsClassifier(n_neighbors=config.KNN_NEIGHBORS),
        ),
        "M2": (
            "pixels",
            lambda: SVC(
                kernel=config.SVM_KERNEL,
                C=config.SVM_C,
                gamma=config.SVM_GAMMA,
                random_state=config.RANDOM_SEED,
            ),
        ),
        "M3": (
            "hog",
            lambda: KNeighborsClassifier(n_neighbors=config.KNN_NEIGHBORS),
        ),
        "M4": (
            "hog",
            lambda: SVC(
                kernel=config.SVM_KERNEL,
                C=config.SVM_C,
                gamma=config.SVM_GAMMA,
                random_state=config.RANDOM_SEED,
            ),
        ),
    }


def _evaluate_and_save_models(
    train_images: List[np.ndarray],
    test_images: List[np.ndarray],
    y_train: np.ndarray,
    y_test: np.ndarray,
    results_dir: Path,
    prefix: str = "",
) -> Tuple[List[Dict[str, Any]], Dict[str, Tuple[Any, str]]]:
    """Entraîne M1..M4, calcule les métriques et enregistre matrices/tableaux."""
    x_train = build_matrices(train_images)
    x_test = build_matrices(test_images)
    print(
        f"X_pixels train={x_train['pixels'].shape}, "
        f"X_hog train={x_train['hog'].shape}"
    )

    results_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, Any]] = []
    trained: Dict[str, Tuple[Any, str]] = {}
    for name, (kind, make_model) in get_model_definitions().items():
        model = make_model()
        model.fit(x_train[kind], y_train)
        y_pred = model.predict(x_test[kind])
        metrics = compute_metrics(y_test, y_pred)
        metrics["temps_moyen_ms"] = (
            mean_inference_time(model, test_images, kind) * 1000.0
        )
        trained[name] = (model, kind)
        rows.append(
            {
                "modele": name,
                "representation": kind,
                "classificateur": type(model).__name__,
                **metrics,
            }
        )
        plot_confusion_matrix(
            y_test,
            y_pred,
            f"Matrice de confusion - {name} ({kind} + {type(model).__name__})",
            results_dir / f"{prefix}confusion_matrix_{name}.png",
        )
        if name == config.FINAL_MODEL_NAME:
            err_path = save_error_examples(
                test_images,
                y_test,
                y_pred,
                results_dir / f"{prefix}erreurs_{name}.png",
            )
            print(
                f"Exemples d'erreurs ({name}) : "
                f"{err_path if err_path else 'aucune erreur'}"
            )
        print(
            f"{name} ({kind} + {type(model).__name__}) : "
            f"accuracy={metrics['accuracy']:.4f}  "
            f"precision={metrics['precision_macro']:.4f}  "
            f"rappel={metrics['recall_macro']:.4f}  "
            f"F1={metrics['f1_macro']:.4f}  "
            f"{metrics['temps_moyen_ms']:.2f} ms/img"
        )

    csv_path = write_comparison_csv(rows, results_dir / f"{prefix}metrics.csv")
    md_path = write_comparison_markdown(rows, results_dir / f"{prefix}metrics.md")
    print(f"Tableau CSV : {csv_path}")
    print(f"Tableau Markdown : {md_path}")
    return rows, trained


def run_preliminary(
    images: List[np.ndarray],
    y: np.ndarray,
    participants: np.ndarray,
    participant_id: str,
    results_dir: Path,
) -> None:
    """Mode préliminaire : split stratifié 80/20 sur un seul participant."""
    idx = [i for i, p in enumerate(participants) if p == participant_id]
    if not idx:
        raise SystemExit(
            f"Aucune image trouvée pour {participant_id!r} dans le dataset."
        )
    p_images = [images[i] for i in idx]
    p_y = y[idx]
    present_classes = set(p_y.tolist())
    missing = [g for g in config.GESTURES if g not in present_classes]
    if missing:
        raise SystemExit(
            f"Test préliminaire impossible : classes manquantes pour "
            f"{participant_id} : {missing}."
        )

    train_idx, test_idx = train_test_split(
        np.arange(len(p_images)),
        test_size=0.2,
        stratify=p_y,
        random_state=config.RANDOM_SEED,
    )
    train_images = [p_images[i] for i in train_idx]
    test_images = [p_images[i] for i in test_idx]
    y_train, y_test = p_y[train_idx], p_y[test_idx]

    print(
        f"[MODE PRÉLIMINAIRE — {participant_id}] "
        f"80/20 stratifié (seed={config.RANDOM_SEED}) : "
        f"{len(y_train)} train | {len(y_test)} test"
    )
    _evaluate_and_save_models(
        train_images,
        test_images,
        y_train,
        y_test,
        results_dir=results_dir,
        prefix="preliminary_",
    )
    print(
        "Note : ce test préliminaire ne mesure pas la généralisation à un "
        "nouveau participant (aucun modèle final écrasé)."
    )


def main() -> None:
    """Charge les données, compare M1..M4 et sauvegarde le modèle final M4."""
    parser = argparse.ArgumentParser(
        description="Entraîner et comparer les quatre modèles M1 à M4."
    )
    parser.add_argument(
        "--mode",
        choices=("official", "preliminary"),
        default="official",
        help="official (01+02 vs 03) ou preliminary (80/20 sur participant_01).",
    )
    parser.add_argument("--preliminary-participant", default="participant_01")
    parser.add_argument("--dataset", default=str(config.DATASET_DIR))
    parser.add_argument("--results", default=str(config.RESULTS_DIR))
    parser.add_argument("--models-dir", default=str(config.MODELS_DIR))
    parser.add_argument(
        "--participants-train",
        nargs="+",
        default=list(config.PARTICIPANTS_TRAIN),
    )
    parser.add_argument("--participant-test", default=config.PARTICIPANT_TEST)
    parser.add_argument("--threshold", type=int, default=config.BINARY_THRESHOLD)
    parser.add_argument("--gaussian", type=int, default=config.GAUSSIAN_KERNEL)
    parser.add_argument("--morph", type=int, default=config.MORPH_KERNEL)
    parser.add_argument("--min-area", type=float, default=config.MIN_CONTOUR_AREA)
    args = parser.parse_args()

    np.random.seed(config.RANDOM_SEED)
    images, y, participants, _ = load_dataset(args.dataset, strict_size=True)
    print("Images par participant et par geste :")
    for participant, counts in count_by_class(y, participants).items():
        print(f"  {participant} : {counts} (total={sum(counts.values())})")

    results_dir = Path(args.results)
    if args.mode == "preliminary":
        run_preliminary(
            images,
            y,
            participants,
            participant_id=args.preliminary_participant,
            results_dir=results_dir,
        )
        return

    if args.participant_test in args.participants_train:
        raise SystemExit(
            f"Fuite de données interdite : {args.participant_test!r} est présent "
            "à la fois dans l'entraînement et dans le test."
        )

    train_idx = [
        i for i, p in enumerate(participants) if p in args.participants_train
    ]
    test_idx = [
        i for i, p in enumerate(participants) if p == args.participant_test
    ]
    if not train_idx or not test_idx:
        raise SystemExit(
            "Séparation impossible : vérifiez les participants présents "
            f"(entraînement={args.participants_train}, test={args.participant_test})."
        )

    train_images = [images[i] for i in train_idx]
    test_images = [images[i] for i in test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    print(f"Entraînement : {len(y_train)} images | Test : {len(y_test)} images")

    results_dir.mkdir(parents=True, exist_ok=True)
    hog_path, missing_hog = save_hog_visualizations(
        images, y, output_path=results_dir / "hog_par_geste.png"
    )
    print(f"Visualisations HOG : {hog_path}")
    if missing_hog:
        print(f"Attention — gestes absents pour HOG : {missing_hog}")

    _, trained = _evaluate_and_save_models(
        train_images,
        test_images,
        y_train,
        y_test,
        results_dir=results_dir,
        prefix="",
    )

    preprocessing_params = config.PreprocessingConfig(
        threshold=args.threshold,
        gaussian_kernel=args.gaussian,
        morph_kernel=args.morph,
        min_contour_area=args.min_area,
    ).to_dict()

    final_model, final_kind = trained[config.FINAL_MODEL_NAME]
    models_dir = Path(args.models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / config.FINAL_MODEL_PATH.name
    joblib.dump(
        {
            "model_name": config.FINAL_MODEL_NAME,
            "model": final_model,
            "feature_type": final_kind,
            "hog_params": HOG_PARAMS,
            "preprocessing_params": preprocessing_params,
            "gestures": list(config.GESTURES),
            "commands": dict(config.COMMANDS),
            "random_seed": config.RANDOM_SEED,
            "participants_train": list(args.participants_train),
            "participant_test": args.participant_test,
        },
        model_path,
    )
    print(f"Tableau CSV : {csv_path}")
    print(f"Tableau Markdown : {md_path}")
    print(f"Modèle final ({config.FINAL_MODEL_NAME}) sauvegardé : {model_path}")


if __name__ == "__main__":
    main()
