"""Tests du diagnostic visuel sans webcam, fenêtre réelle ou entraînement."""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app
import config
import preprocessing as pp
import segmentation_diagnostics as diagnostics


def scene():
    """Produit une cible et un distracteur géométriques en mémoire."""
    background_roi = np.full((300, 300, 3), 40, np.uint8)
    roi = background_roi.copy()
    roi[30:110, 100:160] = 220
    roi[200:290, 20:280] = 220
    background = pp.capture_background(background_roi)
    return roi, background, pp.segment_hand(roi, background)


class TestDiagnosticMeasurements(unittest.TestCase):
    """Compare les observations aux tableaux réellement segmentés."""

    def test_opening_and_all_contours_match_pipeline(self):
        roi, background, result = scene()
        observation = diagnostics.observe_segmentation(roi, background, result)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        expected = cv2.morphologyEx(result.mask_raw, cv2.MORPH_OPEN, kernel)
        np.testing.assert_array_equal(observation.opening, expected)
        self.assertIs(observation.result, result)
        for stage, mask in (("brut", result.mask_raw), ("opening", expected),
                            ("closing", result.mask_clean)):
            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            measured = observation.contours[stage]
            self.assertEqual(len(measured), len(contours))
            self.assertEqual(sorted(item.area for item in measured),
                             sorted(cv2.contourArea(c) for c in contours))
        selected = [c for c in observation.rows if c.selected]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0].stage, "closing")
        self.assertEqual(selected[0].bbox, result.bbox)
        self.assertEqual(selected[0].area, result.area)

    def test_observation_and_rendering_do_not_mutate_any_input(self):
        roi, background, result = scene()
        arrays = [roi, background, result.difference, result.mask_raw,
                  result.mask_clean, result.contour, result.silhouette]
        copies = [array.copy() for array in arrays]
        observation = diagnostics.observe_segmentation(roi, background, result)
        grid = diagnostics.render_diagnostic_grid(observation)
        table = diagnostics.render_contour_table(observation)
        for actual, expected in zip(arrays, copies):
            np.testing.assert_array_equal(actual, expected)
        self.assertEqual(grid.shape, (800, 600, 3))
        self.assertEqual(grid.dtype, np.uint8)
        self.assertEqual(table.shape[1], 900)

    def test_no_calibration_does_not_recompute_morphology(self):
        roi, _, _ = scene()
        with patch("segmentation_diagnostics.cv2.morphologyEx") as morph:
            observation = diagnostics.observe_segmentation(roi, None, None)
        morph.assert_not_called()
        self.assertIn("NON CALIBRE", observation.status)
        self.assertIsNone(observation.opening)
        self.assertEqual(observation.rows, [])
        self.assertEqual(observation.pages, 1)
        self.assertEqual(observation.masks["brut"]["white"], None)
        diagnostics.render_diagnostic_grid(observation)

    def test_calibrated_empty_scene_has_zero_masks_and_no_contour(self):
        roi = np.full((300, 300, 3), 40, np.uint8)
        background = pp.capture_background(roi)
        result = pp.segment_hand(roi, background)
        observation = diagnostics.observe_segmentation(roi, background, result)
        self.assertIn("aucun contour", observation.status)
        for measured in observation.masks.values():
            self.assertEqual(measured, {"white": 0, "values": [0]})
        self.assertFalse(result.present)

    def test_area_rejection_still_exposes_candidate_bbox(self):
        roi = np.full((300, 300, 3), 40, np.uint8)
        background = pp.capture_background(roi)
        roi[50:90, 100:140] = 220
        result = pp.segment_hand(roi, background)
        observation = diagnostics.observe_segmentation(roi, background, result)
        self.assertFalse(result.present)
        self.assertIsNone(result.bbox)
        self.assertIn("aire", observation.status)
        selected = [c for c in observation.rows if c.selected]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0].bbox, cv2.boundingRect(result.contour))
        self.assertLess(selected[0].area, observation.min_area)

    def test_unavailable_frame_cannot_display_stale_masks(self):
        roi, background, result = scene()
        observation = diagnostics.observe_segmentation(
            roi, background, result, frame_available=False
        )
        self.assertIsNone(observation.roi)
        self.assertIsNone(observation.result)
        self.assertEqual(observation.rows, [])
        self.assertIn("INDISPONIBLE", observation.status)
        self.assertIs(observation.background, background)
        diagnostics.render_diagnostic_grid(observation)

    def test_binary_counts_use_original_arrays(self):
        roi, background, result = scene()
        observation = diagnostics.observe_segmentation(roi, background, result)
        for stage, mask in (("brut", result.mask_raw),
                            ("opening", observation.opening),
                            ("closing", result.mask_clean)):
            self.assertEqual(observation.masks[stage]["values"], [0, 255])
            self.assertEqual(observation.masks[stage]["white"],
                             int(np.count_nonzero(mask == 255)))

    def test_pagination_exposes_every_contour_without_truncation(self):
        roi = np.full((300, 300, 3), 40, np.uint8)
        background = pp.capture_background(roi)
        for y in range(20, 220, 40):
            for x in range(20, 260, 40):
                roi[y:y + 12, x:x + 12] = 220
        observation = diagnostics.observe_segmentation(
            roi, background, pp.segment_hand(roi, background)
        )
        self.assertGreater(observation.pages, 1)
        text_rows = []
        with patch("segmentation_diagnostics.cv2.putText") as draw:
            for page in range(observation.pages):
                diagnostics.render_contour_table(observation, page)
            text_rows = [call.args[1] for call in draw.call_args_list
                         if "aire=" in call.args[1]]
        self.assertEqual(len(text_rows), len(observation.rows))
        for item in observation.rows:
            marker = f"{item.stage} #{item.number} aire={item.area:.1f}"
            self.assertEqual(sum(marker in row for row in text_rows), 1)


