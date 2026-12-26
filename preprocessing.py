"""Chaîne d'acquisition et de segmentation classique de la main.

Étapes couvertes :
Webcam -> ROI (300x300) -> niveaux de gris -> flou gaussien ->
différence absolue avec l'arrière-plan calibré -> seuillage binaire ->
morphologie (ouverture puis fermeture) -> plus grand contour ->
silhouette normalisée 64x64.

Uniquement OpenCV, NumPy et Matplotlib (pour la grille de comparaison).
Aucun détecteur pré-entraîné ni réseau de neurones n'est utilisé.

Exécution directe (démonstration interactive + comparaison T / noyaux) :
    python preprocessing.py
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config

# Alias conservés pour compatibilité avec les scripts existants
GESTURES: List[str] = list(config.GESTURES)
COMMANDS: Dict[str, str] = dict(config.COMMANDS)
ROI_SIZE: int = config.ROI_SIZE
SILHOUETTE_SIZE: int = config.SILHOUETTE_SIZE


def _validate_odd_kernel(kernel_size: int, name: str) -> int:
    """Vérifie qu'une taille de noyau est un entier impair >= 1."""
    if not isinstance(kernel_size, int) or kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError(
            f"Le noyau {name} doit être un entier positif impair, "
            f"reçu : {kernel_size!r}"
        )
    return kernel_size


def open_camera(
    camera_index: int = config.CAMERA_INDEX,
    width: int = config.FRAME_WIDTH,
    height: int = config.FRAME_HEIGHT,
) -> cv2.VideoCapture:
    """Ouvre la webcam et demande la résolution, avec nettoyage si échec."""
    cap = cv2.VideoCapture(camera_index)
    try:
        if not cap.isOpened():
            raise RuntimeError(
                f"Impossible d'ouvrir la caméra d'index {camera_index}. "
                "Vérifiez qu'une webcam est branchée et non utilisée ailleurs."
            )
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    except BaseException:
        cap.release()
        raise
    return cap


def apply_mirror(
    frame: np.ndarray,
    mirror: bool = config.MIRROR_FRAME,
) -> np.ndarray:
    """Applique la convention de miroir unique du projet (flip horizontal)."""
    if frame is None or frame.size == 0:
        raise ValueError("Image vide reçue dans apply_mirror.")
    return cv2.flip(frame, 1) if mirror else frame.copy()


def default_roi(
    frame_shape: Tuple[int, ...],
    roi_size: int = ROI_SIZE,
) -> Tuple[int, int, int, int]:
    """Calcule la ROI carrée centrée : (x1, y1, x2, y2).

    Pour un flux 640x480 avec roi_size=300, retourne (170, 90, 470, 390).
    """
    height, width = frame_shape[:2]
    if height <= 0 or width <= 0:
        raise ValueError(f"Dimensions d'image invalides : {frame_shape!r}")
    size = min(roi_size, width, height)
    x1 = (width - size) // 2
    y1 = (height - size) // 2
    return x1, y1, x1 + size, y1 + size


def extract_roi(
    frame: np.ndarray,
    roi_size: int = ROI_SIZE,
) -> Tuple[np.ndarray, Tuple[int, int, int, int]]:
    """Extrait une copie de la ROI carrée centrée avant toute annotation."""
    if frame is None or frame.size == 0:
        raise ValueError("Image vide reçue dans extract_roi.")
    x1, y1, x2, y2 = default_roi(frame.shape, roi_size=roi_size)
    return frame[y1:y2, x1:x2].copy(), (x1, y1, x2, y2)


def preprocess_gray(
    roi: np.ndarray,
    gaussian_kernel: int = config.GAUSSIAN_KERNEL,
) -> np.ndarray:
    """Convertit la ROI en niveaux de gris puis applique un filtre gaussien.

    Le même prétraitement doit être appliqué à l'arrière-plan et à chaque image
    entrante afin que la différence mesure bien la main, et non un écart de
    filtrage.
    """
    if roi is None or roi.size == 0:
        raise ValueError("ROI vide reçue dans preprocess_gray.")
    k = _validate_odd_kernel(gaussian_kernel, "gaussien")
    if roi.ndim == 3:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    elif roi.ndim == 2:
        gray = roi.copy()
    else:
        raise ValueError(f"Format de ROI non supporté : shape={roi.shape}")
    return cv2.GaussianBlur(gray, (k, k), 0)


