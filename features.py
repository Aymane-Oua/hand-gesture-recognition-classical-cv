"""Extraction des caractéristiques et construction des matrices du dataset.

Deux représentations sont calculées sur les mêmes silhouettes binaires 64x64 :
- pixels bruts : vecteur de 4 096 valeurs flottantes dans [0, 1] ;
- HOG : histogrammes d'orientations de gradients de 1 764 caractéristiques
  (9 orientations, cellules 8x8, blocs 2x2 cellules, normalisation L2-Hys).

Exécution directe (vérification des matrices et visualisations HOG) :
    python features.py --dataset dataset
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Union

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from skimage.exposure import rescale_intensity
from skimage.feature import hog

import config
from dataset_provenance import image_provenance, load_provenance, validate_png

HOG_PARAMS: Dict[str, object] = dict(config.HOG_PARAMS)
EXPECTED_SHAPE: Tuple[int, int] = (config.SILHOUETTE_SIZE, config.SILHOUETTE_SIZE)


def _validate_silhouette(image: np.ndarray) -> np.ndarray:
    """Vérifie qu'une silhouette est bien une image 2D de taille 64x64."""
    if image is None or not isinstance(image, np.ndarray):
        raise ValueError("Silhouette invalide (tableau NumPy attendu).")
    if image.shape != EXPECTED_SHAPE:
        raise ValueError(
            f"Dimensions invalides : attendu {EXPECTED_SHAPE}, reçu {image.shape}."
        )
    return image


def extract_pixels(image: np.ndarray) -> np.ndarray:
    """Transforme une silhouette 64x64 en vecteur de 4 096 valeurs dans [0, 1]."""
    img = _validate_silhouette(image)
    vec = img.astype(np.float32).reshape(-1) / 255.0
    if vec.shape != (config.PIXELS_FEATURE_DIM,):
        raise RuntimeError(
            f"Dimension pixels inattendue : {vec.shape}, "
            f"attendu ({config.PIXELS_FEATURE_DIM},)."
        )
    return vec


def extract_hog(
    image: np.ndarray,
    visualize: bool = False,
) -> Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]:
    """Extrait le descripteur HOG (1 764 caractéristiques) d'une silhouette 64x64.

    Calcul théorique : (64/8 - 1)^2 = 7x7 blocs ; chaque bloc couvre 2x2 = 4
    cellules ; chaque cellule contient 9 orientations -> 7 * 7 * 4 * 9 = 1 764.
    """
    img = _validate_silhouette(image)
    result = hog(
        img,
        visualize=visualize,
        feature_vector=True,
        **HOG_PARAMS,
    )
    if visualize:
        features, hog_image = result
        vec = np.asarray(features, dtype=np.float32)
    else:
        vec = np.asarray(result, dtype=np.float32)
        hog_image = None

    if vec.shape != (config.HOG_FEATURE_DIM,):
        raise RuntimeError(
            f"Dimension HOG inattendue : {vec.shape}, "
            f"attendu ({config.HOG_FEATURE_DIM},)."
        )
    if visualize:
        return vec, hog_image
    return vec


def extract_features(image: np.ndarray, kind: str) -> np.ndarray:
    """Extrait le vecteur de caractéristiques selon le type ('pixels' ou 'hog')."""
    if kind == "pixels":
        return extract_pixels(image)
    if kind == "hog":
        return extract_hog(image)
    raise ValueError(
        f"Type de caractéristiques inconnu : {kind!r} (attendu : 'pixels' ou 'hog')."
    )


def load_dataset(
    root: str | Path = config.DATASET_DIR,
    strict_size: bool = True,
) -> Tuple[List[np.ndarray], np.ndarray, np.ndarray, List[Path]]:
    """Charge dataset/participant_XX/<geste>/*.png dans un ordre déterministe.

    Retourne (images, y, participants, chemins). Les matrices X_pixels et X_hog
    construites à partir de `images` correspondent donc exactement aux mêmes
    échantillons dans le même ordre.
    """
    root_path = Path(root)
    if not root_path.exists():
        raise FileNotFoundError(
            f"Dossier de dataset introuvable : {root_path}. "
            "Collectez d'abord des données avec collect_data.py."
        )

    images: List[np.ndarray] = []
    labels: List[str] = []
    participants: List[str] = []
    paths: List[Path] = []

    provenance = load_provenance(root_path)
    for participant_dir in sorted(root_path.glob("participant_*")):
        if not participant_dir.is_dir():
            continue
        for gesture in config.GESTURES:
            gesture_dir = participant_dir / gesture
            if not gesture_dir.is_dir():
                continue
            for path in sorted(gesture_dir.glob("*.png")):
                if image_provenance(path, root_path, provenance)[0] != "real":
                    continue
                img, status = validate_png(path, strict_size=strict_size)
                if status != "valide":
                    raise ValueError(f"Image invalide ({status}) : {path}")
                if img.shape != EXPECTED_SHAPE:
                    img = cv2.resize(
                        img, EXPECTED_SHAPE, interpolation=cv2.INTER_NEAREST
                    )
                images.append(img)
                labels.append(gesture)
                participants.append(participant_dir.name)
                paths.append(path)

    if not images:
        raise FileNotFoundError(
            f"Aucune image PNG trouvée dans {root_path}/participant_*/<geste>/. "
            "Collectez d'abord les données avec collect_data.py."
        )
    return images, np.array(labels), np.array(participants), paths


