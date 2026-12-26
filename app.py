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
    d   activer / désactiver le diagnostic visuel de segmentation
    q   quitter proprement

Usage :
    python app.py
"""

from __future__ import annotations

import argparse
import time
import uuid
from collections import Counter, deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional

import cv2
import joblib
import numpy as np
from sklearn.exceptions import NotFittedError
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.utils.validation import check_is_fitted

import config
from features import EXPECTED_SHAPE, HOG_PARAMS, extract_features
from segmentation_diagnostics import SegmentationDiagnostic
from preprocessing import (
    SegmentationResult,
    apply_mirror,
    capture_background,
    extract_roi,
    make_debug_view,
    open_camera,
    segment_hand,
)

DEFAULT_APP_MODEL = config.MODELS_DIR / "M3.joblib"
MAX_READ_FAILURES = 30
READ_RETRY_DELAY_MS = 50


class FrameRateMeter:
    """Mesure le débit global et lisse les intervalles entre images valides."""

    def __init__(self) -> None:
        self.started = time.perf_counter()
        self.previous: Optional[float] = None
        self.frames = 0
        self.fps = 0.0

    def update(self, now: Optional[float] = None) -> float:
        """Compte une image ; le premier échantillon n'invente pas de FPS."""
        current = time.perf_counter() if now is None else now
        if self.previous is not None and current > self.previous:
            instant = 1.0 / (current - self.previous)
            self.fps = instant if self.fps == 0.0 else (
                0.9 * self.fps + 0.1 * instant
            )
        self.previous = current
        self.frames += 1
        return self.fps

    def average(self, now: Optional[float] = None) -> float:
        """Retourne images / durée écoulée, incidents de lecture compris."""
        current = time.perf_counter() if now is None else now
        elapsed = current - self.started
        return self.frames / elapsed if elapsed > 0.0 else 0.0


def _to_opencv_ascii(text: str) -> str:
    """Remplace les accents pour un rendu propre avec cv2.FONT_HERSHEY."""
    table = str.maketrans(
        "éèêëàâîïôùûçÉÈÊËÀÂÎÏÔÙÛÇ", "eeeeaaiiouucEEEEAAIIOUUC"
    )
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
    """Diaporama de démonstration dans une fenêtre OpenCV."""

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
        """Exécute la commande du geste confirmé et retourne son nom."""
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
            self.validated = (
                self.selected if self.selected is not None else self.index
            )
        return command

    def tick(self, now: Optional[float] = None) -> None:
        """Avance toutes les 2 s lorsque le mode Lecture est actif."""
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


