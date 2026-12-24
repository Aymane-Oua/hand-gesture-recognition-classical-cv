"""Collecte interactive et vérification complète du dataset de gestes.

Usage — Collecte webcam :
    python collect_data.py --participant participant_01 --session session1
    python collect_data.py --participant participant_01 --session session2

Usage — Vérification du dataset (sans webcam) :
    python collect_data.py --verify
    python collect_data.py --verify --strict

Touches clavier pendant la collecte :
    b          mémoriser / recalibrer l'arrière-plan (ROI vide)
    1..5       sélectionner le geste (fist..thumbs_up)
    p          changer de participant (participant_01 / 02 / 03)
    n          changer de session (session1 / session2 / session3)
    ESPACE     enregistrer la silhouette 64x64 (si main OK et pas doublon)
    d / Retour supprimer la dernière image capturée pendant cette session
    q          quitter proprement

Remarque éthique : demander le consentement explicite de chaque participant
avant la collecte et ne jamais publier ses données sans autorisation.
"""

from __future__ import annotations

import argparse
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import cv2
import numpy as np

import config
from preprocessing import (
    SegmentationResult,
    apply_mirror,
    capture_background,
    extract_roi,
    make_debug_view,
    open_camera,
    segment_hand,
)

DEFAULT_PARTICIPANTS: Tuple[str, ...] = config.PARTICIPANTS_TRAIN + (
    config.PARTICIPANT_TEST,
)
DEFAULT_SESSIONS: Tuple[str, ...] = ("session1", "session2", "session3")
_SESSION_PATTERN = re.compile(r"_(session[A-Za-z0-9-]*)_\d{8}_\d{6}_\d+\.png$")


def count_existing(folder: Path) -> int:
    """Compte les fichiers PNG déjà présents dans un dossier de classe."""
    return len(list(folder.glob("*.png"))) if folder.exists() else 0


def compute_difference_ratio(sil_a: np.ndarray, sil_b: np.ndarray) -> float:
    """Retourne la fraction de pixels différents entre deux silhouettes (0 à 1)."""
    if sil_a.shape != sil_b.shape:
        raise ValueError(
            f"Tailles incompatibles : {sil_a.shape} vs {sil_b.shape}."
        )
    diff_count = int(np.count_nonzero(sil_a != sil_b))
    return diff_count / float(sil_a.size)


def should_accept_capture(
    silhouette: np.ndarray,
    last_silhouette: Optional[np.ndarray],
    now: float,
    last_time: Optional[float],
    min_interval_s: float = config.MIN_CAPTURE_INTERVAL_S,
    min_diff_ratio: float = config.MIN_CAPTURE_DIFF_RATIO,
) -> Tuple[bool, str]:
    """Vérifie qu'une nouvelle capture n'est pas un quasi-doublon de la précédente."""
    if last_time is not None and (now - last_time) < min_interval_s:
        wait_s = min_interval_s - (now - last_time)
        return False, f"Capture trop rapide (attendre {wait_s:.2f}s)."
    if last_silhouette is not None:
        ratio = compute_difference_ratio(silhouette, last_silhouette)
        if ratio < min_diff_ratio:
            return (
                False,
                f"Image trop proche de la précédente ({ratio * 100:.1f}% < "
                f"{min_diff_ratio * 100:.1f}%). Bougez légèrement la main.",
            )
    return True, "OK"


def build_capture_filename(
    participant: str,
    gesture: str,
    session: str,
    counter: int,
    timestamp: Optional[str] = None,
) -> str:
    """Construit un nom de fichier PNG unique incluant la session."""
    stamp = timestamp or time.strftime("%Y%m%d_%H%M%S")
    return f"{participant}_{gesture}_{session}_{stamp}_{counter:04d}.png"


def delete_last_capture(history: List[Path]) -> Optional[Path]:
    """Supprime du disque la dernière image enregistrée durant la session."""
    while history:
        last_path = history.pop()
        if last_path.exists():
            last_path.unlink()
            return last_path
    return None


def extract_session_from_name(filename: str) -> Optional[str]:
    """Extrait l'identifiant de session (ex. session1) d'un nom de fichier PNG."""
    match = _SESSION_PATTERN.search(filename)
    return match.group(1) if match else None


