"""Application temps réel de reconnaissance de gestes et diaporama commandé.

Chaîne exécutée à chaque image :
Webcam -> ROI 300x300 (copie avant annotation) -> segmentation -> silhouette
64x64 -> (si main présente uniquement) caractéristiques -> prédiction ->
stabilisation (deque maxlen=5, majorité >= 3) -> commande unique (réarmée au
retrait de la main).

Commandes du diaporama :
    open_hand   -> Lecture (défilement automatique toutes les 2 secondes)
    fist        -> Pause
    one_finger  -> Sélectionner la diapositive courante
    two_fingers -> Suivant
    thumbs_up   -> Valider la sélection (ou la diapositive courante)

Touches clavier :
    b   calibrer / recalibrer l'arrière-plan (ROI vide)
    s   sauvegarder la capture des étapes de traitement dans results/
    q   quitter proprement

Usage :
    python app.py
"""

from __future__ import annotations

import argparse
import time
from collections import Counter, deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional

import cv2
import joblib
import numpy as np

import config
from features import extract_features
from preprocessing import (
    SegmentationResult,
    apply_mirror,
    capture_background,
    extract_roi,
    make_debug_view,
    open_camera,
    segment_hand,
)


def _to_opencv_ascii(text: str) -> str:
    """Remplace les accents pour un rendu propre avec cv2.FONT_HERSHEY."""
    table = str.maketrans("éèêëàâîïôùûçÉÈÊËÀÂÎÏÔÙÛÇ", "eeeeaaiiouucEEEEAAIIOUUC")
    return text.translate(table)


class GestureStabilizer:
    """Stabilise les prédictions via deque(maxlen=5) et Counter.

    - Aucune validation avant d'avoir accumulé `window` (5) prédictions.
    - Confirme un geste si au moins `min_votes` (3) prédictions concordent.
    - Déclenche la commande une seule fois par nouveau geste confirmé.
    - Réinitialise l'historique et réarme la commande quand la main disparaît.
    """

    def __init__(
        self,
        window: int = config.STABILIZER_WINDOW,
        min_votes: int = config.STABILIZER_MIN_VOTES,
    ) -> None:
        if window <= 0 or min_votes <= 0 or min_votes > window:
            raise ValueError(
                f"Paramètres de stabilisation invalides : "
                f"window={window}, min_votes={min_votes}."
            )
        self.window = window
        self.min_votes = min_votes
        self.history: Deque[str] = deque(maxlen=window)
        self.last_triggered: Optional[str] = None

    def update(self, prediction: Optional[str]) -> Optional[str]:
        """Retourne le nouveau geste confirmé à déclencher, sinon None."""
        if prediction is None:
            self.history.clear()
            self.last_triggered = None
            return None
        self.history.append(prediction)
        if len(self.history) < self.window:
            return None
        gesture, votes = Counter(self.history).most_common(1)[0]
        if votes < self.min_votes or gesture == self.last_triggered:
            return None
        self.last_triggered = gesture
        return gesture

    @property
    def stable_gesture(self) -> Optional[str]:
        """Retourne le geste majoritaire courant s'il atteint min_votes."""
        if len(self.history) < self.window:
            return None
        gesture, votes = Counter(self.history).most_common(1)[0]
        return gesture if votes >= self.min_votes else None