def validate_model_bundle(bundle: Any) -> None:
    """Refuse un modèle non entraîné ou incompatible, sans appeler predict."""
    if not isinstance(bundle, dict):
        raise ValueError("Bundle invalide : dictionnaire attendu.")
    required = {
        "model", "feature_type", "preprocessing_params", "hog_params",
        "gestures", "commands",
    }
    missing = required.difference(bundle)
    if missing:
        raise ValueError("Champs manquants : " + ", ".join(sorted(missing)))
    kind = bundle["feature_type"]
    if kind not in ("pixels", "hog"):
        raise ValueError("feature_type doit être 'pixels' ou 'hog'.")
    model = bundle["model"]
    if not isinstance(model, (KNeighborsClassifier, SVC)):
        raise ValueError("Classificateur incompatible : KNN ou SVC attendu.")
    try:
        check_is_fitted(model)
    except (NotFittedError, TypeError) as exc:
        raise ValueError("Le classificateur n'est pas entraîné.") from exc
    expected_dim = (
        config.PIXELS_FEATURE_DIM
        if kind == "pixels" else config.HOG_FEATURE_DIM
    )
    if getattr(model, "n_features_in_", None) != expected_dim:
        raise ValueError(
            f"Dimension de features incompatible : {expected_dim} attendue."
        )
    if bundle.get("feature_dimension", expected_dim) != expected_dim:
        raise ValueError("feature_dimension ne correspond pas au modèle.")
    classes = np.asarray(getattr(model, "classes_", []))
    if (
        classes.ndim != 1 or len(classes) != len(config.GESTURES)
        or set(classes.tolist()) != set(config.GESTURES)
    ):
        raise ValueError("Classes du modèle incompatibles avec les 5 gestes.")
    gestures = bundle["gestures"]
    if (
        not isinstance(gestures, (list, tuple))
        or len(gestures) != len(config.GESTURES)
        or set(gestures) != set(config.GESTURES)
    ):
        raise ValueError("La liste gestures est incompatible.")
    if "classes" in bundle and bundle["classes"] != classes.tolist():
        raise ValueError("L'ordre des classes déclaré contredit l'estimateur.")
    if bundle["commands"] != config.COMMANDS:
        raise ValueError("Les commandes ne correspondent pas aux labels.")
    expected_preprocessing = config.DEFAULT_PREPROCESSING_CONFIG.to_dict()
    if bundle["preprocessing_params"] != expected_preprocessing:
        raise ValueError("Paramètres de preprocessing incompatibles.")
    if (
        bundle["hog_params"] != HOG_PARAMS
        or HOG_PARAMS != config.HOG_PARAMS
        or EXPECTED_SHAPE != (config.SILHOUETTE_SIZE,) * 2
    ):
        raise ValueError("HOG ou taille de silhouette incompatibles.")
    if isinstance(model, KNeighborsClassifier):
        if model.n_neighbors != config.KNN_NEIGHBORS:
            raise ValueError("KNN incompatible : n_neighbors=5 attendu.")
    elif (
        model.kernel != config.SVM_KERNEL or model.C != config.SVM_C
        or model.gamma != config.SVM_GAMMA
        or model.random_state != config.RANDOM_SEED
    ):
        raise ValueError("SVM incompatible avec les paramètres officiels.")
    if (
        "model_params" in bundle
        and model.get_params() != bundle["model_params"]
    ):
        raise ValueError("Les paramètres déclarés contredisent l'estimateur.")
    name = bundle.get("model_name")
    if name in {"M1", "M2", "M3", "M4"}:
        expected_kind = "pixels" if name in {"M1", "M2"} else "hog"
        expected_type = KNeighborsClassifier if name in {"M1", "M3"} else SVC
        if kind != expected_kind or not isinstance(model, expected_type):
            raise ValueError(f"Configuration incohérente avec le nom {name}.")
    if "feature_params" in bundle:
        expected_features = HOG_PARAMS if kind == "hog" else {
            "shape": (64, 64), "flatten_order": "C",
            "scale_divisor": 255.0, "dtype": "float32",
        }
        if bundle["feature_params"] != expected_features:
            raise ValueError("Paramètres de features incompatibles.")