def verify_dataset(
    root: Path | str = config.DATASET_DIR,
    min_per_gesture: int = config.MIN_IMAGES_PER_GESTURE,
    min_sessions: int = config.MIN_SESSIONS_PER_PARTICIPANT,
) -> Dict[str, Any]:
    """Vérifie labels, formats, dimensions, binarité, sessions et effectifs."""
    root_path = Path(root)
    expected_shape = (config.SILHOUETTE_SIZE, config.SILHOUETTE_SIZE)
    expected_gestures = set(config.GESTURES)

    errors: List[str] = []
    warnings: List[str] = []
    counts: Dict[str, Dict[str, int]] = {}
    sessions_by_participant: Dict[str, Set[str]] = {}
    total_valid = 0

    if not root_path.exists():
        errors.append(f"Dossier dataset introuvable : {root_path}")
        return {
            "total_valid": 0,
            "counts": counts,
            "sessions": sessions_by_participant,
            "errors": errors,
            "warnings": warnings,
            "meets_targets": False,
        }

    participant_dirs = sorted(
        d for d in root_path.iterdir()
        if d.is_dir() and d.name.startswith("participant_")
    )
    if not participant_dirs:
        errors.append(f"Aucun dossier participant_* trouvé dans {root_path}.")

    for p_dir in participant_dirs:
        p_name = p_dir.name
        counts[p_name] = {g: 0 for g in config.GESTURES}
        sessions_by_participant[p_name] = set()

        for sub in sorted(p_dir.iterdir()):
            if not sub.is_dir():
                warnings.append(f"Fichier inattendu hors classe : {sub}")
                continue
            if sub.name not in expected_gestures:
                errors.append(f"Label inconnu (dossier inattendu) : {sub}")
                continue

            for file_path in sorted(sub.iterdir()):
                if not file_path.is_file():
                    continue
                if file_path.suffix.lower() != ".png":
                    errors.append(f"Format non PNG : {file_path}")
                    continue

                img = cv2.imread(str(file_path), cv2.IMREAD_GRAYSCALE)
                if img is None:
                    errors.append(f"Image illisible : {file_path}")
                    continue
                if img.shape != expected_shape:
                    errors.append(
                        f"Dimension invalide {img.shape} (attendu {expected_shape}) : "
                        f"{file_path}"
                    )
                    continue
                unique_vals = set(np.unique(img).tolist())
                if not unique_vals <= {0, 255}:
                    errors.append(
                        f"Image non binaire (valeurs {sorted(unique_vals)[:6]}) : "
                        f"{file_path}"
                    )
                    continue

                sess = extract_session_from_name(file_path.name)
                if sess is not None:
                    sessions_by_participant[p_name].add(sess)
                else:
                    warnings.append(
                        f"Nom sans session détectable : {file_path.name}"
                    )

                counts[p_name][sub.name] += 1
                total_valid += 1

    expected_participants = set(DEFAULT_PARTICIPANTS)
    missing_participants = sorted(expected_participants - set(counts.keys()))
    if missing_participants:
        warnings.append(f"Participants absents : {missing_participants}")

    for p_name, p_counts in counts.items():
        for gesture, qty in p_counts.items():
            if qty < min_per_gesture:
                warnings.append(
                    f"{p_name}/{gesture} : {qty}/{min_per_gesture} images."
                )
        n_sess = len(sessions_by_participant[p_name])
        if n_sess < min_sessions:
            warnings.append(
                f"{p_name} : {n_sess}/{min_sessions} session(s) distincte(s)."
            )

    min_total = min_per_gesture * len(config.GESTURES) * len(DEFAULT_PARTICIPANTS)
    meets_targets = (
        not errors
        and not missing_participants
        and total_valid >= min_total
        and all(
            qty >= min_per_gesture
            for p_counts in counts.values()
            for qty in p_counts.values()
        )
        and all(
            len(s) >= min_sessions for s in sessions_by_participant.values()
        )
    )
    return {
        "total_valid": total_valid,
        "counts": counts,
        "sessions": {k: sorted(v) for k, v in sessions_by_participant.items()},
        "errors": errors,
        "warnings": warnings,
        "meets_targets": meets_targets,
    }


