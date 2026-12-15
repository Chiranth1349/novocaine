import unittest

import numpy as np
import torch

from depth_estimation import DepthEstimationError, MidasDepthEstimator, estimate_object_depth


class ConstantModel(torch.nn.Module):
    def forward(self, batch):
        return torch.full((batch.shape[0], 2, 3), 4.0, device=batch.device)


class FailingModel(torch.nn.Module):
    def forward(self, batch):
        raise RuntimeError("test failure")


def transform(image):
    assert image.shape[2] == 3
    return torch.zeros((1, 3, 4, 4), dtype=torch.float32)


class MidasDepthEstimatorTests(unittest.TestCase):
    def test_preprocessing_receives_rgb_image(self):
        observed = {}

        def capture_transform(image):
            observed["pixel"] = image[0, 0].tolist()
            return torch.zeros((1, 3, 4, 4), dtype=torch.float32)

        estimator = MidasDepthEstimator(
            ConstantModel(), capture_transform, torch.device("cpu")
        )
        frame = np.array([[[10, 20, 30]]], dtype=np.uint8)  # BGR
        estimator.infer(frame)
        self.assertEqual(observed["pixel"], [30, 20, 10])

    def test_missing_model_is_rejected(self):
        with self.assertRaises(DepthEstimationError):
            MidasDepthEstimator(None, transform, torch.device("cpu"))

    def test_inference_resizes_output_to_source_frame(self):
        estimator = MidasDepthEstimator(ConstantModel(), transform, torch.device("cpu"))
        result = estimator.infer(np.zeros((8, 12, 3), dtype=np.uint8))
        self.assertEqual(result.shape, (8, 12))
        self.assertEqual(result.dtype, np.float32)
        np.testing.assert_allclose(result, 4.0)

    def test_invalid_frame_is_rejected(self):
        estimator = MidasDepthEstimator(ConstantModel(), transform, torch.device("cpu"))
        with self.assertRaises(DepthEstimationError):
            estimator.infer(np.zeros((8, 12), dtype=np.uint8))

    def test_inference_errors_are_wrapped(self):
        estimator = MidasDepthEstimator(FailingModel(), transform, torch.device("cpu"))
        with self.assertRaisesRegex(DepthEstimationError, "MiDaS inference failed"):
            estimator.infer(np.zeros((8, 12, 3), dtype=np.uint8))


class ObjectDepthTests(unittest.TestCase):
    def test_uses_median_of_detection_region(self):
        depth = np.full((10, 10), 5.0, dtype=np.float32)
        depth[5, 5] = 500.0
        result = estimate_object_depth(depth, (2, 2, 8, 8), inset_fraction=0)
        self.assertEqual(result.relative_inverse_depth, 5.0)
        self.assertGreater(result.reliability, 0.9)

    def test_box_is_clipped_and_aligned_to_map(self):
        depth = np.arange(1, 17, dtype=np.float32).reshape(4, 4)
        result = estimate_object_depth(depth, (-5, -5, 2, 2), inset_fraction=0)
        self.assertEqual(result.relative_inverse_depth, 3.5)

    def test_invalid_values_are_excluded(self):
        depth = np.array([[np.nan, np.inf], [0.0, 7.0]], dtype=np.float32)
        result = estimate_object_depth(depth, (0, 0, 2, 2), inset_fraction=0)
        self.assertEqual(result.relative_inverse_depth, 7.0)
        self.assertEqual(result.valid_pixel_ratio, 0.25)

    def test_invalid_box_returns_unavailable_depth(self):
        result = estimate_object_depth(np.ones((4, 4), dtype=np.float32), (2, 2, 2, 3))
        self.assertIsNone(result.relative_inverse_depth)
        self.assertEqual(result.reliability, 0.0)


if __name__ == "__main__":
    unittest.main()