class Slideshow:
    """Application de démonstration : diaporama simple dans une fenêtre OpenCV."""

    def __init__(
        self,
        n_slides: int = 5,
        commands: Optional[Dict[str, str]] = None,
    ) -> None:
        self.n_slides = n_slides
        self.commands: Dict[str, str] = dict(commands or config.COMMANDS)
        self.index = 0
        self.playing = False
        self.selected: Optional[int] = None
        self.validated: Optional[int] = None
        self.last_advance = time.time()

    def apply(self, gesture: str) -> str:
        """Exécute la commande associée au geste confirmé et retourne son nom."""
        command = self.commands[gesture]
        if command == "Lecture":
            self.playing = True
        elif command == "Pause":
            self.playing = False
        elif command == "Sélectionner":
            self.selected = self.index
        elif command == "Suivant":
            self.index = (self.index + 1) % self.n_slides
            self.last_advance = time.time()
        elif command == "Valider":
            self.validated = self.selected if self.selected is not None else self.index
        return command

    def tick(self, now: Optional[float] = None) -> None:
        """Avance automatiquement toutes les 2 s lorsque le mode Lecture est actif."""
        current = time.time() if now is None else now
        if self.playing and current - self.last_advance >= 2.0:
            self.index = (self.index + 1) % self.n_slides
            self.last_advance = current

    def render(self, width: int = 640, height: int = 420) -> np.ndarray:
        """Construit l'image BGR de la diapositive active."""
        colors = [
            (31, 78, 121),
            (20, 143, 119),
            (211, 84, 0),
            (125, 60, 152),
            (192, 57, 43),
        ]
        img = np.zeros((height, width, 3), dtype=np.uint8)
        img[:] = colors[self.index % len(colors)]
        cv2.putText(
            img,
            f"Diapositive {self.index + 1}/{self.n_slides}",
            (30, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.4,
            (255, 255, 255),
            3,
            cv2.LINE_AA,
        )
        state = "LECTURE" if self.playing else "PAUSE"
        cv2.putText(
            img, state, (30, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.0,
            (255, 255, 0), 2, cv2.LINE_AA
        )
        if self.selected is not None:
            cv2.putText(
                img,
                f"Selection : diapositive {self.selected + 1}",
                (30, 210),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
        if self.validated is not None:
            cv2.putText(
                img,
                f"VALIDE : diapositive {self.validated + 1}",
                (30, 270),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
        cv2.putText(
            img,
            "open_hand=Lecture  fist=Pause  one_finger=Selectionner",
            (30, height - 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            "two_fingers=Suivant  thumbs_up=Valider",
            (30, height - 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
        return img


def load_model_bundle(model_path: Path | str) -> Dict[str, Any]:
    """Charge le modèle sauvegardé et valide les champs essentiels."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {path}. "
            "Collectez le dataset puis lancez d'abord train.py."
        )
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or "model" not in bundle:
        raise ValueError(f"Format de modèle invalide dans {path}.")
    if "feature_type" not in bundle:
        raise ValueError(f"Champ 'feature_type' manquant dans {path}.")
    return bundle


def resolve_preprocessing_params(
    bundle: Dict[str, Any],
    args: argparse.Namespace,
) -> Dict[str, Any]:
    """Utilise les paramètres sauvegardés avec le modèle (surcharge CLI possible)."""
    params = config.DEFAULT_PREPROCESSING_CONFIG.to_dict()
    saved_params = bundle.get("preprocessing_params")
    if isinstance(saved_params, dict):
        params.update(saved_params)
    if args.threshold is not None:
        params["threshold"] = args.threshold
    if args.gaussian is not None:
        params["gaussian_kernel"] = args.gaussian
    if args.morph is not None:
        params["morph_kernel"] = args.morph
    if args.min_area is not None:
        params["min_contour_area"] = args.min_area
    return params


def save_processing_snapshot(
    view: np.ndarray,
    webcam_display: np.ndarray,
    label_name: str,
    results_dir: Path,
) -> Path:
    """Sauvegarde les étapes de traitement et le flux annoté dans results/."""
    results_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_name = label_name.lower().replace(" ", "_")
    steps_path = results_dir / f"capture_{safe_name}_{stamp}.png"
    flux_path = results_dir / f"flux_{safe_name}_{stamp}.png"
    if not cv2.imwrite(str(steps_path), view):
        raise OSError(f"Échec d'écriture de la capture : {steps_path}")
    if not cv2.imwrite(str(flux_path), webcam_display):
        raise OSError(f"Échec d'écriture du flux : {flux_path}")
    return steps_path


def parse_args() -> argparse.Namespace:
    """Parse les arguments CLI de l'application temps réel."""
    parser = argparse.ArgumentParser(
        description="Reconnaissance de gestes de la main en temps réel."
    )
    parser.add_argument("--model", default=str(config.FINAL_MODEL_PATH))
    parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX)
    parser.add_argument("--results", default=str(config.RESULTS_DIR))
    parser.add_argument("--threshold", type=int, default=None)
    parser.add_argument("--gaussian", type=int, default=None)
    parser.add_argument("--morph", type=int, default=None)
    parser.add_argument("--min-area", type=float, default=None)
    return parser.parse_args()


def main() -> None:
    """Lance la boucle d'acquisition, prédiction, stabilisation et commandes."""
    args = parse_args()
    bundle = load_model_bundle(args.model)
    model = bundle["model"]
    kind = str(bundle["feature_type"])
    params = resolve_preprocessing_params(bundle, args)
    commands = bundle.get("commands", config.COMMANDS)

    print(f"Modèle chargé : {args.model} (caractéristiques : {kind})")
    print(f"Paramètres de prétraitement : {params}")
    print("Retirez la main de la ROI puis appuyez sur 'b' pour calibrer.")
    print("Touches : b=calibrer | s=sauvegarder captures dans results/ | q=quitter")

    cap = open_camera(
        args.camera, int(params["frame_width"]), int(params["frame_height"])
    )
    background: Optional[np.ndarray] = None
    stabilizer = GestureStabilizer()
    slideshow = Slideshow(commands=commands)

    fps = 0.0
    fps_sum = 0.0
    fps_count = 0
    previous = time.perf_counter()
    last_command = "-"

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                continue

            now_perf = time.perf_counter()
            instant_fps = 1.0 / max(now_perf - previous, 1e-6)
            fps = instant_fps if fps == 0.0 else 0.9 * fps + 0.1 * instant_fps
            previous = now_perf
            fps_sum += instant_fps
            fps_count += 1

            frame = apply_mirror(frame, bool(params["mirror_frame"]))
            roi, (x1, y1, x2, y2) = extract_roi(frame, int(params["roi_size"]))
            webcam_display = frame.copy()

            result: Optional[SegmentationResult] = None
            prediction: Optional[str] = None
            if background is not None:
                result = segment_hand(
                    roi,
                    background,
                    threshold=int(params["threshold"]),
                    gaussian_kernel=int(params["gaussian_kernel"]),
                    morph_kernel=int(params["morph_kernel"]),
                    min_area=float(params["min_contour_area"]),
                )
                # Le classificateur n'est JAMAIS appelé si aucune main n'est détectée
                if result.present and result.silhouette is not None:
                    features = extract_features(result.silhouette, kind)
                    prediction = str(model.predict(features.reshape(1, -1))[0])

            triggered = stabilizer.update(prediction)
            if triggered is not None:
                last_command = slideshow.apply(triggered)
                print(f"Geste confirmé : {triggered} -> commande : {last_command}")
            slideshow.tick()

            if background is None:
                label = "Calibrer l'arriere-plan : ROI vide puis touche b"
                roi_color = (0, 200, 255)
            elif prediction is None:
                label = _to_opencv_ascii(config.NO_HAND_LABEL)
                roi_color = (0, 165, 255)
            else:
                stable = stabilizer.stable_gesture or "..."
                cmd_display = _to_opencv_ascii(last_command)
                label = (
                    f"Geste : {prediction} | stable : {stable} | "
                    f"cmd : {cmd_display}"
                )
                roi_color = (0, 255, 0)

            cv2.rectangle(webcam_display, (x1, y1), (x2, y2), roi_color, 2)
            cv2.rectangle(
                webcam_display, (0, 0), (webcam_display.shape[1], 32), (0, 0, 0), -1
            )
            cv2.putText(
                webcam_display,
                f"{label} | FPS : {fps:.1f}",
                (8, 22),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.56,
                roi_color,
                2,
                cv2.LINE_AA,
            )

            view = make_debug_view(roi, result)
            cv2.rectangle(
                view, (0, view.shape[0] - 30), (view.shape[1], view.shape[0]),
                (0, 0, 0), -1
            )
            cv2.putText(
                view,
                f"{label} | FPS : {fps:.1f}",
                (8, view.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.56,
                (0, 255, 0) if prediction is not None else (0, 200, 255),
                1,
                cv2.LINE_AA,
            )

            cv2.imshow("Flux webcam - ROI", webcam_display)
            cv2.imshow("Gestes de la main - etapes", view)
            cv2.imshow("Diaporama commande par gestes", slideshow.render())

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("b"):
                background = capture_background(roi, int(params["gaussian_kernel"]))
                stabilizer.update(None)
                print("Arrière-plan mémorisé et historique réinitialisé.")
            elif key == ord("s"):
                tag = prediction if prediction is not None else "aucune_main"
                saved_path = save_processing_snapshot(
                    view, webcam_display, tag, Path(args.results)
                )
                print(f"Captures enregistrées dans results/ : {saved_path}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    if fps_count > 0:
        print(f"FPS moyen mesuré sur {fps_count} images : {fps_sum / fps_count:.2f}")


if __name__ == "__main__":
    main()