class TestDiagnosticController(unittest.TestCase):
    """Contrôle activation, pagination, fermetures et coût du mode normal."""

    def test_disabled_mode_has_no_measurement_or_window_cost(self):
        controller = diagnostics.SegmentationDiagnostic()
        with patch("segmentation_diagnostics.observe_segmentation") as observe:
            with patch("cv2.namedWindow") as window:
                controller.show(None, None, None, {})
        observe.assert_not_called()
        window.assert_not_called()
        self.assertFalse(controller.enabled)

    def test_toggle_render_and_close_without_restarting(self):
        controller = diagnostics.SegmentationDiagnostic()
        roi, background, result = scene()
        with ExitStack() as stack:
            stack.enter_context(patch("cv2.namedWindow"))
            stack.enter_context(patch("cv2.resizeWindow"))
            show = stack.enter_context(patch("cv2.imshow"))
            close = stack.enter_context(patch("cv2.destroyWindow"))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for _ in range(2):
                controller.handle_key(ord("d"))
                controller.show(roi, background, result,
                                config.DEFAULT_PREPROCESSING_CONFIG.to_dict())
                self.assertTrue(controller.opened)
                controller.handle_key(ord("d"))
                self.assertFalse(controller.enabled)
                self.assertIsNone(controller.last_observation)
        self.assertEqual(show.call_count, 4)
        self.assertEqual(close.call_count, 4)

    def test_page_keys_and_other_keys_do_not_toggle(self):
        controller = diagnostics.SegmentationDiagnostic()
        controller.enabled = True
        controller.pages = 3
        controller.handle_key(ord("]"))
        self.assertEqual(controller.page, 1)
        controller.handle_key(ord("["))
        self.assertEqual(controller.page, 0)
        controller.handle_key(ord("["))
        self.assertEqual(controller.page, 2)
        for key in (ord("b"), ord("s"), ord("q"), -1):
            controller.handle_key(key)
            self.assertTrue(controller.enabled)

    def test_windows_already_closed_are_safe(self):
        controller = diagnostics.SegmentationDiagnostic()
        controller.opened = True
        with patch("cv2.destroyWindow", side_effect=cv2.error("closed")):
            controller.close()
        self.assertFalse(controller.opened)