def load_model_bundle(model_path: Path | str) -> Dict[str, Any]:
    """Charge un bundle local de confiance, sans apprentissage automatique."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {path}. "
            "Fournissez un modèle existant avec --model models/M3.joblib "
            "(ou M1, M2, M4). Aucun entraînement n'est lancé."
        )
    try:
        bundle = joblib.load(path)
        validate_model_bundle(bundle)
    except Exception as exc:
        raise ValueError(
            f"Modèle absent, illisible ou incompatible ({path}) : {exc}"
        ) from exc
    return bundle


def resolve_preprocessing_params(
    bundle: Dict[str, Any],
    args: argparse.Namespace,
) -> Dict[str, Any]:
    """Résout les paramètres sauvegardés et les surcharges CLI éventuelles."""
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
    for name in ("gaussian_kernel", "morph_kernel"):
        value = params[name]
        if not isinstance(value, int) or value < 1 or value % 2 == 0:
            raise ValueError(f"{name} doit être un entier positif impair.")
    if (
        not isinstance(params["threshold"], int)
        or not 0 <= params["threshold"] <= 255
    ):
        raise ValueError("Le seuil doit être un entier dans [0, 255].")
    area = params["min_contour_area"]
    if (
        not isinstance(area, (int, float))
        or not np.isfinite(area) or area <= 0
    ):
        raise ValueError("L'aire minimale doit être positive et finie.")
    return params


def save_processing_snapshot(
    view: np.ndarray,
    webcam_display: np.ndarray,
    label_name: str,
    results_dir: Path,
) -> Path:
    """Crée deux PNG exclusifs et nettoie la tentative en cas d'échec."""
    payloads = []
    for image in (view, webcam_display):
        if (
            not isinstance(image, np.ndarray) or not image.size
            or image.dtype != np.uint8 or image.ndim not in (2, 3)
        ):
            raise ValueError("Capture invalide : image uint8 requise.")
        try:
            ok, encoded = cv2.imencode(".png", image)
        except cv2.error as exc:
            raise OSError("Impossible d'encoder la capture PNG.") from exc
        if not ok:
            raise OSError("Impossible d'encoder la capture PNG.")
        payloads.append(encoded.tobytes())
    results_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(
        c if c.isalnum() or c == "_" else "_" for c in label_name.lower()
    )
    for _ in range(10):
        suffix = f"{stamp}_{uuid.uuid4().hex}"
        paths = [
            results_dir / f"{prefix}_{safe_name}_{suffix}.png"
            for prefix in ("capture", "flux")
        ]
        created = []
        try:
            for path, payload in zip(paths, payloads):
                with path.open("xb") as target:
                    created.append(path)
                    if target.write(payload) != len(payload):
                        raise OSError("Écriture PNG incomplète.")
        except BaseException as exc:
            for path in created:
                path.unlink(missing_ok=True)
            if isinstance(exc, FileExistsError):
                continue
            raise
        return paths[0]
    raise OSError("Impossible de réserver des noms de captures uniques.")


def parse_args() -> argparse.Namespace:
    """Parse les arguments CLI de l'application temps réel."""
    parser = argparse.ArgumentParser(
        description="Reconnaissance de gestes de la main en temps réel."
    )
    parser.add_argument("--model", default=str(DEFAULT_APP_MODEL))
    parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX)
    parser.add_argument("--results", default=str(config.RESULTS_DIR))
    parser.add_argument("--threshold", type=int, default=None)
    parser.add_argument("--gaussian", type=int, default=None)
    parser.add_argument("--morph", type=int, default=None)
    parser.add_argument("--min-area", type=float, default=None)
    return parser.parse_args()