def print_verification_report(report: Dict[str, Any]) -> None:
    """Affiche un bilan lisible de la vérification du dataset."""
    print(f"Total d'images valides (64x64 binaires PNG) : {report['total_valid']}")
    print("Effectifs par participant et par geste :")
    for p_name, p_counts in report["counts"].items():
        total_p = sum(p_counts.values())
        sessions = report["sessions"].get(p_name, [])
        print(f"  {p_name} (total={total_p}, sessions={sessions}) : {p_counts}")

    if report["errors"]:
        print(f"\nERREURS ({len(report['errors'])}) :")
        for msg in report["errors"]:
            print(f"  [ERREUR] {msg}")
    else:
        print("\nStructure, labels, formats et dimensions : OK.")

    if report["warnings"]:
        print(f"\nAVERTISSEMENTS ({len(report['warnings'])}) :")
        for msg in report["warnings"]:
            print(f"  [INFO] {msg}")

    status = "COMPLET" if report["meets_targets"] else "INCOMPLET"
    print(
        "\nStatut global des objectifs "
        f"(>=750, 3 participants, 2 sessions) : {status}"
    )


def _ensure_participant_dirs(dataset_root: Path, participant: str) -> Path:
    """Crée si besoin les cinq sous-dossiers de gestes pour un participant."""
    base = dataset_root / participant
    for gesture in config.GESTURES:
        (base / gesture).mkdir(parents=True, exist_ok=True)
    return base