class TestDiagnosticInApplication(unittest.TestCase):
    """Exécute la boucle d'origine avec acquisition et GUI simulées."""

    def run_application(self, keys, reads=None):
        """Collecte les résultats du pipeline sans ouvrir un périphérique."""
        empty = np.full((480, 640, 3), 40, np.uint8)
        hand = empty.copy()
        hand[150:290, 250:350] = 220
        camera = MagicMock()
        camera.read.side_effect = reads or (
            [(True, empty)] + [(True, hand)] * (len(keys) - 1)
        )
        model = MagicMock()
        model.predict.return_value = np.array(["fist"])
        bundle = {"model": model, "feature_type": "hog",
                  "commands": dict(config.COMMANDS),
                  "preprocessing_params":
                      config.DEFAULT_PREPROCESSING_CONFIG.to_dict()}
        args = argparse.Namespace(model="models/M3.joblib", camera=0,
                                  results="results", threshold=None,
                                  gaussian=None, morph=None, min_area=None)
        outputs = []
        original_segment = pp.segment_hand

        def segment(*args, **kwargs):
            result = original_segment(*args, **kwargs)
            outputs.append(result)
            return result

        with ExitStack() as stack:
            stack.enter_context(patch("app.parse_args", return_value=args))
            stack.enter_context(patch("app.load_model_bundle",
                                      return_value=bundle))
            stack.enter_context(patch("app.open_camera", return_value=camera))
            stack.enter_context(patch("cv2.VideoCapture",
                                      side_effect=AssertionError))
            stack.enter_context(patch("cv2.namedWindow"))
            stack.enter_context(patch("cv2.resizeWindow"))
            stack.enter_context(patch("cv2.imshow"))
            stack.enter_context(patch("cv2.waitKey", side_effect=keys))
            close = stack.enter_context(patch("cv2.destroyWindow"))
            stack.enter_context(patch("cv2.destroyAllWindows"))
            segment_spy = stack.enter_context(patch("app.segment_hand",
                                                    side_effect=segment))
            observe = stack.enter_context(patch(
                "segmentation_diagnostics.observe_segmentation",
                wraps=diagnostics.observe_segmentation,
            ))
            saver = stack.enter_context(patch("app.save_processing_snapshot",
                                              return_value=Path("mock.png")))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            app.main()
        model.fit.assert_not_called()
        return {"results": outputs, "model": model, "observe": observe,
                "segment": segment_spy, "camera": camera,
                "close": close, "saver": saver}

    def test_off_mode_has_no_extra_diagnostic_calls(self):
        run = self.run_application([ord("b"), -1, ord("q")])
        run["observe"].assert_not_called()
        self.assertEqual(run["segment"].call_count, 2)

    def test_toggle_preserves_segmentation_and_predictions(self):
        off = self.run_application([ord("b"), -1, -1, -1, ord("q")])
        on = self.run_application([ord("b"), ord("d"), -1,
                                   ord("d"), ord("q")])
        self.assertEqual(off["model"].predict.call_count,
                         on["model"].predict.call_count)
        self.assertEqual(off["segment"].call_count,
                         on["segment"].call_count)
        self.assertEqual(on["observe"].call_count, 2)
        self.assertEqual(on["close"].call_count, 2)
        for left, right in zip(off["results"], on["results"]):
            self.assertEqual(left.bbox, right.bbox)
            self.assertEqual(left.area, right.area)
            self.assertEqual(left.present, right.present)
            for field in ("difference", "mask_raw", "mask_clean",
                          "contour", "silhouette"):
                np.testing.assert_array_equal(getattr(left, field),
                                              getattr(right, field))
        on["camera"].release.assert_called_once()

    def test_during_read_failure_d_can_toggle_and_q_exits(self):
        run = self.run_application([ord("d"), ord("q")],
                                   [(False, None), (False, None)])
        self.assertEqual(run["observe"].call_count, 1)
        self.assertFalse(run["observe"].call_args.kwargs["frame_available"])
        run["model"].predict.assert_not_called()
        run["camera"].release.assert_called_once()

    def test_d_before_calibration_and_s_keep_existing_behavior(self):
        run = self.run_application([ord("d"), ord("s"), ord("q")])
        run["model"].predict.assert_not_called()
        run["saver"].assert_called_once()
        self.assertEqual(run["observe"].call_count, 2)


if __name__ == "__main__":
    unittest.main()