def main() -> None:
    """Lance acquisition, prédiction, stabilisation et commandes."""
    args = parse_args()
    try:
        bundle = load_model_bundle(args.model)
        params = resolve_preprocessing_params(bundle, args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Erreur de modèle/configuration : {exc}") from exc
    model = bundle["model"]
    kind = str(bundle["feature_type"])
    commands = bundle.get("commands", config.COMMANDS)

    print(f"Modèle chargé : {args.model} (caractéristiques : {kind})")
    print(f"Paramètres de prétraitement : {params}")
    if params != bundle["preprocessing_params"]:
        print("[AVERTISSEMENT] Surcharges CLI différentes du bundle.")
    print("Retirez la main de la ROI puis appuyez sur 'b' pour calibrer.")
    print("Touches : b=calibrer | s=capturer dans results/ | q=quitter")
    print("          d=diagnostic visuel | [ / ]=pages des contours")

    cap = None
    background: Optional[np.ndarray] = None
    stabilizer = GestureStabilizer()
    slideshow = Slideshow(commands=commands)
    diagnostic = SegmentationDiagnostic()

    rate = FrameRateMeter()
    failures = 0
    actual_size = None
    last_command = "-"

    try:
        cap = open_camera(
            args.camera, int(params["frame_width"]),
            int(params["frame_height"]),
        )
        requested = f"{params['frame_width']}x{params['frame_height']}"
        print(f"Résolution demandée : {requested}.")
        while True:
            try:
                ok, frame = cap.read()
            except (cv2.error, OSError, RuntimeError) as exc:
                print(f"[AVERTISSEMENT] Lecture webcam impossible : {exc}")
                ok, frame = False, None
            valid = (
                isinstance(frame, np.ndarray) and frame.dtype == np.uint8
                and frame.ndim == 3 and frame.shape[2] == 3
                and frame.shape[0] > 0 and frame.shape[1] > 0
            )
            if not ok or not valid:
                failures += 1
                stabilizer.update(None)
                last_command = "-"
                notice = (
                    f"Lecture webcam impossible "
                    f"({failures}/{MAX_READ_FAILURES}). q=quitter"
                )
                print(f"[AVERTISSEMENT] {notice}")
                panel = np.zeros(
                    (config.FRAME_HEIGHT, config.FRAME_WIDTH, 3), np.uint8
                )
                cv2.putText(panel, notice, (8, 32), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (0, 0, 255), 1, cv2.LINE_AA)
                cv2.imshow("Flux webcam - ROI", panel)
                if diagnostic.enabled:
                    diagnostic.show(
                        None, background, None, params, available=False
                    )
                key = cv2.waitKey(READ_RETRY_DELAY_MS) & 0xFF
                if key == ord("q"):
                    break
                diagnostic.handle_key(key)
                if failures >= MAX_READ_FAILURES:
                    print("[ERREUR] Trop d'échecs de lecture ; arrêt caméra.")
                    break
                continue

            failures = 0
            size = (frame.shape[1], frame.shape[0])
            if size != actual_size:
                if actual_size is not None:
                    background = None
                    stabilizer.update(None)
                    last_command = "-"
                    print("Résolution changée : recalibrez le fond avec b.")
                actual_size = size
                print(f"Résolution obtenue : {size[0]}x{size[1]}.")
                if size != (params["frame_width"], params["frame_height"]):
                    print(
                        "[AVERTISSEMENT] Résolution différente de la demande."
                    )
                if min(size) < params["roi_size"]:
                    print("[AVERTISSEMENT] Trame trop petite : ROI réduite.")
            fps = rate.update()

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
                # Aucune prédiction si la segmentation ne trouve pas de main.
                if result.present and result.silhouette is not None:
                    features = extract_features(result.silhouette, kind)
                    prediction = str(model.predict(features.reshape(1, -1))[0])

            triggered = stabilizer.update(prediction)
            if triggered is not None:
                last_command = slideshow.apply(triggered)
                print(f"Geste confirmé : {triggered} -> {last_command}")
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
                webcam_display, (0, 0), (webcam_display.shape[1], 56),
                (0, 0, 0), -1,
            )
            cv2.putText(
                webcam_display,
                f"Webcam {size[0]}x{size[1]} | demande {requested}",
                (8, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                (255, 255, 255), 1, cv2.LINE_AA,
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
            if diagnostic.enabled:
                diagnostic.show(roi, background, result, params)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            diagnostic.handle_key(key)
            if key == ord("b"):
                background = capture_background(
                    roi, int(params["gaussian_kernel"])
                )
                stabilizer.update(None)
                last_command = "-"
                print("Arrière-plan mémorisé et historique réinitialisé.")
            elif key == ord("s"):
                tag = prediction if prediction is not None else "aucune_main"
                try:
                    saved_path = save_processing_snapshot(
                        view, webcam_display, tag, Path(args.results)
                    )
                except (OSError, ValueError) as exc:
                    print(f"[ERREUR] Capture non enregistrée : {exc}")
                else:
                    print(f"Captures enregistrées : {saved_path}")
    except KeyboardInterrupt:
        print("Arrêt demandé au clavier.")
    finally:
        stopped = time.perf_counter()
        try:
            if cap is not None:
                cap.release()
        finally:
            try:
                diagnostic.close()
            finally:
                cv2.destroyAllWindows()

    if rate.frames > 0:
        print(
            f"FPS global sur {rate.frames} images : "
            f"{rate.average(stopped):.2f}"
        )


if __name__ == "__main__":
    main()
