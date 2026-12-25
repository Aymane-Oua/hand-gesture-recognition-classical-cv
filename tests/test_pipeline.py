"""Tests unitaires de la chaîne sur images synthétiques (sans webcam).

Lancer depuis la racine du projet :
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse
import config
from app import GestureStabilizer, Slideshow, resolve_preprocessing_params
from collect_data import (
    build_capture_filename,
    delete_last_capture,
    extract_session_from_name,
    save_capture,
    should_accept_capture,
    verify_dataset,
)
from evaluate import (
    compute_metrics,
    write_comparison_csv,
    write_comparison_markdown,
)
from features import (
    build_matrices,
    extract_features,
    extract_hog,
    extract_pixels,
    save_hog_visualizations,
)
from preprocessing import (
    apply_morphology,
    capture_background,
    compute_difference_and_mask,
    extract_largest_contour_silhouette,
    extract_roi,
    normalize_silhouette,
    preprocess_gray,
    segment_hand,
)


def synthetic_roi(with_hand: bool = True) -> np.ndarray:
    """Crée une ROI 300x300 synthétique (main claire sur fond sombre uni)."""
    roi = np.full((300, 300, 3), 40, dtype=np.uint8)
    if with_hand:
        cv2.rectangle(roi, (110, 150), (200, 270), (220, 220, 220), -1)
        for x in (118, 148, 178):
            cv2.rectangle(roi, (x, 60), (x + 18, 160), (220, 220, 220), -1)
    return roi


class TestAcquisitionAndPreprocessing(unittest.TestCase):
    """Vérifie ROI, copie défensive, filtrage gaussien et morphologie."""

    def test_extract_roi_coordinates_and_copy(self) -> None:
        frame = np.full((480, 640, 3), 50, dtype=np.uint8)
        roi, bbox = extract_roi(frame, roi_size=300)
        self.assertEqual(bbox, (170, 90, 470, 390))
        self.assertEqual(roi.shape, (300, 300, 3))
        # Dessiner sur frame après extraction ne doit pas modifier roi
        cv2.rectangle(frame, (170, 90), (470, 390), (0, 255, 0), 5)
        self.assertTrue(np.all(roi == 50))

    def test_invalid_gaussian_kernel_rejected(self) -> None:
        roi = synthetic_roi(with_hand=False)
        with self.assertRaises(ValueError):
            preprocess_gray(roi, gaussian_kernel=4)
        with self.assertRaises(ValueError):
            preprocess_gray(roi, gaussian_kernel=0)

    def test_difference_threshold_and_morphology(self) -> None:
        bg = capture_background(synthetic_roi(with_hand=False), gaussian_kernel=5)
        roi = synthetic_roi(with_hand=True)
        # Ajoute un petit parasite isolé (1x1) qui doit être supprimé par l'ouverture
        roi[10, 10] = (255, 255, 255)
        diff, mask_raw = compute_difference_and_mask(
            roi, bg, threshold=30, gaussian_kernel=5
        )
        self.assertEqual(diff.shape, (300, 300))
        self.assertTrue(set(np.unique(mask_raw)) <= {0, 255})
        mask_clean = apply_morphology(mask_raw, morph_kernel=5)
        self.assertEqual(mask_clean[10, 10], 0)


class TestSegmentationAndNormalization(unittest.TestCase):
    """Vérifie l'extraction du plus grand contour (bitwise_and) et la taille 64x64."""

    def test_hand_detected_and_normalized(self) -> None:
        background = capture_background(synthetic_roi(with_hand=False))
        result = segment_hand(synthetic_roi(), background)
        self.assertTrue(result.present)
        self.assertIsNotNone(result.silhouette)
        self.assertEqual(result.silhouette.shape, (64, 64))
        self.assertEqual(result.silhouette.dtype, np.uint8)
        self.assertTrue(set(np.unique(result.silhouette)) <= {0, 255})

    def test_no_hand(self) -> None:
        background = capture_background(synthetic_roi(with_hand=False))
        result = segment_hand(synthetic_roi(with_hand=False), background)
        self.assertFalse(result.present)
        self.assertIsNone(result.silhouette)

    def test_below_min_area_reports_no_hand(self) -> None:
        mask = np.zeros((300, 300), dtype=np.uint8)
        cv2.rectangle(mask, (100, 100), (120, 120), 255, -1)  # aire = 400
        present, contour, bbox, silhouette, area = extract_largest_contour_silhouette(
            mask, min_area=2500.0
        )
        self.assertFalse(present)
        self.assertIsNotNone(contour)
        self.assertIsNone(bbox)
        self.assertIsNone(silhouette)
        self.assertLess(area, 2500.0)

    def test_largest_contour_and_bitwise_and_preserve_hole(self) -> None:
        mask = np.zeros((300, 300), dtype=np.uint8)
        # Grand objet avec trou interne
        cv2.rectangle(mask, (80, 60), (220, 240), 255, -1)
        cv2.rectangle(mask, (130, 120), (170, 180), 0, -1)
        # Petit objet parasite secondaire (doit être éliminé)
        cv2.rectangle(mask, (10, 10), (45, 45), 255, -1)
        present, _, bbox, silhouette, _ = extract_largest_contour_silhouette(
            mask, min_area=1000.0, silhouette_size=64
        )
        self.assertTrue(present)
        self.assertEqual(bbox[0], 80)
        self.assertEqual(silhouette.shape, (64, 64))
        # Le centre de la silhouette normalisée doit rester noir (trou préservé)
        self.assertEqual(silhouette[32, 32], 0)
        self.assertEqual(silhouette[12, 32], 255)

    def test_normalize_preserves_aspect_ratio_tall_and_wide(self) -> None:
        tall = np.full((200, 120), 255, dtype=np.uint8)
        norm_tall = normalize_silhouette(tall, size=64)
        self.assertEqual(norm_tall.shape, (64, 64))
        cols = np.where(norm_tall.any(axis=0))[0]
        self.assertEqual(len(cols), 38)
        self.assertEqual(cols[0], 13)
        self.assertTrue(set(np.unique(norm_tall)) <= {0, 255})

        wide = np.full((120, 200), 255, dtype=np.uint8)
        norm_wide = normalize_silhouette(wide, size=64)
        self.assertEqual(norm_wide.shape, (64, 64))
        rows = np.where(norm_wide.any(axis=1))[0]
        self.assertEqual(len(rows), 38)
        self.assertEqual(rows[0], 13)
        self.assertTrue(set(np.unique(norm_wide)) <= {0, 255})


