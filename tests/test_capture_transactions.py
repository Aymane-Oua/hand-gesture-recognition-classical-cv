"""Teste les transactions de collecte dans un dataset temporaire sans webcam."""

from __future__ import annotations

import argparse
import csv
import io
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cv2
import numpy as np

import collect_data
from collect_data import delete_last_capture, run_collection, save_capture


class TestCaptureTransactions(unittest.TestCase):
    """Vérifie enregistrement, annulation, reprise et protection des données."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.image = np.zeros((64, 64), dtype=np.uint8)
        self.image[12:48, 18:44] = 255
        self.folder = self.root / "participant_01" / "fist"

    def capture(self, participant="participant_01", session="session1", counter=0):
        """Enregistre une prise dans le dataset temporaire du test."""
        return save_capture(
            self.root / participant / "fist", participant, "fist", session,
            self.image, counter,
        )

    def rows(self):
        """Lit le manifeste temporaire sans provoquer sa reconstruction."""
        with (self.root / "provenance.csv").open(
            encoding="utf-8-sig", newline=""
        ) as source:
            return list(csv.DictReader(source))

    def manifest_bytes(self):
        """Retourne les octets du manifeste pour contrôler un échec."""
        path = self.root / "provenance.csv"
        return path.read_bytes() if path.exists() else None

    def test_capture_and_manifest_entry(self):
        path = self.capture()
        np.testing.assert_array_equal(cv2.imread(str(path), 0), self.image)
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["path"], path.relative_to(self.root).as_posix())
        self.assertEqual(rows[0]["participant"], "participant_01")
        self.assertEqual(rows[0]["geste"], "fist")
        self.assertEqual(rows[0]["session"], "session1")
        self.assertEqual(rows[0]["origin"], "real")

    def test_invalid_arrays_leave_dataset_untouched(self):
        invalid = [
            None, np.zeros((64, 64), np.uint8),
            np.full((64, 64), 127, np.uint8),
            np.ones((32, 64), np.uint8) * 255,
            np.ones((64, 64, 3), np.uint8) * 255,
            self.image.astype(np.float32), self.image.astype(np.uint16),
        ]
        for image in invalid:
            with self.subTest(shape=getattr(image, "shape", None)):
                with patch("collect_data.cv2.imencode") as encode:
                    with self.assertRaises(ValueError):
                        save_capture(self.folder, "participant_01", "fist",
                                     "session1", image, 0)
                    encode.assert_not_called()
                self.assertEqual(list(self.root.iterdir()), [])

    def test_image_write_failure_keeps_existing_manifest(self):
        original = self.capture()
        original_data = original.read_bytes()
        before = self.manifest_bytes()
        original_open = Path.open

        def failed_open(path, *args, **kwargs):
            if path.suffix == ".png" and args and args[0] == "xb":
                raise OSError("Disque indisponible")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", failed_open):
            with self.assertRaises(OSError):
                self.capture(counter=1)
        self.assertEqual(self.manifest_bytes(), before)
        self.assertEqual(original.read_bytes(), original_data)
        self.assertEqual(list(self.folder.glob("*.png")), [original])

    def test_failed_manifest_write_rolls_back_only_new_image(self):
        original = self.capture()
        before = self.manifest_bytes()
        with patch("collect_data.write_capture_manifest", side_effect=OSError("CSV")):
            with self.assertRaises(OSError):
                self.capture(counter=1)
        self.assertEqual(self.manifest_bytes(), before)
        self.assertEqual(list(self.folder.glob("*.png")), [original])

    def test_partial_image_write_is_removed_without_manifest_entry(self):
        original_open = Path.open
        partial_file = Mock()
        partial_file.write.return_value = 1

        def partial_open(path, *args, **kwargs):
            if path.suffix == ".png" and args and args[0] == "xb":
                with original_open(path, "xb") as target:
                    target.write(b"x")
                return partial_file
            return original_open(path, *args, **kwargs)

        partial_file.__enter__ = Mock(return_value=partial_file)
        partial_file.__exit__ = Mock(return_value=False)
        with patch.object(Path, "open", partial_open):
            with self.assertRaisesRegex(OSError, "incomplète"):
                self.capture()
        self.assertEqual(list(self.root.rglob("*.png")), [])
        self.assertIsNone(self.manifest_bytes())

    def test_atomic_manifest_failure_preserves_original_bytes(self):
        original = self.capture()
        before = self.manifest_bytes()
        with patch.object(Path, "replace", side_effect=OSError("CSV indisponible")):
            with self.assertRaises(OSError):
                self.capture(counter=1)
        self.assertEqual(before, self.manifest_bytes())
        self.assertEqual(list(self.folder.glob("*.png")), [original])
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_bad_encoded_png_is_not_registered(self):
        with patch("collect_data.cv2.imencode", return_value=(
            True, np.frombuffer(b"PNG invalide", dtype=np.uint8)
        )):
            with self.assertRaises(OSError):
                self.capture()
        self.assertIsNone(self.manifest_bytes())
        self.assertEqual(list(self.root.rglob("*.png")), [])

    def test_filename_collision_produces_unique_entries(self):
        with patch("collect_data.time.strftime", return_value="20261225_120000"):
            first = self.capture()
            second = self.capture()
        self.assertNotEqual(first, second)
        paths = [row["path"] for row in self.rows()]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(len(paths), 2)

    def test_previous_metadata_and_unknown_session_are_preserved(self):
        self.folder.mkdir(parents=True)
        path = self.folder / "fist_001.png"
        self.assertTrue(cv2.imwrite(str(path), self.image))
        fields = ["path", "participant", "geste", "session", "fichier",
                  "origin", "statut", "evidence", "note_personnelle"]
        original = {
            "path": path.relative_to(self.root).as_posix(),
            "participant": "participant_01", "geste": "fist", "session": "",
            "fichier": path.name, "origin": "real", "statut": "session_a_verifier",
            "evidence": "Note historique", "note_personnelle": "À préserver",
        }
        with (self.root / "provenance.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as target:
            writer = csv.DictWriter(target, fields)
            writer.writeheader()
            writer.writerow(original)
        self.capture()
        self.assertEqual(self.rows()[0], original)
        self.assertEqual(self.rows()[1]["note_personnelle"], "")

    def test_delete_last_capture_and_only_its_entry(self):
        previous = self.capture()
        current = self.capture(counter=1)
        history = [current]
        removed = delete_last_capture(history, self.root, "participant_01", "session1")
        self.assertEqual(removed, current)
        self.assertFalse(current.exists())
        self.assertTrue(previous.exists())
        self.assertEqual(history, [])
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0]["path"], previous.relative_to(self.root).as_posix())
        self.assertIsNone(delete_last_capture(
            history, self.root, "participant_01", "session1"
        ))
        self.assertTrue(previous.exists())

    def test_other_participants_and_sessions_are_protected(self):
        first = self.capture(session="session1")
        other_session = self.capture(session="session2")
        other_participant = self.capture(participant="participant_03")
        before = self.manifest_bytes()
        for path in (other_session, other_participant):
            history = [path]
            with self.assertRaises(ValueError):
                delete_last_capture(history, self.root, "participant_01", "session1")
            self.assertEqual(history, [path])
            self.assertTrue(path.exists())
        self.assertEqual(self.manifest_bytes(), before)
        self.assertTrue(first.exists())

    def test_failed_deletion_restores_capture_and_history(self):
        path = self.capture()
        payload = path.read_bytes()
        before = self.manifest_bytes()
        history = [path]
        with patch("collect_data.write_capture_manifest", side_effect=OSError("CSV")):
            with self.assertRaises(OSError):
                delete_last_capture(history, self.root, "participant_01", "session1")
        self.assertEqual(history, [path])
        self.assertEqual(path.read_bytes(), payload)
        self.assertEqual(self.manifest_bytes(), before)

    def test_failed_image_deletion_preserves_manifest_and_history(self):
        path = self.capture()
        before = self.manifest_bytes()
        history = [path]
        original_unlink = Path.unlink

        def failed_unlink(candidate, *args, **kwargs):
            if candidate == path:
                raise OSError("Image verrouillée")
            return original_unlink(candidate, *args, **kwargs)

        with patch.object(Path, "unlink", failed_unlink):
            with self.assertRaises(OSError):
                delete_last_capture(history, self.root, "participant_01", "session1")
        self.assertEqual(history, [path])
        self.assertTrue(path.exists())
        self.assertEqual(before, self.manifest_bytes())

    def test_existing_collection_lock_blocks_other_transaction(self):
        original = self.capture()
        before = self.manifest_bytes()
        lock = self.root / ".collect_data.lock"
        lock.write_bytes(b"autre instance")
        with self.assertRaises(FileExistsError):
            self.capture(counter=1)
        self.assertEqual(before, self.manifest_bytes())
        self.assertEqual(list(self.folder.glob("*.png")), [original])
        self.assertEqual(lock.read_bytes(), b"autre instance")

    def test_quota_is_checked_on_disk_before_writing(self):
        for index in range(25):
            self.capture(counter=index)
        before = self.manifest_bytes()
        with self.assertRaisesRegex(ValueError, "Quota"):
            self.capture(counter=25)
        self.assertEqual(self.manifest_bytes(), before)
        self.assertEqual(len(list(self.folder.glob("*.png"))), 25)

    def test_invalid_scope_is_rejected_before_writing(self):
        with self.assertRaises(ValueError):
            save_capture(self.folder, "participant_03", "fist", "session1",
                         self.image, 0)
        with self.assertRaises(ValueError):
            self.capture(session="session_1")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_webcam_loop_d_key_with_fully_mocked_devices(self):
        """Exerce la touche d avec une caméra factice et toutes les fenêtres simulées."""
        args = argparse.Namespace(
            dataset=str(self.root), participant="participant_01", session="session1",
            gesture="fist", camera=0, threshold=30, gaussian=5, morph=5,
            min_area=2500, min_interval=0, min_diff=0,
        )
        camera = Mock()
        camera.read.return_value = (True, np.zeros((480, 640, 3), np.uint8))
        result = SimpleNamespace(present=True, silhouette=self.image)
        with ExitStack() as stack:
            stack.enter_context(patch("collect_data.open_camera", return_value=camera))
            stack.enter_context(patch("collect_data.segment_hand", return_value=result))
            stack.enter_context(patch("collect_data.capture_background", return_value=self.image))
            stack.enter_context(patch("collect_data.make_debug_view", return_value=(
                np.zeros((600, 900, 3), np.uint8)
            )))
            stack.enter_context(patch("collect_data.cv2.imshow"))
            stack.enter_context(patch("collect_data.cv2.destroyAllWindows"))
            stack.enter_context(patch("collect_data.cv2.waitKey", side_effect=[
                ord("b"), ord(" "), ord("d"), ord(" "), ord("q")
            ]))
            stack.enter_context(patch("sys.stdout", new_callable=io.StringIO))
            run_collection(args)
        camera.release.assert_called_once()
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(len(list(self.folder.glob("*.png"))), 1)


if __name__ == "__main__":
    unittest.main()
