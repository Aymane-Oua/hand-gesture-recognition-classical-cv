"""Tests de l'application sans webcam réelle ni apprentissage."""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import cv2
import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app
import config
import preprocessing


def make_bundle(name: str = "M3") -> dict:
    """Construit un état factice suffisant pour valider, sans appel à fit."""
    kind = "pixels" if name in ("M1", "M2") else "hog"
    dimension = 4096 if kind == "pixels" else 1764
    model = (
        KNeighborsClassifier(n_neighbors=5)
        if name in ("M1", "M3")
        else SVC(kernel="rbf", C=10, gamma="scale", random_state=42)
    )
    model.classes_ = np.array(sorted(config.GESTURES))
    model.n_features_in_ = dimension
    return {
        "model_name": name,
        "model": model,
        "feature_type": kind,
        "feature_dimension": dimension,
        "preprocessing_params": config.DEFAULT_PREPROCESSING_CONFIG.to_dict(),
        "hog_params": dict(config.HOG_PARAMS),
        "gestures": list(config.GESTURES),
        "classes": model.classes_.tolist(),
        "commands": dict(config.COMMANDS),
    }


class TestModelValidation(unittest.TestCase):
    """Contrôle les bundles avant toute ouverture de webcam."""

    def test_default_is_m3(self):
        with patch.object(sys, "argv", ["app.py"]):
            args = app.parse_args()
        self.assertEqual(Path(args.model), Path("models/M3.joblib"))

    def test_four_configurations_without_fit_or_predict(self):
        for name in ("M1", "M2", "M3", "M4"):
            with self.subTest(name=name):
                bundle = make_bundle(name)
                with patch.object(bundle["model"], "fit") as fit:
                    with patch.object(bundle["model"], "predict") as predict:
                        app.validate_model_bundle(bundle)
                fit.assert_not_called()
                predict.assert_not_called()

    def test_missing_and_corrupted_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.joblib"
            with self.assertRaisesRegex(FileNotFoundError, "--model"):
                app.load_model_bundle(path)
            path.write_bytes(b"not a joblib")
            with self.assertRaisesRegex(ValueError, "illisible"):
                app.load_model_bundle(path)

    def test_missing_fields(self):
        for key in ("model", "feature_type", "hog_params", "commands",
                    "gestures", "preprocessing_params"):
            with self.subTest(key=key):
                bundle = make_bundle()
                del bundle[key]
                with self.assertRaisesRegex(ValueError, "manquants"):
                    app.validate_model_bundle(bundle)

    def test_unfitted_and_unsupported_model(self):
        for model in (KNeighborsClassifier(), object()):
            bundle = make_bundle()
            bundle["model"] = model
            with self.assertRaises(ValueError):
                app.validate_model_bundle(bundle)

    def test_feature_type_dimension_and_model_name(self):
        for key, value in (("feature_type", "unknown"),
                           ("feature_dimension", 4096),
                           ("model_name", "M1")):
            bundle = make_bundle()
            bundle[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                app.validate_model_bundle(bundle)
        bundle = make_bundle()
        bundle["model"].n_features_in_ = 4096
        with self.assertRaisesRegex(ValueError, "Dimension"):
            app.validate_model_bundle(bundle)

    def test_labels_order_and_commands(self):
        reverse_order = list(reversed(sorted(config.GESTURES)))
        for key, value in (("classes", reverse_order),
                           ("gestures", ["fist"]),
                           ("commands", {"fist": "Unknown"})):
            bundle = make_bundle()
            bundle[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                app.validate_model_bundle(bundle)
        bundle = make_bundle()
        bundle["model"].classes_ = np.array(["unknown"])
        with self.assertRaisesRegex(ValueError, "Classes"):
            app.validate_model_bundle(bundle)

    def test_hog_and_preprocessing_drift(self):
        for key, field, value in (("hog_params", "orientations", 8),
                                  ("preprocessing_params", "threshold", 15)):
            bundle = make_bundle()
            bundle[key][field] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                app.validate_model_bundle(bundle)

    def test_hyperparameters_and_feature_metadata(self):
        bundle = make_bundle()
        bundle["model"].n_neighbors = 3
        with self.assertRaisesRegex(ValueError, "KNN"):
            app.validate_model_bundle(bundle)
        bundle = make_bundle("M4")
        bundle["model"].C = 1
        with self.assertRaisesRegex(ValueError, "SVM"):
            app.validate_model_bundle(bundle)
        bundle = make_bundle()
        bundle["feature_params"] = {"orientations": 1}
        with self.assertRaisesRegex(ValueError, "features"):
            app.validate_model_bundle(bundle)

    def test_bad_cli_parameters(self):
        for key, value in (("gaussian", 2), ("morph", 0),
                           ("threshold", 256), ("min_area", float("nan"))):
            args = argparse.Namespace(threshold=None, gaussian=None,
                                      morph=None, min_area=None)
            setattr(args, key, value)
            with self.subTest(key=key), self.assertRaises(ValueError):
                app.resolve_preprocessing_params(make_bundle(), args)


class TestWebcamLoop(unittest.TestCase):
    """Simule les lectures, le clavier et les fenêtres OpenCV."""

    def run_loop(self, reads, keys, *, present=False, save_error=False):
        """Exécute une boucle bornée avec un modèle et une caméra factices."""
        camera = MagicMock()
        camera.read.side_effect = reads
        bundle = make_bundle()
        bundle["model"].predict = MagicMock(
            return_value=np.array(["two_fingers"])
        )
        bundle["model"].fit = MagicMock(
            side_effect=AssertionError("fit interdit")
        )
        args = argparse.Namespace(model="models/M3.joblib", camera=0,
                                  results="results", threshold=None,
                                  gaussian=None, morph=None, min_area=None)
        silhouette = np.zeros((64, 64), np.uint8)
        silhouette[8:58, 20:45] = 255
        result = preprocessing.SegmentationResult(
            present=present, difference=np.zeros((300, 300), np.uint8),
            mask_raw=np.zeros((300, 300), np.uint8),
            mask_clean=np.zeros((300, 300), np.uint8),
            silhouette=silhouette if present else None,
        )
        slideshow = app.Slideshow()
        log = io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(patch("app.parse_args", return_value=args))
            loader = stack.enter_context(patch(
                "app.load_model_bundle", return_value=bundle
            ))
            stack.enter_context(patch("app.open_camera", return_value=camera))
            stack.enter_context(patch(
                "cv2.VideoCapture", side_effect=AssertionError
            ))
            stack.enter_context(patch("cv2.imshow"))
            stack.enter_context(patch(
                "cv2.imwrite", side_effect=AssertionError
            ))
            waiter = stack.enter_context(patch(
                "cv2.waitKey", side_effect=keys
            ))
            destroy = stack.enter_context(patch("cv2.destroyAllWindows"))
            stack.enter_context(patch("app.MAX_READ_FAILURES", 3))
            segment = stack.enter_context(patch(
                "app.segment_hand", return_value=result
            ))
            stack.enter_context(patch("app.Slideshow", return_value=slideshow))
            saver = stack.enter_context(patch(
                "app.save_processing_snapshot",
                side_effect=OSError("disk full") if save_error else None,
                return_value=Path("results/mock.png"),
            ))
            with contextlib.redirect_stdout(log):
                app.main()
        bundle["model"].fit.assert_not_called()
        return SimpleNamespace(camera=camera, bundle=bundle, waiter=waiter,
                               destroy=destroy, segment=segment, saver=saver,
                               slideshow=slideshow, log=log.getvalue(),
                               loader=loader)

    @staticmethod
    def frame(width=640, height=480):
        """Crée une trame uniforme temporaire, jamais ajoutée au dataset."""
        return np.full((height, width, 3), 40, np.uint8)

    def test_b_s_q_and_no_hand(self):
        run = self.run_loop([(True, self.frame())] * 3,
                            [ord("b"), ord("s"), ord("q")])
        self.assertEqual(run.segment.call_count, 2)
        run.bundle["model"].predict.assert_not_called()
        run.saver.assert_called_once()
        run.camera.release.assert_called_once()
        run.destroy.assert_called_once()
        run.loader.assert_called_once_with("models/M3.joblib")

    def test_q_during_failed_read(self):
        run = self.run_loop([(False, None)], [ord("q")])
        self.assertEqual(run.camera.read.call_count, 1)
        run.waiter.assert_called_once_with(app.READ_RETRY_DELAY_MS)
        run.camera.release.assert_called_once()
        run.destroy.assert_called_once()

    def test_failure_limit_and_invalid_frames(self):
        for invalid in (None, np.zeros((0, 0, 3), np.uint8),
                        np.zeros((10, 10), np.uint8),
                        np.zeros((10, 10, 3), np.float32)):
            with self.subTest(shape=getattr(invalid, "shape", None)):
                run = self.run_loop([(True, invalid)] * 3, [-1] * 3)
                self.assertEqual(run.camera.read.call_count, 3)
                self.assertIn("Trop d'échecs", run.log)
                run.bundle["model"].predict.assert_not_called()

    def test_read_exception_then_recovery(self):
        run = self.run_loop([cv2.error("camera"), (True, self.frame())],
                            [-1, ord("q")])
        self.assertEqual(run.camera.read.call_count, 2)
        run.camera.release.assert_called_once()

    def test_failure_counter_resets_after_valid_frame(self):
        run = self.run_loop([(False, None), (True, self.frame()),
                            (False, None), (False, None),
                            (True, self.frame())], [-1] * 4 + [ord("q")])
        self.assertEqual(run.camera.read.call_count, 5)
        self.assertNotIn("Trop d'échecs", run.log)

    def test_actual_resolution_and_change_require_calibration(self):
        run = self.run_loop([(True, self.frame()),
                            (True, self.frame(320, 240))],
                            [ord("b"), ord("q")])
        self.assertIn("640x480", run.log)
        self.assertIn("320x240", run.log)
        self.assertIn("recalibrez", run.log)
        self.assertIn("ROI réduite", run.log)
        run.segment.assert_not_called()

    def test_gesture_stabilization_still_triggers_once(self):
        run = self.run_loop([(True, self.frame())] * 7,
                            [ord("b")] + [-1] * 5 + [ord("q")],
                            present=True)
        self.assertEqual(run.bundle["model"].predict.call_count, 6)
        self.assertEqual(run.slideshow.index, 1)

    def test_save_error_does_not_stop_camera(self):
        run = self.run_loop([(True, self.frame())] * 2,
                            [ord("s"), ord("q")], save_error=True)
        self.assertEqual(run.camera.read.call_count, 2)
        self.assertIn("Capture non enregistrée", run.log)
        run.camera.release.assert_called_once()

    def test_invalid_model_stops_before_webcam(self):
        with patch("app.load_model_bundle", side_effect=ValueError("bad")):
            with patch("app.open_camera") as camera:
                with patch.object(sys, "argv", ["app.py"]):
                    with self.assertRaisesRegex(SystemExit, "bad"):
                        app.main()
        camera.assert_not_called()

    def test_keyboard_interrupt_releases_camera(self):
        run = self.run_loop([KeyboardInterrupt()], [])
        run.camera.release.assert_called_once()
        run.destroy.assert_called_once()

    def test_open_failure_closes_windows(self):
        with ExitStack() as stack:
            stack.enter_context(patch(
                "app.load_model_bundle", return_value=make_bundle()
            ))
            stack.enter_context(patch(
                "app.open_camera", side_effect=RuntimeError("no camera")
            ))
            stack.enter_context(patch.object(sys, "argv", ["app.py"]))
            destroy = stack.enter_context(patch("cv2.destroyAllWindows"))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            with self.assertRaisesRegex(RuntimeError, "no camera"):
                app.main()
        destroy.assert_called_once()


class TestCameraAndFps(unittest.TestCase):
    """Vérifie la libération à l'ouverture et les calculs de débit."""

    def test_camera_open_and_settings_failures_release(self):
        for opened, setter_error in ((False, None), (True, cv2.error("set"))):
            camera = MagicMock()
            camera.isOpened.return_value = opened
            camera.set.side_effect = setter_error
            with patch("preprocessing.cv2.VideoCapture", return_value=camera):
                with self.assertRaises((RuntimeError, cv2.error)):
                    preprocessing.open_camera()
            camera.release.assert_called_once()

    def test_camera_requests_official_resolution(self):
        camera = MagicMock()
        camera.isOpened.return_value = True
        with patch("preprocessing.cv2.VideoCapture", return_value=camera):
            self.assertIs(preprocessing.open_camera(), camera)
        self.assertEqual(camera.set.call_args_list[0].args,
                         (cv2.CAP_PROP_FRAME_WIDTH, 640))
        self.assertEqual(camera.set.call_args_list[1].args,
                         (cv2.CAP_PROP_FRAME_HEIGHT, 480))

    def test_fps_uses_total_frames_over_elapsed_time(self):
        with patch("app.time.perf_counter", return_value=0.0):
            rate = app.FrameRateMeter()
        self.assertEqual(rate.update(1.0), 0.0)
        self.assertAlmostEqual(rate.update(2.0), 1.0)
        self.assertAlmostEqual(rate.average(4.0), 0.5)
        self.assertEqual(rate.average(0.0), 0.0)
        self.assertTrue(np.isfinite(rate.update(2.0)))


class TestSnapshots(unittest.TestCase):
    """Les captures temporaires n'écrasent jamais un fichier préexistant."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.image = np.full((12, 12, 3), 100, np.uint8)

    def test_multiple_captures_same_second_are_readable_and_unique(self):
        with patch("app.time.strftime", return_value="FIXED"):
            first = app.save_processing_snapshot(
                self.image, self.image, "open_hand", self.root
            )
            second = app.save_processing_snapshot(
                self.image, self.image, "open_hand", self.root
            )
        self.assertNotEqual(first, second)
        self.assertEqual(len(list(self.root.glob("*.png"))), 4)
        for path in self.root.glob("*.png"):
            np.testing.assert_array_equal(cv2.imread(str(path)), self.image)

    def test_existing_pair_member_is_preserved_on_collision(self):
        old = self.root / "flux_open_hand_FIXED_a.png"
        old.write_bytes(b"original")
        with patch("app.time.strftime", return_value="FIXED"):
            tokens = [SimpleNamespace(hex="a"), SimpleNamespace(hex="b")]
            with patch("app.uuid.uuid4", side_effect=tokens):
                path = app.save_processing_snapshot(
                    self.image, self.image, "open_hand", self.root
                )
        self.assertEqual(old.read_bytes(), b"original")
        self.assertTrue(path.name.endswith("_b.png"))
        partial = self.root / "capture_open_hand_FIXED_a.png"
        self.assertFalse(partial.exists())

    def test_partial_pair_failure_removes_only_new_files(self):
        old = self.root / "existing.png"
        old.write_bytes(b"original")
        original_open = Path.open

        def fail_flux(path, *args, **kwargs):
            if path.name.startswith("flux_"):
                raise OSError("disk full")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", new=fail_flux):
            with self.assertRaisesRegex(OSError, "disk full"):
                app.save_processing_snapshot(
                    self.image, self.image, "fist", self.root
                )
        self.assertEqual(list(self.root.iterdir()), [old])
        self.assertEqual(old.read_bytes(), b"original")

    def test_encoding_failure_creates_nothing(self):
        with patch("app.cv2.imencode", return_value=(False, None)):
            with self.assertRaisesRegex(OSError, "encoder"):
                app.save_processing_snapshot(
                    self.image, self.image, "fist", self.root
                )
        self.assertEqual(list(self.root.iterdir()), [])

    def test_repeated_collisions_are_bounded_and_preserve_existing(self):
        old = self.root / "capture_fist_FIXED_a.png"
        old.write_bytes(b"original")
        with patch("app.time.strftime", return_value="FIXED"):
            with patch(
                "app.uuid.uuid4", return_value=SimpleNamespace(hex="a")
            ):
                with self.assertRaisesRegex(OSError, "noms"):
                    app.save_processing_snapshot(
                        self.image, self.image, "fist", self.root
                    )
        self.assertEqual(list(self.root.iterdir()), [old])
        self.assertEqual(old.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
