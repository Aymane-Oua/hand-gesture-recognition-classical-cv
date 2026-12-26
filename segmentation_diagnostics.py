"""Observation de la segmentation, indépendante du pipeline de reconnaissance.

Le masque après opening est recalculé pour l'affichage uniquement. Le masque
closing, le contour retenu et la silhouette viennent du résultat existant.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

import config
from preprocessing import SegmentationResult

DIAGNOSTIC_WINDOW = "Diagnostic segmentation (d)"
CONTOURS_WINDOW = "Contours et aires ([ / ])"
PAGE_ROWS = 14
STAGES = ("brut", "opening", "closing")


@dataclass
class ContourObservation:
    """Décrit un candidat sans modifier son contour ni sa sélection."""

    stage: str
    number: int
    area: float
    bbox: tuple[int, int, int, int]
    points: np.ndarray
    selected: bool


@dataclass
class SegmentationObservation:
    """Regroupe les données de la trame et les mesures du diagnostic."""

    roi: Optional[np.ndarray]
    background: Optional[np.ndarray]
    result: Optional[SegmentationResult]
    opening: Optional[np.ndarray]
    contours: dict[str, list[ContourObservation]]
    masks: dict[str, dict]
    threshold: int
    gaussian_kernel: int
    morph_kernel: int
    min_area: float
    status: str
    frame_available: bool

    @property
    def rows(self) -> list[ContourObservation]:
        """Retourne tous les contours des trois étapes, sans troncature."""
        return [item for stage in STAGES for item in self.contours[stage]]

    @property
    def pages(self) -> int:
        """Compte les pages nécessaires, y compris la page vide explicite."""
        return max(1, (len(self.rows) + PAGE_ROWS - 1) // PAGE_ROWS)


def _mask_measurements(mask: Optional[np.ndarray]) -> dict:
    """Mesure les tableaux originaux, jamais leurs vignettes annotées."""
    if mask is None:
        return {"white": None, "values": []}
    return {
        "white": int(np.count_nonzero(mask == 255)),
        "values": np.unique(mask).tolist(),
    }


def observe_segmentation(
    roi: Optional[np.ndarray],
    background: Optional[np.ndarray],
    result: Optional[SegmentationResult],
    *,
    threshold: int = config.BINARY_THRESHOLD,
    gaussian_kernel: int = config.GAUSSIAN_KERNEL,
    morph_kernel: int = config.MORPH_KERNEL,
    min_area: float = config.MIN_CONTOUR_AREA,
    frame_available: bool = True,
) -> SegmentationObservation:
    """Observe un résultat existant sans refaire ni influencer la sélection."""
    if not frame_available or background is None:
        result = None
    opening = None
    masks = dict.fromkeys(STAGES)
    contours = {stage: [] for stage in STAGES}
    if result is not None:
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (morph_kernel, morph_kernel)
        )
        opening = cv2.morphologyEx(result.mask_raw, cv2.MORPH_OPEN, kernel)
        masks = {"brut": result.mask_raw, "opening": opening,
                 "closing": result.mask_clean}
        for stage, mask in masks.items():
            candidates, _ = cv2.findContours(
                mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            candidates = sorted(candidates, key=cv2.contourArea, reverse=True)
            for number, contour in enumerate(candidates, 1):
                selected = (
                    stage == "closing" and result.contour is not None
                    and np.array_equal(contour, result.contour)
                )
                contours[stage].append(ContourObservation(
                    stage=stage, number=number,
                    area=float(cv2.contourArea(contour)),
                    bbox=cv2.boundingRect(contour), points=contour,
                    selected=selected,
                ))
    if not frame_available:
        status = "IMAGE INDISPONIBLE - pas de masque courant"
    elif background is None:
        status = "NON CALIBRE - ROI vide puis b"
    elif result is None:
        status = "ATTENTE DU RESULTAT DE SEGMENTATION"
    elif result.contour is None:
        status = "REJET : aucun contour"
    elif result.area < min_area:
        status = "REJET : aire inferieure au minimum"
    elif result.silhouette is None or not np.any(result.silhouette):
        status = "REJET/ANOMALIE : silhouette absente ou vide"
    elif result.present:
        status = "ACCEPTE par la regle d'aire (pas une preuve de main)"
    else:
        status = "REJET par le pipeline"
    return SegmentationObservation(
        roi=roi if frame_available else None, background=background,
        result=result, opening=opening, contours=contours,
        masks={stage: _mask_measurements(mask)
               for stage, mask in masks.items()},
        threshold=threshold, gaussian_kernel=gaussian_kernel,
        morph_kernel=morph_kernel, min_area=min_area, status=status,
        frame_available=frame_available,
    )


def _panel(image: Optional[np.ndarray], title: str, size: int) -> np.ndarray:
    """Ajoute un bandeau séparé sans masquer les pixels de la vignette."""
    header = np.zeros((24, size, 3), np.uint8)
    cv2.putText(header, title, (5, 16), cv2.FONT_HERSHEY_SIMPLEX,
                0.4, (255, 255, 255), 1, cv2.LINE_AA)
    if image is None:
        pixels = np.zeros((size, size, 3), np.uint8)
    else:
        pixels = cv2.resize(
            image, (size, size), interpolation=cv2.INTER_NEAREST
        )
        if pixels.ndim == 2:
            pixels = cv2.cvtColor(pixels, cv2.COLOR_GRAY2BGR)
    return np.vstack((header, pixels))


def render_diagnostic_grid(
    observation: SegmentationObservation, panel: int = 200,
) -> np.ndarray:
    """Dessine neuf panneaux et les mesures sans annoter les données source."""
    obs = observation
    result = obs.result
    roi = obs.roi
    all_view = roi.copy() if roi is not None else None
    selected_view = roi.copy() if roi is not None else None
    if all_view is not None:
        for item in obs.contours["closing"]:
            color = (0, 255, 0) if item.selected else (255, 255, 0)
            cv2.drawContours(all_view, [item.points], -1, color, 1)
            x, y, _, _ = item.bbox
            label = f"C{item.number} A={item.area:.1f}"
            width = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.35, 1
            )[0][0]
            point = (max(0, min(x, roi.shape[1] - width)), max(12, y - 3))
            cv2.putText(all_view, label, point, cv2.FONT_HERSHEY_SIMPLEX,
                        0.35, color, 1, cv2.LINE_AA)
    candidate_bbox = None
    if selected_view is not None and result is not None:
        if result.contour is not None:
            color = (0, 255, 0) if result.present else (0, 165, 255)
            cv2.drawContours(selected_view, [result.contour], -1, color, 2)
            candidate_bbox = cv2.boundingRect(result.contour)
            x, y, w, h = candidate_bbox
            cv2.rectangle(selected_view, (x, y), (x + w, y + h),
                          (255, 0, 0), 2)
    entries = [
        (roi, "ROI originale"),
        (obs.background, "Fond calibre (gris filtre)"),
        (result.difference if result else None, "Absdiff"),
        (result.mask_raw if result else None, "Apres threshold"),
        (obs.opening, "Apres opening"),
        (result.mask_clean if result else None, "Apres closing"),
        (all_view, "Tous contours closing"),
        (selected_view, "Candidat + bbox"),
        (result.silhouette if result else None, "Silhouette finale 64x64"),
    ]
    tiles = [_panel(image, title, panel) for image, title in entries]
    grid = np.vstack([np.hstack(tiles[i:i + 3]) for i in (0, 3, 6)])
    calibrated = "oui" if obs.background is not None else "non"
    counts = "/".join(str(len(obs.contours[s])) for s in STAGES)
    whites = "/".join(str(obs.masks[s]["white"]) for s in STAGES)
    values = " / ".join(str(obs.masks[s]["values"]) for s in STAGES)
    diff = result.difference if result else None
    diff_range = f"{diff.min()}..{diff.max()}" if diff is not None else "-"
    area = f"{result.area:.1f}" if result else "-"
    lines = [
        f"Calibration={calibrated} | image valide={obs.frame_available}",
        f"T>{obs.threshold} G={obs.gaussian_kernel} M={obs.morph_kernel} "
        f"A_min={obs.min_area:g} | contours B/O/C={counts}",
        f"Aire retenue={area} | bbox candidat={candidate_bbox}",
        f"D min/max={diff_range} | blancs B/O/C={whites}",
        f"Valeurs B/O/C : {values}",
        obs.status,
    ]
    footer = np.zeros((len(lines) * 20 + 8, grid.shape[1], 3), np.uint8)
    for index, text in enumerate(lines):
        cv2.putText(footer, text, (5, 17 + index * 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                    (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack((grid, footer))


def render_contour_table(
    observation: SegmentationObservation, page: int = 0,
) -> np.ndarray:
    """Affiche une page ; toutes les lignes restent accessibles avec [ et ]."""
    page = max(0, min(page, observation.pages - 1))
    rows = observation.rows[page * PAGE_ROWS:(page + 1) * PAGE_ROWS]
    view = np.zeros((100 + PAGE_ROWS * 23, 900, 3), np.uint8)
    lines = [
        f"Contours externes brut/opening/closing - page {page + 1}"
        f"/{observation.pages} - [ precedent / ] suivant",
        observation.status,
        "* = candidat choisi par le pipeline (peut etre rejete)",
    ]
    for index, text in enumerate(lines):
        cv2.putText(view, text, (8, 20 + index * 23),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (255, 255, 255), 1, cv2.LINE_AA)
    if not rows:
        cv2.putText(view, "Aucun contour disponible.", (8, 105),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (0, 200, 255), 1, cv2.LINE_AA)
    for index, item in enumerate(rows):
        marker = "*" if item.selected else " "
        text = (f"{marker} {item.stage} #{item.number} "
                f"aire={item.area:.1f} bbox={item.bbox}")
        color = (0, 255, 255) if item.selected else (255, 255, 255)
        cv2.putText(view, text, (8, 100 + index * 23),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)
    return view


class SegmentationDiagnostic:
    """Gère uniquement les fenêtres optionnelles et leur pagination."""

    def __init__(self) -> None:
        self.enabled = False
        self.opened = False
        self.page = 0
        self.pages = 1
        self.last_observation: Optional[SegmentationObservation] = None

    def handle_key(self, key: int) -> None:
        """Bascule d sans calibration ni action sur le classificateur."""
        if key == ord("d"):
            self.enabled = not self.enabled
            self.page = 0
            if not self.enabled:
                self.close()
            state = "active" if self.enabled else "desactive"
            print(f"[DIAGNOSTIC] {state} ; [ / ] parcourent les contours.")
        elif self.enabled and key in (ord("["), ord("]")):
            step = 1 if key == ord("]") else -1
            self.page = (self.page + step) % self.pages

    def show(self, roi, background, result, params, *, available=True) -> None:
        """Ne calcule aucune mesure tant que le mode reste désactivé."""
        if not self.enabled:
            return
        obs = observe_segmentation(
            roi, background, result, threshold=params["threshold"],
            gaussian_kernel=params["gaussian_kernel"],
            morph_kernel=params["morph_kernel"],
            min_area=params["min_contour_area"], frame_available=available,
        )
        self.last_observation = obs
        self.pages = obs.pages
        self.page = min(self.page, self.pages - 1)
        if not self.opened:
            self.opened = True
            cv2.namedWindow(DIAGNOSTIC_WINDOW, cv2.WINDOW_NORMAL)
            cv2.namedWindow(CONTOURS_WINDOW, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(DIAGNOSTIC_WINDOW, 680, 800)
            cv2.resizeWindow(CONTOURS_WINDOW, 900, 422)
        cv2.imshow(DIAGNOSTIC_WINDOW, render_diagnostic_grid(obs))
        cv2.imshow(CONTOURS_WINDOW, render_contour_table(obs, self.page))

    def close(self) -> None:
        """Ferme les fenêtres créées, même si elles ont déjà disparu."""
        if self.opened:
            for name in (DIAGNOSTIC_WINDOW, CONTOURS_WINDOW):
                try:
                    cv2.destroyWindow(name)
                except cv2.error:
                    pass
        self.opened = False
        self.last_observation = None
