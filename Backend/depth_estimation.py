"""MiDaS relative-depth inference and object-level depth sampling.

MiDaS predicts relative inverse depth: larger values generally indicate points
closer to the camera. These values are unitless and cannot be converted to
metres without a separate, scene-specific calibration or metric sensor.
"""

from dataclasses import dataclass
from typing import Any, Callable

import cv2
import numpy as np
import torch


class DepthEstimationError(RuntimeError):
    """Raised when the depth model cannot produce a valid aligned depth map."""


@dataclass(frozen=True)
class ObjectDepth:
    relative_inverse_depth: float | None
    reliability: float
    valid_pixel_ratio: float
    sample_count: int


class MidasDepthEstimator:
    """Loads MiDaS once and returns frame-aligned relative inverse-depth maps."""

    def __init__(
        self,
        model: Any,
        transform: Callable[[np.ndarray], Any],
        device: torch.device,
    ) -> None:
        if model is None or transform is None:
            raise DepthEstimationError("MiDaS model and transform are required")
        self.model = model
        self.transform = transform
        self.device = device

    @classmethod
    def load(cls, model_type: str = "MiDaS_small") -> "MidasDepthEstimator":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        try:
            model = torch.hub.load("intel-isl/MiDaS", model_type)
            transforms = torch.hub.load("intel-isl/MiDaS", "transforms")
            transform = (
                transforms.small_transform
                if model_type == "MiDaS_small"
                else transforms.dpt_transform
            )
            model.to(device)
            model.eval()
        except Exception as exc:
            raise DepthEstimationError(f"Unable to initialize {model_type}: {exc}") from exc
        return cls(model=model, transform=transform, device=device)

    def infer(self, frame_bgr: np.ndarray) -> np.ndarray:
        """Infer a float32 map resized and aligned to the original BGR frame."""
        if frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3 or frame_bgr.size == 0:
            raise DepthEstimationError("Expected a non-empty HxWx3 BGR frame")

        frame_height, frame_width = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        try:
            input_batch = self.transform(frame_rgb).to(self.device)
            with torch.inference_mode():
                prediction = self.model(input_batch)

            if isinstance(prediction, (tuple, list)):
                prediction = prediction[0]
            if prediction.ndim == 3:
                prediction = prediction.unsqueeze(1)
            elif prediction.ndim != 4 or prediction.shape[1] != 1:
                raise DepthEstimationError(
                    f"Unexpected MiDaS output shape: {tuple(prediction.shape)}"
                )

            aligned = torch.nn.functional.interpolate(
                prediction,
                size=(frame_height, frame_width),
                mode="bicubic",
                align_corners=False,
            )
            depth_map = aligned[0, 0].detach().float().cpu().numpy()
        except DepthEstimationError:
            raise
        except Exception as exc:
            raise DepthEstimationError(f"MiDaS inference failed: {exc}") from exc

        if depth_map.shape != (frame_height, frame_width):
            raise DepthEstimationError("MiDaS output is not aligned to the source frame")

        depth_map = depth_map.astype(np.float32, copy=False)
        invalid = ~np.isfinite(depth_map) | (depth_map <= 0)
        if invalid.all():
            raise DepthEstimationError("MiDaS returned no valid depth values")
        if invalid.any():
            depth_map = depth_map.copy()
            depth_map[invalid] = np.nan
        return depth_map


def estimate_object_depth(
    depth_map: np.ndarray,
    bbox: tuple[int, int, int, int],
    inset_fraction: float = 0.15,
) -> ObjectDepth:
    """Return a robust unitless depth sample from the inner detection region.

    Insetting the box reduces contamination from background pixels near the
    detector boundary. The median limits the influence of remaining outliers.
    """
    if depth_map.ndim != 2 or depth_map.size == 0:
        return ObjectDepth(None, 0.0, 0.0, 0)

    height, width = depth_map.shape
    x1, y1, x2, y2 = bbox
    x1, x2 = sorted((max(0, min(width, x1)), max(0, min(width, x2))))
    y1, y2 = sorted((max(0, min(height, y1)), max(0, min(height, y2))))
    if x2 <= x1 or y2 <= y1:
        return ObjectDepth(None, 0.0, 0.0, 0)

    inset_x = int((x2 - x1) * max(0.0, min(inset_fraction, 0.45)))
    inset_y = int((y2 - y1) * max(0.0, min(inset_fraction, 0.45)))
    inner = depth_map[y1 + inset_y : y2 - inset_y, x1 + inset_x : x2 - inset_x]
    if inner.size == 0:
        inner = depth_map[y1:y2, x1:x2]

    valid = inner[np.isfinite(inner) & (inner > 0)]
    valid_ratio = float(valid.size / inner.size) if inner.size else 0.0
    if valid.size == 0:
        return ObjectDepth(None, 0.0, valid_ratio, 0)

    median = float(np.median(valid))
    absolute_deviation = np.abs(valid - median)
    mad = float(np.median(absolute_deviation))
    relative_spread = mad / max(abs(median), np.finfo(np.float32).eps)
    consistency = max(0.0, 1.0 - min(relative_spread, 1.0))
    reliability = round(valid_ratio * consistency, 3)
    return ObjectDepth(round(median, 5), reliability, round(valid_ratio, 3), int(valid.size))
