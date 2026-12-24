"""Configuration centralisée du mini-projet de reconnaissance de gestes.

Ce module regroupe l'ensemble des constantes et paramètres partagés entre la
collecte de données, le prétraitement, l'extraction de caractéristiques,
l'entraînement, l'évaluation et l'application temps réel.

Centraliser ces valeurs garantit l'utilisation exacte des mêmes paramètres et
de la même convention de miroir à toutes les étapes de la chaîne :
Webcam -> ROI -> Prétraitement -> Segmentation -> Morphologie -> Extraction ->
Normalisation -> Caractéristiques (pixels bruts ou HOG) -> k-NN ou SVM ->
Geste reconnu -> Commande.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Tuple

# ---------------------------------------------------------------------------
# Reproductibilité
# ---------------------------------------------------------------------------
RANDOM_SEED: int = 42

# ---------------------------------------------------------------------------
# Chemins relatifs du dépôt (exécuter les scripts depuis la racine du projet)
# ---------------------------------------------------------------------------
DATASET_DIR: Path = Path("dataset")
MODELS_DIR: Path = Path("models")
RESULTS_DIR: Path = Path("results")
REPORT_DIR: Path = Path("report")
FINAL_MODEL_PATH: Path = MODELS_DIR / "final_model.joblib"

# ---------------------------------------------------------------------------
# Gestes et commandes associées
# ---------------------------------------------------------------------------
GESTURES: Tuple[str, ...] = (
    "fist",
    "one_finger",
    "two_fingers",
    "open_hand",
    "thumbs_up",
)

COMMANDS: Dict[str, str] = {
    "fist": "Pause",
    "one_finger": "Sélectionner",
    "two_fingers": "Suivant",
    "open_hand": "Lecture",
    "thumbs_up": "Valider",
}

NO_HAND_LABEL: str = "Aucune main"

# ---------------------------------------------------------------------------
# Acquisition webcam et région d'intérêt (ROI)
# ---------------------------------------------------------------------------
CAMERA_INDEX: int = 0
FRAME_WIDTH: int = 640
FRAME_HEIGHT: int = 480
ROI_SIZE: int = 300
MIRROR_FRAME: bool = True  # Convention unique collecte / évaluation / temps réel

# ---------------------------------------------------------------------------
# Prétraitement, segmentation, morphologie et normalisation
# ---------------------------------------------------------------------------
GAUSSIAN_KERNEL: int = 5
GAUSSIAN_KERNELS_COMPARE: Tuple[int, ...] = (3, 5)

BINARY_THRESHOLD: int = 30
THRESHOLDS_COMPARE: Tuple[int, ...] = (15, 30, 50)

MORPH_KERNEL: int = 5
MORPH_KERNELS_COMPARE: Tuple[int, ...] = (3, 5)

MIN_CONTOUR_AREA: float = 2500.0
SILHOUETTE_SIZE: int = 64

# ---------------------------------------------------------------------------
# Caractéristiques (pixels bruts et HOG)
# ---------------------------------------------------------------------------
PIXELS_FEATURE_DIM: int = SILHOUETTE_SIZE * SILHOUETTE_SIZE  # 4096

HOG_ORIENTATIONS: int = 9
HOG_PIXELS_PER_CELL: Tuple[int, int] = (8, 8)
HOG_CELLS_PER_BLOCK: Tuple[int, int] = (2, 2)
HOG_BLOCK_NORM: str = "L2-Hys"
HOG_FEATURE_DIM: int = 1764  # (7 x 7 blocs) x (2 x 2 cellules) x 9 orientations

HOG_PARAMS: Dict[str, Any] = {
    "orientations": HOG_ORIENTATIONS,
    "pixels_per_cell": HOG_PIXELS_PER_CELL,
    "cells_per_block": HOG_CELLS_PER_BLOCK,
    "block_norm": HOG_BLOCK_NORM,
}

# ---------------------------------------------------------------------------
# Protocole dataset et séparation stricte par participant
# ---------------------------------------------------------------------------
PARTICIPANTS_TRAIN: Tuple[str, ...] = ("participant_01", "participant_02")
PARTICIPANT_TEST: str = "participant_03"
MIN_IMAGES_PER_GESTURE: int = 50
MIN_SESSIONS_PER_PARTICIPANT: int = 2

# Filtrage des images successives presque identiques lors de la collecte
MIN_CAPTURE_INTERVAL_S: float = 0.4
MIN_CAPTURE_DIFF_RATIO: float = 0.02

# ---------------------------------------------------------------------------
# Hyperparamètres initiaux prescrits pour les classificateurs (M1 à M4)
# ---------------------------------------------------------------------------
KNN_NEIGHBORS: int = 5
SVM_KERNEL: str = "rbf"
SVM_C: float = 10.0
SVM_GAMMA: str = "scale"
FINAL_MODEL_NAME: str = "M4"

# ---------------------------------------------------------------------------
# Stabilisation temporelle en temps réel
# ---------------------------------------------------------------------------
STABILIZER_WINDOW: int = 5
STABILIZER_MIN_VOTES: int = 3


@dataclass(frozen=True)
class PreprocessingConfig:
    """Regroupe les paramètres de prétraitement et de segmentation.

    Cet objet immuable est sérialisé avec le modèle entraîné afin de garantir
    la cohérence stricte entre l'entraînement et l'inférence temps réel.
    """

    frame_width: int = FRAME_WIDTH
    frame_height: int = FRAME_HEIGHT
    roi_size: int = ROI_SIZE
    mirror_frame: bool = MIRROR_FRAME
    gaussian_kernel: int = GAUSSIAN_KERNEL
    threshold: int = BINARY_THRESHOLD
    morph_kernel: int = MORPH_KERNEL
    min_contour_area: float = MIN_CONTOUR_AREA
    silhouette_size: int = SILHOUETTE_SIZE

    def to_dict(self) -> Dict[str, Any]:
        """Convertit la configuration en dictionnaire sérialisable."""
        return {
            "frame_width": self.frame_width,
            "frame_height": self.frame_height,
            "roi_size": self.roi_size,
            "mirror_frame": self.mirror_frame,
            "gaussian_kernel": self.gaussian_kernel,
            "threshold": self.threshold,
            "morph_kernel": self.morph_kernel,
            "min_contour_area": self.min_contour_area,
            "silhouette_size": self.silhouette_size,
        }


DEFAULT_PREPROCESSING_CONFIG = PreprocessingConfig()