def capture_background(
    roi: np.ndarray,
    gaussian_kernel: int = config.GAUSSIAN_KERNEL,
) -> np.ndarray:
    """Mémorise une copie de la ROI vide comme arrière-plan prétraité."""
    return preprocess_gray(roi.copy(), gaussian_kernel=gaussian_kernel)


def compute_difference_and_mask(
    roi: np.ndarray,
    background: np.ndarray,
    threshold: int = config.BINARY_THRESHOLD,
    gaussian_kernel: int = config.GAUSSIAN_KERNEL,
) -> Tuple[np.ndarray, np.ndarray]:
    """Calcule la différence absolue |ROI - fond| puis applique le seuil T.

    Les pixels dont la différence dépasse T prennent la valeur 255, sinon 0.
    """
    if background is None or background.size == 0:
        raise ValueError("L'arrière-plan doit être calibré avant la segmentation.")
    if not (0 <= threshold <= 255):
        raise ValueError(f"Le seuil T doit être dans [0, 255], reçu : {threshold!r}")
    current = preprocess_gray(roi, gaussian_kernel=gaussian_kernel)
    if current.shape != background.shape:
        raise ValueError(
            f"Dimensions incompatibles entre la ROI ({current.shape}) "
            f"et l'arrière-plan ({background.shape}). Recalibrez avec 'b'."
        )
    difference = cv2.absdiff(current, background)
    _, mask_raw = cv2.threshold(difference, threshold, 255, cv2.THRESH_BINARY)
    return difference, mask_raw


def apply_morphology(
    mask_raw: np.ndarray,
    morph_kernel: int = config.MORPH_KERNEL,
) -> np.ndarray:
    """Nettoie le masque binaire par ouverture puis fermeture morphologiques.

    - Ouverture (érosion puis dilatation) : supprime les petits parasites.
    - Fermeture (dilatation puis érosion) : comble les petits trous internes.
    """
    if mask_raw is None or mask_raw.size == 0:
        raise ValueError("Masque vide reçu dans apply_morphology.")
    k = _validate_odd_kernel(morph_kernel, "morphologique")
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    opened = cv2.morphologyEx(mask_raw, cv2.MORPH_OPEN, kernel)
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)
    return closed


def normalize_silhouette(
    silhouette: np.ndarray,
    size: int = SILHOUETTE_SIZE,
) -> np.ndarray:
    """Redimensionne en gardant le ratio largeur/hauteur et centre sur size×size.

    Utilise cv2.INTER_NEAREST pour conserver les valeurs binaires strictes (0/255)
    et cv2.copyMakeBorder pour centrer la silhouette sur un fond noir.
    """
    if size <= 0:
        raise ValueError(f"La taille cible doit être > 0, reçu : {size!r}")
    if silhouette is None or silhouette.size == 0:
        return np.zeros((size, size), dtype=np.uint8)
    if silhouette.ndim != 2:
        raise ValueError(
            f"La silhouette à normaliser doit être 2D, reçu : shape={silhouette.shape}"
        )
    h, w = silhouette.shape
    scale = size / max(h, w)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized = cv2.resize(silhouette, (new_w, new_h), interpolation=cv2.INTER_NEAREST)
    top = (size - new_h) // 2
    bottom = size - new_h - top
    left = (size - new_w) // 2
    right = size - new_w - left
    normalized = cv2.copyMakeBorder(
        resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=0
    )
    return np.where(normalized > 0, 255, 0).astype(np.uint8)


