"""Règles communes de provenance des silhouettes du dataset officiel."""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import config

SESSION_ID = re.compile(r"session[A-Za-z0-9-]*")
_CAPTURE = re.compile(
    r"(?P<participant>participant_\d+)_(?P<gesture>[a-z_]+)_"
    r"(?P<session>session[A-Za-z0-9-]*)_"
    r"(?P<stamp>\d{8}_\d{6})_\d+\.png",
    re.IGNORECASE,
)
_SYNTHETIC = re.compile(r"(?:^|[^a-z0-9])synthetic(?:$|[^a-z0-9])", re.I)


def validate_png(
    path: Path, strict_size: bool = True
) -> tuple[np.ndarray | None, str]:
    """Contrôle le PNG binaire sans conversion ni modification du fichier.

    Le mode permissif autorise une taille différente pour les anciens appels
    au chargeur qui demandent explicitement un redimensionnement en mémoire.
    """
    if path.suffix.lower() != ".png":
        return None, "format_invalide"
    try:
        with path.open("rb") as source:
            signature = source.read(8)
        if signature != b"\x89PNG\r\n\x1a\n":
            return None, "corrompue"
        image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    except (OSError, cv2.error):
        return None, "corrompue"
    if image is None:
        return None, "corrompue"
    expected = (config.SILHOUETTE_SIZE,) * 2
    if strict_size and image.shape[:2] != expected:
        return None, "dimensions_incorrectes"
    if image.ndim != 2 or image.dtype != np.uint8:
        return None, "format_invalide"
    if not np.all((image == 0) | (image == 255)):
        return None, "non_binaire"
    if not np.any(image):
        return None, "vide"
    return image, "valide"


def capture_metadata(name: str) -> dict[str, str]:
    """Extrait les métadonnées d'un nom de capture complet et daté."""
    match = _CAPTURE.fullmatch(name)
    if not match:
        return {}
    fields = match.groupdict()
    try:
        datetime.strptime(fields["stamp"], "%Y%m%d_%H%M%S")
    except ValueError:
        return {}
    return fields


def load_provenance(
    root: Path, evidence_by_path: dict[str, str] | None = None
) -> dict[str, tuple[str, str]]:
    """Charge les annotations manuelles sans toucher aux images."""
    path = root / "provenance.csv"
    if not path.exists():
        return {}
    entries = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = {"path", "origin", "session"}
        if not fields.issubset(reader.fieldnames or ()):
            raise ValueError("provenance.csv : colonnes path, origin, session requises.")
        participants = (*config.PARTICIPANTS_TRAIN, config.PARTICIPANT_TEST)
        for row in reader:
            relative = (row["path"] or "").strip().replace("\\", "/")
            parts = relative.split("/")
            origin = (row["origin"] or "").strip().lower()
            session = (row["session"] or "").strip().lower()
            evidence = (row.get("evidence") or "").strip()
            if (
                len(parts) != 3 or parts[0] not in participants
                or parts[1] not in config.GESTURES
                or ":" in relative
                or parts[-1] in {"", ".", ".."}
                or (session and Path(parts[-1]).suffix.lower() != ".png")
                or not (root / relative).is_file()
                or relative.casefold() in entries
                or origin not in {"real", "synthetic", "unknown"}
                or (session and (origin != "real" or not SESSION_ID.fullmatch(session)))
            ):
                raise ValueError(f"provenance.csv : entrée invalide, ligne {reader.line_num}.")
            if (
                session and not capture_metadata(parts[-1])
                and not evidence
            ):
                raise ValueError(
                    f"provenance.csv, ligne {reader.line_num} : "
                    "une session manuelle exige une référence dans evidence."
                )
            key = relative.casefold()
            entries[key] = (origin, session)
            if evidence_by_path is not None:
                evidence_by_path[key] = evidence
    return entries


def image_provenance(
    path: Path, root: Path, entries: dict[str, tuple[str, str]]
) -> tuple[str, str]:
    """Résout l'origine et la session selon le nom et le manifeste."""
    relative = path.relative_to(root).as_posix().casefold()
    origin, session = entries.get(relative, ("", ""))
    if _SYNTHETIC.search(path.stem) or origin == "synthetic":
        return "synthetic", ""
    metadata = capture_metadata(path.name)
    legacy_label = next(
        (gesture for gesture in config.GESTURES
         if re.fullmatch(rf"{gesture}_\d+\.png", path.name, re.I)),
        None,
    )
    if legacy_label and legacy_label != path.parent.name:
        return "mismatch", ""
    if metadata and (
        metadata["participant"].lower() != path.parent.parent.name.lower()
        or metadata["gesture"].lower() != path.parent.name.lower()
    ):
        return "mismatch", ""
    if origin == "unknown":
        return "unknown", ""
    named_session = metadata.get("session", "").lower()
    if session and named_session and session != named_session:
        return "mismatch", ""
    # Les anciens PNG du corpus participant restent utilisables sans session.
    return "real", session or named_session