def _draw_status_bar(view: np.ndarray, text: str, ok: bool) -> np.ndarray:
    """Dessine le bandeau inférieur de statut sur la planche de collecte."""
    out = view.copy()
    cv2.rectangle(
        out, (0, out.shape[0] - 32), (out.shape[1], out.shape[0]), (0, 0, 0), -1
    )
    color = (0, 255, 0) if ok else (0, 200, 255)
    cv2.putText(
        out, text, (8, out.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.50,
        color, 1, cv2.LINE_AA
    )
    return out


def run_collection(args: argparse.Namespace) -> None:
    """Lance la session interactive de collecte webcam."""
    dataset_root = Path(args.dataset)
    participants_list = list(DEFAULT_PARTICIPANTS)
    if args.participant not in participants_list:
        participants_list.append(args.participant)
    sessions_list = list(DEFAULT_SESSIONS)
    if args.session not in sessions_list:
        sessions_list.append(args.session)

    p_idx = participants_list.index(args.participant)
    s_idx = sessions_list.index(args.session)
    g_idx = list(config.GESTURES).index(args.gesture)

    base = _ensure_participant_dirs(dataset_root, participants_list[p_idx])
    cap = open_camera(args.camera, config.FRAME_WIDTH, config.FRAME_HEIGHT)

    background: Optional[np.ndarray] = None
    saved_history: List[Path] = []
    capture_seq: int = 0
    last_saved: Dict[Tuple[str, str, str], Tuple[np.ndarray, float]] = {}
    feedback_msg = "Calibrez d'abord l'arriere-plan (ROI vide -> b)"

    print("Consentement requis : assurez-vous d'avoir l'accord du participant.")
    print("Touches : b=calibrer | 1..5=geste | p=participant | n=session")
    print("          ESPACE=capturer | d/Retour=supprimer derniere | q=quitter")

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("Image non acquise, nouvelle tentative...")
                continue

            frame = apply_mirror(frame, config.MIRROR_FRAME)
            roi, _ = extract_roi(frame, config.ROI_SIZE)

            result: Optional[SegmentationResult] = None
            if background is not None:
                result = segment_hand(
                    roi,
                    background,
                    threshold=args.threshold,
                    gaussian_kernel=args.gaussian,
                    morph_kernel=args.morph,
                    min_area=args.min_area,
                )

            participant = participants_list[p_idx]
            session = sessions_list[s_idx]
            gesture = config.GESTURES[g_idx]
            base = _ensure_participant_dirs(dataset_root, participant)
            current_count = count_existing(base / gesture)

            view = make_debug_view(roi, result)
            hand_ok = bool(result is not None and result.present)
            line = (
                f"{participant} | {session} | [{g_idx + 1}/5] {gesture} "
                f"({current_count}/{config.MIN_IMAGES_PER_GESTURE}) | "
                f"{'MAIN OK' if hand_ok else config.NO_HAND_LABEL}"
            )
            view = _draw_status_bar(view, line, ok=hand_ok)
            cv2.rectangle(view, (0, 0), (view.shape[1], 24), (0, 0, 0), -1)
            cv2.putText(
                view, feedback_msg[:95], (8, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                (255, 255, 255), 1, cv2.LINE_AA
            )
            cv2.imshow("Collecte - gestes de la main", view)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("b"):
                background = capture_background(roi, args.gaussian)
                feedback_msg = "Arriere-plan memorise. Variez position/distance/angle."
                print("Arrière-plan mémorisé.")
            elif ord("1") <= key <= ord("5"):
                g_idx = key - ord("1")
                feedback_msg = f"Geste actif : {config.GESTURES[g_idx]}"
            elif key == ord("p"):
                p_idx = (p_idx + 1) % len(participants_list)
                feedback_msg = f"Participant actif : {participants_list[p_idx]}"
                print(feedback_msg)
            elif key == ord("n"):
                s_idx = (s_idx + 1) % len(sessions_list)
                feedback_msg = f"Session active : {sessions_list[s_idx]}"
                print(feedback_msg)
            elif key in (ord("d"), 8):
                removed = delete_last_capture(saved_history)
                if removed is not None:
                    key_to_drop = (
                        removed.parent.parent.name,
                        extract_session_from_name(removed.name) or session,
                        removed.parent.name,
                    )
                    last_saved.pop(key_to_drop, None)
                    feedback_msg = f"Supprimee : {removed.name}"
                    print(f"Image supprimée : {removed}")
                else:
                    feedback_msg = "Aucune capture recente a supprimer."
            elif key == ord(" "):
                if background is None:
                    feedback_msg = "Calibrez d'abord l'arriere-plan avec 'b'."
                    print(feedback_msg)
                elif result is None or not result.present or result.silhouette is None:
                    feedback_msg = "Aucune main valide : rien enregistre."
                    print(feedback_msg)
                else:
                    now = time.monotonic()
                    state_key = (participant, session, gesture)
                    last_sil, last_t = last_saved.get(state_key, (None, None))
                    accepted, reason = should_accept_capture(
                        result.silhouette,
                        last_sil,
                        now=now,
                        last_time=last_t,
                        min_interval_s=args.min_interval,
                        min_diff_ratio=args.min_diff,
                    )
                    if not accepted:
                        feedback_msg = reason
                        print(f"Ignorée : {reason}")
                    else:
                        filename = build_capture_filename(
                            participant, gesture, session, capture_seq
                        )
                        capture_seq += 1
                        path = base / gesture / filename
                        if not cv2.imwrite(str(path), result.silhouette):
                            raise OSError(f"Échec d'écriture de l'image : {path}")
                        saved_history.append(path)
                        last_saved[state_key] = (result.silhouette.copy(), now)
                        new_count = count_existing(base / gesture)
                        feedback_msg = f"Enregistree : {gesture} ({new_count})"
                        print(f"Enregistrée : {path} ({new_count} pour {gesture})")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print(f"Session terminée : {len(saved_history)} capture(s) conservée(s).")


def parse_args() -> argparse.Namespace:
    """Parse les arguments CLI pour la collecte ou la vérification."""
    parser = argparse.ArgumentParser(
        description="Collecte et vérification du dataset de silhouettes 64x64."
    )
    parser.add_argument("--participant", default=DEFAULT_PARTICIPANTS[0])
    parser.add_argument("--session", default=DEFAULT_SESSIONS[0])
    parser.add_argument(
        "--gesture", default=config.GESTURES[0], choices=list(config.GESTURES)
    )
    parser.add_argument("--dataset", default=str(config.DATASET_DIR))
    parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX)
    parser.add_argument("--threshold", type=int, default=config.BINARY_THRESHOLD)
    parser.add_argument("--gaussian", type=int, default=config.GAUSSIAN_KERNEL)
    parser.add_argument("--morph", type=int, default=config.MORPH_KERNEL)
    parser.add_argument("--min-area", type=float, default=config.MIN_CONTOUR_AREA)
    parser.add_argument(
        "--min-interval", type=float, default=config.MIN_CAPTURE_INTERVAL_S
    )
    parser.add_argument("--min-diff", type=float, default=config.MIN_CAPTURE_DIFF_RATIO)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Vérifie le dataset sans ouvrir la webcam.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Avec --verify, retourne le code 1 si les objectifs ne sont pas atteints.",
    )
    return parser.parse_args()


def main() -> None:
    """Point d'entrée CLI."""
    args = parse_args()
    if args.verify:
        report = verify_dataset(args.dataset)
        print_verification_report(report)
        if report["errors"] or (args.strict and not report["meets_targets"]):
            raise SystemExit(1)
        return
    run_collection(args)


if __name__ == "__main__":
    main()