class TestFeatures(unittest.TestCase):
    """Vérifie dimensions, plages de valeurs, alignement et visualisation HOG."""

    def _make_sample(self, x1: int, y1: int, x2: int, y2: int) -> np.ndarray:
        image = np.zeros((64, 64), dtype=np.uint8)
        cv2.rectangle(image, (x1, y1), (x2, y2), 255, -1)
        return image

    def test_pixels_and_hog_dimensions_and_ranges(self) -> None:
        image = self._make_sample(20, 10, 44, 60)
        pix = extract_pixels(image)
        self.assertEqual(pix.shape, (config.PIXELS_FEATURE_DIM,))
        self.assertEqual(pix.dtype, np.float32)
        self.assertGreaterEqual(float(pix.min()), 0.0)
        self.assertLessEqual(float(pix.max()), 1.0)

        hog_vec, hog_img = extract_hog(image, visualize=True)
        self.assertEqual(hog_vec.shape, (config.HOG_FEATURE_DIM,))
        self.assertEqual(hog_vec.dtype, np.float32)
        self.assertTrue(np.all(np.isfinite(hog_vec)))
        self.assertEqual(hog_img.shape, (64, 64))

    def test_invalid_shape_and_kind_rejected(self) -> None:
        wrong = np.zeros((32, 32), dtype=np.uint8)
        with self.assertRaises(ValueError):
            extract_pixels(wrong)
        with self.assertRaises(ValueError):
            extract_hog(wrong)
        with self.assertRaises(ValueError):
            extract_features(self._make_sample(10, 10, 30, 30), "inconnu")

    def test_matrices_alignment(self) -> None:
        imgs = [
            self._make_sample(18, 18, 46, 46),
            self._make_sample(26, 6, 38, 58),
            self._make_sample(10, 20, 54, 54),
        ]
        matrices = build_matrices(imgs)
        x_pix, x_hog = matrices["pixels"], matrices["hog"]
        self.assertEqual(x_pix.shape, (3, 4096))
        self.assertEqual(x_hog.shape, (3, 1764))
        for i, img in enumerate(imgs):
            np.testing.assert_array_equal(x_pix[i], extract_pixels(img))
            np.testing.assert_array_equal(x_hog[i], extract_hog(img))

    def test_save_hog_visualizations_handles_partial_and_full_classes(self) -> None:
        imgs = [self._make_sample(15 + i, 10, 45, 55) for i in range(5)]
        labels = np.array(config.GESTURES)
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path, missing = save_hog_visualizations(
                imgs, labels, output_path=Path(tmpdir) / "hog.png"
            )
            self.assertTrue(out_path.exists())
            self.assertGreater(out_path.stat().st_size, 1000)
            self.assertEqual(missing, [])