def build_matrices(images: List[np.ndarray]) -> Dict[str, np.ndarray]:
    """Construit X_pixels (N, 4096) et X_hog (N, 1764) sur les mêmes images."""
    if not images:
        raise ValueError("Liste d'images vide reçue dans build_matrices.")
    x_pixels = np.vstack([extract_pixels(img) for img in images])
    x_hog = np.vstack([extract_hog(img) for img in images])
    if x_pixels.shape != (len(images), config.PIXELS_FEATURE_DIM):
        raise RuntimeError(f"Forme X_pixels invalide : {x_pixels.shape}")
    if x_hog.shape != (len(images), config.HOG_FEATURE_DIM):
        raise RuntimeError(f"Forme X_hog invalide : {x_hog.shape}")
    return {"pixels": x_pixels, "hog": x_hog}


def build_dataset_matrices(
    root: str | Path = config.DATASET_DIR,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, List[np.ndarray]]:
    """Charge le dataset et retourne (X_pixels, X_hog, y, participants, images).

    Vérifie l'alignement strict des quatre tableaux sur le même nombre N
    d'échantillons et dans le même ordre déterministe.
    """
    images, y, participants, _ = load_dataset(root=root, strict_size=True)
    matrices = build_matrices(images)
    x_pixels = matrices["pixels"]
    x_hog = matrices["hog"]
    n_samples = len(images)
    if not (
        x_pixels.shape[0] == x_hog.shape[0] == len(y) == len(participants) == n_samples
    ):
        raise RuntimeError("Désalignement détecté entre X_pixels, X_hog, y et groupes.")
    return x_pixels, x_hog, y, participants, images


def count_by_class(
    labels: np.ndarray,
    participants: np.ndarray,
) -> Dict[str, Dict[str, int]]:
    """Compte les images par participant et par geste."""
    counts: Dict[str, Dict[str, int]] = {}
    for participant in sorted(set(participants)):
        counts[str(participant)] = {
            gesture: int(np.sum((participants == participant) & (labels == gesture)))
            for gesture in config.GESTURES
        }
    return counts


def save_hog_visualizations(
    images: List[np.ndarray],
    labels: np.ndarray,
    output_path: str | Path = config.RESULTS_DIR / "hog_par_geste.png",
) -> Tuple[Path, List[str]]:
    """Génère une figure comparant silhouette 64x64 et HOG pour chaque geste présent.

    Les gestes absents du dataset fourni sont signalés dans la liste retournée et
    ne sont jamais fabriqués.
    """
    if len(images) != len(labels):
        raise ValueError("Les listes images et labels doivent avoir la même taille.")

    available: List[Tuple[str, np.ndarray, np.ndarray]] = []
    missing: List[str] = []
    labels_arr = np.asarray(labels)
    for gesture in config.GESTURES:
        indices = np.where(labels_arr == gesture)[0]
        if indices.size == 0:
            missing.append(gesture)
            continue
        # Image médiane de la classe pour éviter un exemple extrême
        rep_img = images[int(indices[len(indices) // 2])]
        _, hog_img = extract_hog(rep_img, visualize=True)
        hog_rescaled = rescale_intensity(
            hog_img, in_range=(0, max(float(hog_img.max()), 1e-6))
        )
        available.append((gesture, rep_img, hog_rescaled))

    if not available:
        raise ValueError("Aucun geste reconnu dans les labels fournis.")

    n_cols = len(available)
    fig, axes = plt.subplots(2, n_cols, figsize=(2.8 * n_cols, 5.4))
    axes = np.atleast_2d(axes).reshape(2, n_cols)
    for col, (gesture, rep_img, hog_rescaled) in enumerate(available):
        axes[0, col].imshow(rep_img, cmap="gray", vmin=0, vmax=255)
        axes[0, col].set_title(gesture, fontsize=10, fontweight="bold")
        axes[0, col].axis("off")

        axes[1, col].imshow(hog_rescaled, cmap="gray")
        axes[1, col].set_title("HOG (1764)", fontsize=9)
        axes[1, col].axis("off")

    fig.suptitle(
        "Silhouettes normalisées 64x64 (haut) et visualisations HOG (bas)",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return output, missing


def main() -> None:
    """Vérifie les matrices de caractéristiques et sauvegarde la planche HOG."""
    parser = argparse.ArgumentParser(
        description="Construction des matrices pixels/HOG et visualisation HOG."
    )
    parser.add_argument(
        "--dataset",
        default=str(config.DATASET_DIR),
        help="Dossier racine du dataset (défaut : dataset).",
    )
    parser.add_argument(
        "--output",
        default=str(config.RESULTS_DIR / "hog_par_geste.png"),
        help="Chemin de sauvegarde de la visualisation HOG.",
    )
    args = parser.parse_args()

    x_pixels, x_hog, y, participants, images = build_dataset_matrices(args.dataset)
    print(f"X_pixels     : {x_pixels.shape} (dtype={x_pixels.dtype})")
    print(f"X_hog        : {x_hog.shape} (dtype={x_hog.dtype})")
    print(f"y            : {y.shape}")
    print(f"participants : {participants.shape}")
    print("Effectifs par participant :")
    for participant, counts in count_by_class(y, participants).items():
        print(f"  {participant} : {counts} (total={sum(counts.values())})")

    out_path, missing = save_hog_visualizations(images, y, output_path=args.output)
    print(f"Visualisation HOG enregistrée : {out_path}")
    if missing:
        print(f"Attention — gestes absents du dataset (non tracés) : {missing}")


if __name__ == "__main__":
    main()