def extract_largest_contour_silhouette(
    mask_clean: np.ndarray,
    min_area: float = config.MIN_CONTOUR_AREA,
    silhouette_size: int = SILHOUETTE_SIZE,
) -> Tuple[
    bool,
    Optional[np.ndarray],
    Optional[Tuple[int, int, int, int]],
    Optional[np.ndarray],
    float,
]:
    """Extrait le plus grand contour externe et sa silhouette normalisée.

    La silhouette est construite par bitwise_and entre le masque du seul contour
    retenu et mask_clean : les autres objets sont exclus tout en préservant
    d'éventuels trous internes légitimes (ex. espace entre doigts joints).
    """
    if mask_clean is None or mask_clean.size == 0 or mask_clean.ndim != 2:
        raise ValueError("Masque nettoyé 2D non vide attendu.")
    contours, _ = cv2.findContours(
        mask_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return False, None, None, None, 0.0

    contour = max(contours, key=cv2.contourArea)
    area = float(cv2.contourArea(contour))
    if area < min_area:
        return False, contour, None, None, area

    x, y, w, h = cv2.boundingRect(contour)
    contour_mask = np.zeros_like(mask_clean)
    cv2.drawContours(contour_mask, [contour], -1, 255, thickness=cv2.FILLED)
    isolated = cv2.bitwise_and(contour_mask, mask_clean)
    crop = isolated[y:y + h, x:x + w]
    silhouette = normalize_silhouette(crop, size=silhouette_size)
    return True, contour, (x, y, w, h), silhouette, area


@dataclass
class SegmentationResult:
    """Résultat complet d'une itération de segmentation sur une ROI."""

    present: bool
    difference: np.ndarray
    mask_raw: np.ndarray
    mask_clean: np.ndarray
    contour: Optional[np.ndarray] = None
    bbox: Optional[Tuple[int, int, int, int]] = None
    silhouette: Optional[np.ndarray] = None
    area: float = 0.0


def segment_hand(
    roi: np.ndarray,
    background: np.ndarray,
    threshold: int = config.BINARY_THRESHOLD,
    gaussian_kernel: int = config.GAUSSIAN_KERNEL,
    morph_kernel: int = config.MORPH_KERNEL,
    min_area: float = config.MIN_CONTOUR_AREA,
) -> SegmentationResult:
    """Exécute la segmentation complète de la main dans la ROI."""
    difference, mask_raw = compute_difference_and_mask(
        roi,
        background,
        threshold=threshold,
        gaussian_kernel=gaussian_kernel,
    )
    mask_clean = apply_morphology(mask_raw, morph_kernel=morph_kernel)
    present, contour, bbox, silhouette, area = extract_largest_contour_silhouette(
        mask_clean,
        min_area=min_area,
        silhouette_size=SILHOUETTE_SIZE,
    )
    return SegmentationResult(
        present=present,
        difference=difference,
        mask_raw=mask_raw,
        mask_clean=mask_clean,
        contour=contour,
        bbox=bbox,
        silhouette=silhouette,
        area=area,
    )


def _label(img: np.ndarray, text: str) -> np.ndarray:
    """Ajoute un bandeau de titre noir lisible en haut d'une vignette."""
    out = img.copy()
    cv2.rectangle(out, (0, 0), (out.shape[1], 24), (0, 0, 0), -1)
    cv2.putText(
        out, text, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.52,
        (255, 255, 255), 1, cv2.LINE_AA
    )
    return out


def make_debug_view(
    roi: np.ndarray,
    result: Optional[SegmentationResult],
    panel: int = 300,
) -> np.ndarray:
    """Construit une planche 2x3 des étapes de segmentation de la main."""
    roi_view = cv2.resize(roi, (panel, panel))
    if result is None:
        blank = np.zeros((panel, panel, 3), dtype=np.uint8)
        titles = [
            "Difference",
            "Masque brut",
            "Masque nettoye",
            "Contour retenu",
            f"Silhouette {SILHOUETTE_SIZE}x{SILHOUETTE_SIZE}",
        ]
        panels = [_label(roi_view, "ROI (appuyer sur b)")] + [
            _label(blank.copy(), t) for t in titles
        ]
    else:
        contour_view = roi_view.copy()
        if result.contour is not None:
            scale = panel / roi.shape[1]
            cnt = (result.contour.astype(np.float32) * scale).astype(np.int32)
            color = (0, 255, 0) if result.present else (0, 165, 255)
            cv2.drawContours(contour_view, [cnt], -1, color, 2)
            if result.bbox is not None:
                x, y, w, h = [int(v * scale) for v in result.bbox]
                cv2.rectangle(contour_view, (x, y), (x + w, y + h), (255, 0, 0), 2)
        sil = (
            result.silhouette
            if result.silhouette is not None
            else np.zeros((SILHOUETTE_SIZE, SILHOUETTE_SIZE), dtype=np.uint8)
        )
        sil_view = cv2.resize(sil, (panel, panel), interpolation=cv2.INTER_NEAREST)
        panels = [
            _label(roi_view, "ROI"),
            _label(
                cv2.cvtColor(
                    cv2.resize(result.difference, (panel, panel)), cv2.COLOR_GRAY2BGR
                ),
                "Difference",
            ),
            _label(
                cv2.cvtColor(
                    cv2.resize(
                        result.mask_raw, (panel, panel), interpolation=cv2.INTER_NEAREST
                    ),
                    cv2.COLOR_GRAY2BGR,
                ),
                "Masque brut",
            ),
            _label(
                cv2.cvtColor(
                    cv2.resize(
                        result.mask_clean,
                        (panel, panel),
                        interpolation=cv2.INTER_NEAREST,
                    ),
                    cv2.COLOR_GRAY2BGR,
                ),
                "Masque nettoye",
            ),
            _label(contour_view, "Contour retenu"),
            _label(
                cv2.cvtColor(sil_view, cv2.COLOR_GRAY2BGR),
                f"Silhouette {SILHOUETTE_SIZE}x{SILHOUETTE_SIZE}",
            ),
        ]
    return np.vstack([np.hstack(panels[:3]), np.hstack(panels[3:])])


def save_parameter_comparison(
    roi: np.ndarray,
    raw_background: np.ndarray,
    output_path: Path | str = config.RESULTS_DIR / "comparaison_seuils_noyaux.png",
    thresholds: Tuple[int, ...] = config.THRESHOLDS_COMPARE,
    gaussian_kernels: Tuple[int, ...] = config.GAUSSIAN_KERNELS_COMPARE,
    morph_kernels: Tuple[int, ...] = config.MORPH_KERNELS_COMPARE,
    reference_threshold: int = config.BINARY_THRESHOLD,
) -> Path:
    """Sauvegarde une grille comparant seuils T, noyaux gaussiens et morphologiques.

    Les deux images (ROI courante et arrière-plan brut) sont prétraitées avec
    le même noyau gaussien pour chaque comparaison.
    """
    n_g = len(gaussian_kernels)
    n_cols = max(len(thresholds), len(morph_kernels))
    n_rows = 2 * n_g

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3.4 * n_cols, 3.1 * n_rows))
    axes = np.atleast_2d(axes)

    # Bloc supérieur : comparaison des seuils T x noyaux gaussiens (avant morphologie)
    for row_idx, g_k in enumerate(gaussian_kernels):
        bg_gray = capture_background(raw_background, gaussian_kernel=g_k)
        for col_idx in range(n_cols):
            ax = axes[row_idx, col_idx]
            if col_idx >= len(thresholds):
                ax.axis("off")
                continue
            thr = thresholds[col_idx]
            _, mask_raw = compute_difference_and_mask(
                roi, bg_gray, threshold=thr, gaussian_kernel=g_k
            )
            fg_pct = 100.0 * float(np.count_nonzero(mask_raw)) / mask_raw.size
            ax.imshow(mask_raw, cmap="gray", vmin=0, vmax=255)
            ax.set_title(f"Brut | G={g_k}x{g_k}, T={thr} ({fg_pct:.1f}%)", fontsize=9)
            ax.axis("off")

    # Bloc inférieur : comparaison des noyaux morphologiques x gaussiens à T fixé
    for offset, g_k in enumerate(gaussian_kernels):
        row_idx = n_g + offset
        bg_gray = capture_background(raw_background, gaussian_kernel=g_k)
        _, mask_raw = compute_difference_and_mask(
            roi, bg_gray, threshold=reference_threshold, gaussian_kernel=g_k
        )
        for col_idx in range(n_cols):
            ax = axes[row_idx, col_idx]
            if col_idx >= len(morph_kernels):
                ax.axis("off")
                continue
            m_k = morph_kernels[col_idx]
            mask_clean = apply_morphology(mask_raw, morph_kernel=m_k)
            fg_pct = 100.0 * float(np.count_nonzero(mask_clean)) / mask_clean.size
            ax.imshow(mask_clean, cmap="gray", vmin=0, vmax=255)
            ax.set_title(
                f"Morpho | T={reference_threshold}, G={g_k}x{g_k}, "
                f"M={m_k}x{m_k} ({fg_pct:.1f}%)",
                fontsize=9,
            )
            ax.axis("off")

    fig.suptitle(
        "Comparaison seuillage (T=15/30/50), flou gaussien et morphologie (3x3 / 5x5)",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return output


def run_calibration_demo(camera_index: int = config.CAMERA_INDEX) -> None:
    """Lance la démonstration interactive de la phase 2 à la webcam.

    Touches :
        b : calibrer / recalibrer l'arrière-plan (ROI vide)
        t : changer le seuil T (15 -> 30 -> 50)
        g : changer le noyau gaussien (3 -> 5)
        m : changer le noyau morphologique (3 -> 5)
        c : enregistrer la grille de comparaison et les étapes dans results/
        q : quitter proprement
    """
    cap = open_camera(camera_index, config.FRAME_WIDTH, config.FRAME_HEIGHT)
    t_idx = config.THRESHOLDS_COMPARE.index(config.BINARY_THRESHOLD)
    g_idx = config.GAUSSIAN_KERNELS_COMPARE.index(config.GAUSSIAN_KERNEL)
    m_idx = config.MORPH_KERNELS_COMPARE.index(config.MORPH_KERNEL)

    raw_background: Optional[np.ndarray] = None
    background_gray: Optional[np.ndarray] = None

    print("Phase 2 — Calibration et segmentation.")
    print("1) Videz la ROI et appuyez sur 'b' pour mémoriser l'arrière-plan.")
    print("2) Placez votre main dans la ROI.")
    print(
        "Touches : b=calibrer | t=seuil T | g=gaussien | m=morpho | "
        "c=comparer | q=quitter"
    )

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("Image non acquise, nouvelle tentative...")
                continue

            frame = apply_mirror(frame, config.MIRROR_FRAME)
            # Extraction avec .copy() AVANT tout dessin sur l'image affichée
            roi, (x1, y1, x2, y2) = extract_roi(frame, config.ROI_SIZE)
            display = frame.copy()

            threshold = config.THRESHOLDS_COMPARE[t_idx]
            gaussian_k = config.GAUSSIAN_KERNELS_COMPARE[g_idx]
            morph_k = config.MORPH_KERNELS_COMPARE[m_idx]

            result: Optional[SegmentationResult] = None
            if background_gray is not None:
                result = segment_hand(
                    roi,
                    background_gray,
                    threshold=threshold,
                    gaussian_kernel=gaussian_k,
                    morph_kernel=morph_k,
                    min_area=config.MIN_CONTOUR_AREA,
                )
                status = (
                    f"Main detectee (aire={result.area:.0f})"
                    if result.present
                    else config.NO_HAND_LABEL
                )
                roi_color = (0, 255, 0) if result.present else (0, 165, 255)
            else:
                status = "Calibration requise : ROI vide puis touche 'b'"
                roi_color = (0, 200, 255)

            cv2.rectangle(display, (x1, y1), (x2, y2), roi_color, 2)
            params_text = (
                f"T={threshold} | G={gaussian_k}x{gaussian_k} | "
                f"M={morph_k}x{morph_k}"
            )
            cv2.rectangle(display, (0, 0), (display.shape[1], 56), (0, 0, 0), -1)
            cv2.putText(
                display, status, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.62,
                roi_color, 2, cv2.LINE_AA
            )
            cv2.putText(
                display, params_text, (10, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (255, 255, 255), 1, cv2.LINE_AA
            )

            cv2.imshow("Flux webcam - ROI 300x300", display)
            cv2.imshow("Etapes de segmentation", make_debug_view(roi, result))

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("b"):
                raw_background = roi.copy()
                background_gray = capture_background(raw_background, gaussian_k)
                print(f"Arrière-plan mémorisé (G={gaussian_k}x{gaussian_k}).")
            elif key == ord("t"):
                t_idx = (t_idx + 1) % len(config.THRESHOLDS_COMPARE)
                print(f"Seuil T = {config.THRESHOLDS_COMPARE[t_idx]}")
            elif key == ord("g"):
                g_idx = (g_idx + 1) % len(config.GAUSSIAN_KERNELS_COMPARE)
                new_g = config.GAUSSIAN_KERNELS_COMPARE[g_idx]
                if raw_background is not None:
                    background_gray = capture_background(raw_background, new_g)
                print(f"Noyau gaussien = {new_g}x{new_g}")
            elif key == ord("m"):
                m_idx = (m_idx + 1) % len(config.MORPH_KERNELS_COMPARE)
                new_m = config.MORPH_KERNELS_COMPARE[m_idx]
                print(f"Noyau morphologique = {new_m}x{new_m}")
            elif key == ord("c"):
                if raw_background is None or result is None:
                    print("Calibrez d'abord l'arrière-plan avec 'b' (ROI vide).")
                else:
                    comp_path = save_parameter_comparison(roi, raw_background)
                    steps_path = config.RESULTS_DIR / "etapes_segmentation.png"
                    steps_path.parent.mkdir(parents=True, exist_ok=True)
                    cv2.imwrite(str(steps_path), make_debug_view(roi, result))
                    print(f"Comparaison enregistrée : {comp_path}")
                    print(f"Étapes enregistrées : {steps_path}")
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main() -> None:
    """Point d'entrée CLI de la démonstration de segmentation (phase 2)."""
    parser = argparse.ArgumentParser(
        description="Calibration de l'arrière-plan et comparaison de segmentation."
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=config.CAMERA_INDEX,
        help="Index de la caméra OpenCV (défaut : 0).",
    )
    args = parser.parse_args()
    run_calibration_demo(camera_index=args.camera)


if __name__ == "__main__":
    main()