class TestStabilizer(unittest.TestCase):
    """Vérifie la stabilisation temporelle (5 frames, majorité >= 3)."""

    def test_majority_and_single_trigger(self) -> None:
        stabilizer = GestureStabilizer()
        results = [
            stabilizer.update(p)
            for p in ["fist", "fist", "open_hand", "fist", "fist"]
        ]
        self.assertEqual(results, [None, None, None, None, "fist"])
        self.assertIsNone(stabilizer.update("fist"))
        self.assertIsNone(stabilizer.update(None))
        results = [stabilizer.update("fist") for _ in range(5)]
        self.assertEqual(results[-1], "fist")


class TestSlideshow(unittest.TestCase):
    """Vérifie le déclenchement des commandes du diaporama."""

    def test_commands(self) -> None:
        show = Slideshow(n_slides=5)
        self.assertEqual(show.apply("two_fingers"), "Suivant")
        self.assertEqual(show.index, 1)
        self.assertEqual(show.apply("one_finger"), "Sélectionner")
        self.assertEqual(show.apply("thumbs_up"), "Valider")
        self.assertEqual(show.validated, 1)
        self.assertEqual(show.apply("open_hand"), "Lecture")
        self.assertTrue(show.playing)
        self.assertEqual(show.apply("fist"), "Pause")
        self.assertFalse(show.playing)


class TestCollectAndEvaluate(unittest.TestCase):
    """Vérifie les utilitaires réutilisables de collecte, évaluation et config."""

    def test_anti_duplicate_and_session_filename(self) -> None:
        sil_a = np.zeros((64, 64), dtype=np.uint8)
        sil_a[12:48, 12:48] = 255
        sil_b = sil_a.copy()
        sil_b[12:48, 22:58] = 255
        # Refusé car délai trop court
        ok_fast, _ = should_accept_capture(sil_b, sil_a, now=1.1, last_time=1.0)
        self.assertFalse(ok_fast)
        # Refusé car silhouette identique
        ok_same, _ = should_accept_capture(sil_a, sil_a, now=2.0, last_time=1.0)
        self.assertFalse(ok_same)
        # Accepté car délai et différence suffisants
        ok_diff, _ = should_accept_capture(sil_b, sil_a, now=2.0, last_time=1.0)
        self.assertTrue(ok_diff)

        name = build_capture_filename(
            "participant_01", "fist", "session2", 3, timestamp="20261224_193000"
        )
        self.assertEqual(name, "participant_01_fist_session2_20261224_193000_0003.png")
        self.assertEqual(extract_session_from_name(name), "session2")

    def test_verify_dataset_and_delete_last(self) -> None:
        sil = np.zeros((64, 64), dtype=np.uint8)
        sil[10:50, 10:50] = 255
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            cls_dir = root / "participant_01" / "fist"
            cls_dir.mkdir(parents=True)
            file_path = save_capture(
                cls_dir, "participant_01", "fist", "session1", sil, 0
            )
            (root / "participant_01" / "label_invalide").mkdir()

            report = verify_dataset(root, min_per_gesture=1, min_sessions=1)
            self.assertEqual(report["total_valid"], 1)
            self.assertEqual(len(report["errors"]), 1)

            history = [file_path]
            removed = delete_last_capture(
                history, root, "participant_01", "session1"
            )
            self.assertEqual(removed, file_path)
            self.assertFalse(file_path.exists())

    def test_metrics_exports_and_param_resolution(self) -> None:
        y_true = np.array(["fist", "open_hand", "fist", "thumbs_up"])
        y_pred = np.array(["fist", "open_hand", "open_hand", "thumbs_up"])
        metrics = compute_metrics(y_true, y_pred)
        self.assertAlmostEqual(metrics["accuracy"], 0.75)

        rows = [
            {
                "modele": m,
                "representation": "pixels" if m in ("M1", "M2") else "hog",
                "classificateur": "KNN" if m in ("M1", "M3") else "SVC",
                "accuracy": 0.5 + 0.1 * i,
                "precision_macro": 0.5 + 0.1 * i,
                "recall_macro": 0.5 + 0.1 * i,
                "f1_macro": 0.5 + 0.1 * i,
                "temps_moyen_ms": 1.0 + i,
            }
            for i, m in enumerate(("M1", "M2", "M3", "M4"))
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = write_comparison_csv(rows, Path(tmpdir) / "metrics.csv")
            md_path = write_comparison_markdown(rows, Path(tmpdir) / "metrics.md")
            self.assertTrue(csv_path.exists())
            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn("Analyse factorielle", md_text)
            self.assertIn("M4 - M2", md_text)

        ns = argparse.Namespace(threshold=None, gaussian=3, morph=None, min_area=None)
        resolved = resolve_preprocessing_params(
            {"preprocessing_params": {"threshold": 15, "gaussian_kernel": 5}}, ns
        )
        self.assertEqual(resolved["threshold"], 15)
        self.assertEqual(resolved["gaussian_kernel"], 3)


if __name__ == "__main__":
    unittest.main()
