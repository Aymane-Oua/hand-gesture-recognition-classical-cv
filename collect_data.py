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
    n          changer de session (session1 / session2)
    ESPACE     enregistrer la silhouette 64x64 (si main OK et pas doublon)
    d          annuler la dernière prise de cette exécution et session
    q          quitter proprement

Remarque éthique : demander le consentement explicite de chaque participant
avant la collecte et ne jamais publier ses données sans autorisation.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from contextlib import contextmanager
import time
from tempfile import NamedTemporaryFile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

import config
from dataset_provenance import (
    SESSION_ID,
    capture_metadata,
    image_provenance,
    load_provenance,
    validate_png,
)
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
DEFAULT_SESSIONS: Tuple[str, ...] = ("session1", "session2")
MIN_PER_SESSION = 25
MANUAL_REVIEW_FILENAME = "sessions_a_verifier.csv"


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


@contextmanager
def capture_lock(root: Path):
    """Sérialise les écritures du collecteur sans remplacer un verrou existant."""
    path = root / ".collect_data.lock"
    with path.open("xb"):
        pass
    try:
        yield
    finally:
        path.unlink()


def read_capture_manifest(root: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Relit les entrées avant mutation et conserve les colonnes supplémentaires."""
    load_provenance(root)
    path = root / "provenance.csv"
    if not path.exists():
        return ["path", "participant", "geste", "session", "fichier",
                "origin", "statut", "evidence"], []
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    if len(set(fields)) != len(fields) or any(
        None in row or any(value is None for value in row.values())
        for row in rows
    ):
        raise ValueError("Colonnes du manifeste incohérentes.")
    return fields, rows


def write_capture_manifest(root: Path, fields: list[str], rows: list[dict]) -> None:
    """Publie atomiquement les lignes sans reconstruire les métadonnées."""
    write_csv(root / "provenance.csv", tuple(fields),
              ([row[field] for field in fields] for row in rows))


def delete_last_capture(
    history: List[Path], root: Path, participant: str, session: str,
) -> Optional[Path]:
    """Annule uniquement la dernière prise fournie par l'historique courant.

    L'appelant conserve un historique neuf par participant et session à chaque
    exécution. Une erreur de portée ou d'écriture laisse cet historique intact.
    """
    if not history:
        return None
    path = history[-1]
    metadata = capture_metadata(path.name)
    if (
        participant not in DEFAULT_PARTICIPANTS or session not in DEFAULT_SESSIONS
        or not metadata or metadata["participant"] != participant
        or metadata["session"] != session
        or path.parent.name != metadata["gesture"]
        or path.parent.parent.name != participant
        or not path.resolve().is_relative_to(root.resolve())
    ):
        raise ValueError("Capture hors du participant ou de la session actifs.")
    with capture_lock(root):
        fields, rows = read_capture_manifest(root)
        relative = path.resolve().relative_to(root.resolve()).as_posix()
        selected = [row for row in rows
                    if row["path"].replace("\\", "/").casefold()
                    == relative.casefold()]
        if len(selected) != 1 or (
            selected[0]["origin"] != "real" or selected[0]["session"] != session
        ):
            raise ValueError("Entrée de capture absente ou incohérente.")
        payload = path.read_bytes()
        path.unlink()
        try:
            write_capture_manifest(root, fields,
                                   [row for row in rows if row is not selected[0]])
        except BaseException:
            # Restaure seulement la nouvelle prise annulée par cette opération.
            try:
                with path.open("xb") as target:
                    if target.write(payload) != len(payload):
                        raise OSError("Restauration PNG incomplète.")
            except OSError as error:
                raise RuntimeError(
                    f"Collecte interrompue, restauration à vérifier : {path}"
                ) from error
            raise
    history.pop()
    return path


def extract_session_from_name(filename: str) -> Optional[str]:
    """Extrait l'identifiant de session (ex. session1) d'un nom de fichier PNG."""
    return capture_metadata(filename).get("session")


def check_image(path: Path) -> tuple[Optional[np.ndarray], str]:
    """Contrôle le fichier PNG, sa taille et ses valeurs sans le modifier."""
    return validate_png(path)


def verify_dataset(
    root: Path | str = config.DATASET_DIR,
    min_per_gesture: int = config.MIN_IMAGES_PER_GESTURE,
    min_sessions: int = config.MIN_SESSIONS_PER_PARTICIPANT,
    min_per_session: int = MIN_PER_SESSION,
) -> Dict[str, Any]:
    """Vérifie 50 captures par geste et deux sessions par participant.

    Les écarts au seuil par session sont uniquement informatifs.
    """
    root = Path(root)
    evidence: dict[str, str] = {}
    entries = load_provenance(root, evidence)
    counts = {p: dict.fromkeys(config.GESTURES, 0) for p in DEFAULT_PARTICIPANTS}
    session_counts = {p: defaultdict(Counter) for p in DEFAULT_PARTICIPANTS}
    errors: list[str] = []
    warnings: list[str] = []
    images = []
    quality: Counter[str] = Counter()
    origins: Counter[str] = Counter()
    if not root.is_dir():
        errors.append(f"Dossier dataset introuvable : {root}")

    for participant in DEFAULT_PARTICIPANTS:
        folder = root / participant
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if not path.is_dir():
                    warnings.append(f"Fichier hors classe : {path}")
                elif path.name not in config.GESTURES:
                    errors.append(f"Label inconnu : {path}")
        for gesture in config.GESTURES:
            for path in sorted((folder / gesture).glob("*")):
                if not path.is_file():
                    continue
                origin, session = image_provenance(path, root, entries)
                _, status = check_image(path)
                origins[origin] += 1
                quality[status] += 1
                images.append((participant, gesture, session, origin, status,
                               path.relative_to(root).as_posix()))
                if status != "valide":
                    errors.append(f"{status} : {path}")
                if origin == "mismatch":
                    errors.append(
                        f"Nom, emplacement ou session du manifeste incohérents : {path}"
                    )
                if origin == "real" and status == "valide":
                    counts[participant][gesture] += 1
                    session_counts[participant][session][gesture] += 1

        if not sum(counts[participant].values()):
            state = "dossier absent" if not folder.is_dir() else "dossier présent"
            warnings.append(
                f"{participant} : aucune collecte réelle valide ({state})."
            )
        for gesture, count in counts[participant].items():
            if count < min_per_gesture:
                missing = min_per_gesture - count
                warnings.append(
                    f"{participant}/{gesture} : {count}/{min_per_gesture} "
                    f"images, {missing} manquante(s)."
                )
        unknown = sum(session_counts[participant].get("", {}).values())
        if unknown:
            warnings.append(f"{participant} : {unknown} image(s) sans session prouvée.")

    sessions = {
        p: sorted(s for s in bucket if s)
        for p, bucket in session_counts.items()
    }
    for participant, names in sessions.items():
        if len(names) < min_sessions:
            warnings.append(
                f"{participant} : {len(names)}/{min_sessions} session(s) distincte(s)."
            )
    quotas = []
    for participant, gestures in counts.items():
        bucket = session_counts[participant]
        for gesture, total in gestures.items():
            first, second = (
                bucket.get(session, {}).get(gesture, 0)
                for session in DEFAULT_SESSIONS
            )
            missing_first = max(0, min_per_session - first)
            missing_second = max(0, min_per_session - second)
            status = (
                "complet" if total >= min_per_gesture
                and len(sessions[participant]) >= min_sessions
                else "incomplet"
            )
            quotas.append((
                participant, gesture, first, second, total,
                missing_first, missing_second, status,
            ))
    return {
        "total_valid": sum(sum(row.values()) for row in counts.values()),
        "counts": counts,
        "sessions": sessions,
        "session_counts": session_counts,
        "origins": origins,
        "quality": quality,
        "images": images,
        "evidence": evidence,
        "entries": entries,
        "quotas": quotas,
        "errors": errors,
        "warnings": warnings,
        "meets_targets": (
            not errors
            and all(row[-1] == "complet" for row in quotas)
            and all(len(names) >= min_sessions for names in sessions.values())
        ),
    }


def print_verification_report(report: Dict[str, Any]) -> None:
    """Affiche les effectifs et les anomalies de façon lisible."""
    print(f"Captures réelles valides : {report['total_valid']}")
    print(f"Fichiers synthétiques : {report['origins']['synthetic']}")
    print(f"Origine inconnue : {report['origins']['unknown']}")
    print(f"Provenance incohérente : {report['origins']['mismatch']}")
    for status in ("corrompue", "non_binaire", "dimensions_incorrectes",
                   "format_invalide", "vide"):
        print(f"{status} : {report['quality'][status]}")
    for p, counts in report["counts"].items():
        total = sum(counts.values())
        session_total = len(report["sessions"][p])
        print(f"{p} : {total} image(s), {session_total} session(s)")
        print(f"  Gestes : {counts}")
        for session, gestures in sorted(report["session_counts"][p].items()):
            name = session or "Session inconnue"
            print(f"  {name} : {sum(gestures.values())} {dict(gestures)}")
    for p, gesture, _, _, _, missing_first, missing_second, status in report["quotas"]:
        if missing_first or missing_second:
            print(
                f"[OBJECTIF FACULTATIF] {p}/{gesture} : "
                f"manque S1={missing_first}, S2={missing_second}"
            )
    for p in DEFAULT_PARTICIPANTS:
        if "session2" not in report["sessions"][p]:
            print(f"[INFO] {p} : aucune session2 documentée, collecte webcam nécessaire "
                  "si aucune séance distincte ne peut être attestée.")
    for error in report["errors"]:
        print(f"[ERREUR] {error}")
    for warning in report["warnings"]:
        print(f"[INFO] {warning}")
    print("Statut officiel :", "COMPLET" if report["meets_targets"] else "INCOMPLET")


def write_csv(output: Path, header: tuple, rows) -> None:
    """Publie un CSV complet sans tronquer la version précédente."""
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", dir=output.parent, suffix=".tmp",
            encoding="utf-8-sig", newline="", delete=False,
        ) as target:
            temporary = Path(target.name)
            writer = csv.writer(target)
            writer.writerow(header)
            writer.writerows(rows)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_verification_csv(report: Dict[str, Any], output: Path) -> None:
    """Écrit une ligne de quotas par participant et geste."""
    write_csv(
        output,
        ("participant", "geste", "session1", "session2", "total_valide",
         "manque_facultatif_session1", "manque_facultatif_session2",
         "statut_officiel"),
        report["quotas"],
    )


def write_provenance_reports(
    report: Dict[str, Any], root: Path, review: Path
) -> None:
    """Actualise le manifeste et la liste des sessions sans justificatif."""
    rows = []
    pending = []
    for participant, gesture, session, origin, quality, path in report["images"]:
        key = path.casefold()
        evidence = report["evidence"].get(key, "")
        status = quality
        if origin == "mismatch":
            status = "provenance_incoherente"
        elif origin == "synthetic":
            status = "exclue_synthetique"
        elif origin == "unknown":
            status = "origine_inconnue"
        elif quality == "valide" and not session:
            status = "session_a_verifier"

        if quality == "valide" and not session and origin in {"real", "unknown"}:
            pending.append((participant, gesture, Path(path).name, path))

        # Conserve une déclaration contestée pour permettre sa correction.
        stored_origin, stored_session = (
            report["entries"].get(key, ("unknown", ""))
            if origin == "mismatch" else (origin, session)
        )
        rows.append((
            path, participant, gesture, stored_session, Path(path).name,
            stored_origin, status, evidence,
        ))

    write_csv(
        root / "provenance.csv",
        ("path", "participant", "geste", "session", "fichier",
         "origin", "statut", "evidence"),
        rows,
    )
    write_csv(review, ("participant", "geste", "fichier", "path"), pending)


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


def load_capture_history(
    folder: Path, root: Path, provenance: dict[str, tuple[str, str]]
) -> dict[Path, tuple[str, np.ndarray]]:
    """Retrouve les silhouettes valides du geste lors d'une reprise."""
    captures = {}
    for path in sorted(folder.glob("*.png")):
        origin, session = image_provenance(path, root, provenance)
        if origin == "real":
            image, _ = check_image(path)
            if image is not None:
                captures[path] = (session, image)
    return captures


def save_capture(
    folder: Path, participant: str, gesture: str, session: str,
    silhouette: np.ndarray, counter: int,
) -> Path:
    """Valide la prise puis enregistre son PNG et sa seule entrée de manifeste."""
    if (
        not isinstance(silhouette, np.ndarray)
        or silhouette.shape != (config.SILHOUETTE_SIZE,) * 2
        or silhouette.dtype != np.uint8
        or not np.all((silhouette == 0) | (silhouette == 255))
        or not np.any(silhouette)
    ):
        raise ValueError("Silhouette attendue : uint8 64x64 binaire non vide.")
    if (
        participant not in DEFAULT_PARTICIPANTS or gesture not in config.GESTURES
        or session not in DEFAULT_SESSIONS
        or folder.name != gesture or folder.parent.name != participant
    ):
        raise ValueError("Participant, geste, session ou dossier incohérents.")
    ok, encoded = cv2.imencode(".png", silhouette)
    if not ok:
        raise OSError("Échec de l'encodage PNG.")
    folder.mkdir(parents=True, exist_ok=True)
    root = folder.parent.parent
    with capture_lock(root):
        fields, rows = read_capture_manifest(root)
        provenance = load_provenance(root)
        captures = load_capture_history(folder, root, provenance)
        if sum(name == session for name, _ in captures.values()) >= MIN_PER_SESSION:
            raise ValueError("Quota de 25 captures atteint pour ce geste et session.")
        while True:
            path = folder / build_capture_filename(
                participant, gesture, session, counter
            )
            try:
                target = path.open("xb")
                break
            except FileExistsError:
                counter += 1
        try:
            with target:
                payload = encoded.tobytes()
                if target.write(payload) != len(payload):
                    raise OSError("Écriture PNG incomplète.")
            if validate_png(path)[1] != "valide":
                raise OSError("Le PNG enregistré est invalide.")
            relative = path.relative_to(root).as_posix()
            if any(row["path"].replace("\\", "/").casefold()
                   == relative.casefold() for row in rows):
                raise ValueError("Cette capture figure déjà dans le manifeste.")
            row = dict.fromkeys(fields, "")
            values = {
                "path": relative, "participant": participant, "geste": gesture,
                "session": session, "fichier": path.name, "origin": "real",
                "statut": "valide", "evidence": "Capture webcam de cette session.",
            }
            row.update({key: value for key, value in values.items() if key in fields})
            write_capture_manifest(root, fields, rows + [row])
        except BaseException:
            # Ce chemin a été créé exclusivement par cette tentative.
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                raise RuntimeError(
                    f"Collecte interrompue, prise non synchronisée : {path}"
                ) from error
            raise
    return path


def run_collection(args: argparse.Namespace) -> None:
    """Lance la session interactive de collecte webcam."""
    dataset_root = Path(args.dataset)
    participants_list = list(DEFAULT_PARTICIPANTS)
    provenance = load_provenance(dataset_root)
    sessions_list = list(DEFAULT_SESSIONS)

    p_idx = participants_list.index(args.participant)
    s_idx = sessions_list.index(args.session)
    g_idx = list(config.GESTURES).index(args.gesture)

    cap = open_camera(args.camera, config.FRAME_WIDTH, config.FRAME_HEIGHT)

    background: Optional[np.ndarray] = None
    saved_count = 0
    saved_history: Dict[Tuple[str, str], List[Path]] = defaultdict(list)
    cached: Dict[Tuple[str, str], Dict[Path, Tuple[str, np.ndarray]]] = {}
    capture_seq: int = 0
    last_saved_at: Dict[Tuple[str, str], float] = {}
    feedback_msg = "Calibrez d'abord l'arriere-plan (ROI vide -> b)"

    print("Consentement requis : assurez-vous d'avoir l'accord du participant.")
    print("Touches : b=calibrer | 1..5=geste | p=participant | n=session")
    print("          ESPACE=capturer | d=annuler la derniere prise | q=quitter")
    previous_menu = None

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
            session_key = (participant, session)
            session_counts = {}
            for index, label in enumerate(config.GESTURES):
                class_key = (participant, label)
                if class_key not in cached:
                    cached[class_key] = load_capture_history(
                        dataset_root / participant / label, dataset_root, provenance
                    )
                session_counts[index] = sum(
                    name == session for name, _ in cached[class_key].values()
                )
            incomplete = [
                index for index, count in session_counts.items()
                if count < MIN_PER_SESSION
            ]
            if incomplete and g_idx not in incomplete:
                g_idx = incomplete[0]

            menu = tuple((index, session_counts[index]) for index in incomplete)
            current_menu = (session_key, menu)
            missing_labels = [
                f"{index + 1}:{config.GESTURES[index]} "
                f"{session_counts[index]}/{MIN_PER_SESSION}"
                for index in incomplete
            ]
            if current_menu != previous_menu:
                print(f"{participant}/{session} " +
                      (", ".join(missing_labels) or "quota atteint"))
                previous_menu = current_menu

            gesture = config.GESTURES[g_idx]
            captures = cached[(participant, gesture)]
            folder = dataset_root / participant / gesture

            view = make_debug_view(roi, result)
            hand_ok = bool(result is not None and result.present)
            active = (
                f" [{g_idx + 1}] {gesture} {session_counts[g_idx]}/{MIN_PER_SESSION}"
                if incomplete else " Quota atteint"
            )
            line = f"{participant} | {session} |{active}"
            for row, start in enumerate(range(0, len(missing_labels), 2)):
                cv2.putText(
                    view, "  ".join(missing_labels[start:start + 2]),
                    (8, 43 + 20 * row), cv2.FONT_HERSHEY_SIMPLEX,
                    0.45, (0, 255, 255), 1, cv2.LINE_AA,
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
                selected = key - ord("1")
                if selected in incomplete:
                    g_idx = selected
                    feedback_msg = f"Geste actif : {config.GESTURES[g_idx]}"
            elif key == ord("p"):
                p_idx = (p_idx + 1) % len(participants_list)
                background = None
                feedback_msg = f"Participant actif : {participants_list[p_idx]}"
                print(feedback_msg)
            elif key == ord("n"):
                s_idx = (s_idx + 1) % len(sessions_list)
                background = None
                feedback_msg = f"Session active : {sessions_list[s_idx]}"
                print(feedback_msg)
            elif key == ord("d"):
                try:
                    removed = delete_last_capture(
                        saved_history[session_key], dataset_root, participant, session
                    )
                except (OSError, ValueError, csv.Error) as error:
                    feedback_msg = f"Annulation impossible : {error}"
                else:
                    if removed is None:
                        feedback_msg = "Aucune nouvelle prise dans cette session."
                    else:
                        cached[(participant, removed.parent.name)].pop(removed, None)
                        provenance.pop(
                            removed.relative_to(dataset_root).as_posix().casefold(),
                            None,
                        )
                        last_saved_at.pop(session_key, None)
                        saved_count -= 1
                        feedback_msg = f"Capture annulee : {removed.name}"
                print(feedback_msg)
            elif key == ord(" "):
                if not incomplete:
                    feedback_msg = "Quota atteint pour cette session."
                    continue
                if background is None:
                    feedback_msg = "Calibrez d'abord l'arriere-plan avec 'b'."
                    print(feedback_msg)
                elif result is None or not result.present or result.silhouette is None:
                    feedback_msg = "Aucune main valide : rien enregistre."
                    print(feedback_msg)
                else:
                    now = time.monotonic()
                    accepted, reason = should_accept_capture(
                        result.silhouette,
                        None,
                        now=now,
                        last_time=last_saved_at.get(session_key),
                        min_interval_s=args.min_interval,
                        min_diff_ratio=args.min_diff,
                    )
                    if accepted:
                        for _, previous in captures.values():
                            difference = compute_difference_ratio(result.silhouette, previous)
                            if difference == 0 or difference < args.min_diff:
                                accepted = False
                                reason = "Silhouette trop proche d'une capture existante."
                                break
                    if not accepted:
                        feedback_msg = reason
                        print(f"Ignorée : {reason}")
                    else:
                        try:
                            path = save_capture(
                                folder, participant, gesture, session,
                                result.silhouette, capture_seq,
                            )
                        except (OSError, ValueError, csv.Error) as error:
                            feedback_msg = f"Capture refusee : {error}"
                            print(feedback_msg)
                            continue
                        capture_seq += 1
                        saved_count += 1
                        saved_history[session_key].append(path)
                        relative = path.relative_to(dataset_root).as_posix().casefold()
                        provenance[relative] = ("real", session)
                        last_saved_at[session_key] = now
                        captures[path] = (session, result.silhouette.copy())
                        feedback_msg = "Capture enregistree."
                        print(f"Enregistrée : {path}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print(f"Collecte terminée : {saved_count} nouvelle(s) capture(s).")


def parse_args() -> argparse.Namespace:
    """Parse les arguments CLI pour la collecte ou la vérification."""
    parser = argparse.ArgumentParser(
        description="Collecte et vérification du dataset de silhouettes 64x64."
    )
    parser.add_argument(
        "--participant", choices=DEFAULT_PARTICIPANTS, default=DEFAULT_PARTICIPANTS[0]
    )
    parser.add_argument(
        "--session", type=str.lower, choices=DEFAULT_SESSIONS,
        default=DEFAULT_SESSIONS[0],
    )
    parser.add_argument(
        "--report", type=Path,
        default=config.RESULTS_DIR / "verification_sessions.csv",
        help="Destination CSV de la vérification, hors du dossier dataset.",
    )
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
    args = parser.parse_args()
    if not SESSION_ID.fullmatch(args.session):
        parser.error("--session doit être de la forme session1 ou session-20261225.")
    if args.min_interval < 0 or not 0 <= args.min_diff <= 1:
        parser.error("--min-interval doit être positif et --min-diff compris entre 0 et 1.")
    return args


def main() -> None:
    """Point d'entrée CLI."""
    args = parse_args()
    if args.verify:
        output = args.report.resolve()
        root = Path(args.dataset).resolve()
        if output.suffix.lower() != ".csv" or output.is_relative_to(root):
            raise SystemExit("Le rapport doit être un CSV situé hors du dataset.")
        review = output.with_name(MANUAL_REVIEW_FILENAME)
        if output == review:
            raise SystemExit("Choisissez un nom distinct du CSV de contrôle manuel.")
        try:
            report = verify_dataset(root)
            if root.is_dir():
                write_provenance_reports(report, root, review)
            write_verification_csv(report, output)
        except (OSError, ValueError, csv.Error) as exc:
            raise SystemExit(f"Vérification impossible : {exc}") from exc
        print_verification_report(report)
        print(f"Rapport CSV : {args.report}")
        if root.is_dir():
            print(f"Manifeste : {root / 'provenance.csv'}")
            print(f"Contrôle manuel : {review}")
        if report["errors"] or (args.strict and not report["meets_targets"]):
            raise SystemExit(1)
        return
    run_collection(args)


if __name__ == "__main__":
    main()
