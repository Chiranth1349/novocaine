"""Thread-safe, append-only CSV persistence for detection events."""

import csv
import math
import os
import queue
import threading
import time
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


FIELDS = [
    "timestamp", "detection_id", "object_class", "class_name", "confidence", "tracking_id",
    "x", "y", "center_x_px", "center_y_px", "x1_px", "y1_px", "x2_px", "y2_px", "bbox_x1_px", "bbox_y1_px",
    "bbox_x2_px", "bbox_y2_px", "frame_width_px", "frame_height_px",
    "coordinate_units", "coordinate_origin", "relative_inverse_depth", "depth_reliability", "fps", "session_id",
]


def _safe_number(value: Any) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


class DetectionStore:
    def __init__(self, path: str | Path, dedup_seconds: float = 0.75) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.session_id = uuid.uuid4().hex[:12]
        self.dedup_seconds = dedup_seconds
        self._queue: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=2048)
        self._write_lock = threading.Lock()
        self._recent: dict[tuple[Any, ...], float] = {}
        self.fields = list(FIELDS)
        self._ensure_file()
        self._writer = threading.Thread(target=self._writer_loop, daemon=True, name="detection-csv-writer")
        self._writer.start()

    def _ensure_file(self) -> None:
        with self._write_lock:
            if not self.path.exists() or self.path.stat().st_size == 0:
                with self.path.open("w", newline="", encoding="utf-8") as handle:
                    csv.DictWriter(handle, fieldnames=FIELDS).writeheader()
                return
            with self.path.open("r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
                existing_fields = reader.fieldnames or []
            self.fields = list(dict.fromkeys([*existing_fields, *FIELDS]))
            if existing_fields != self.fields:
                temporary_path = None
                try:
                    with tempfile.NamedTemporaryFile("w", newline="", encoding="utf-8", dir=self.path.parent, prefix="detections-migration-", suffix=".csv", delete=False) as handle:
                        temporary_path = Path(handle.name)
                        writer = csv.DictWriter(handle, fieldnames=self.fields)
                        writer.writeheader()
                        writer.writerows(rows)
                        handle.flush()
                        os.fsync(handle.fileno())
                    os.replace(temporary_path, self.path)
                finally:
                    if temporary_path is not None and temporary_path.exists():
                        temporary_path.unlink()

    def enqueue(self, detection: dict[str, Any], fps: float) -> dict[str, Any] | None:
        now = time.monotonic()
        tracking_id = detection.get("tracking_id")
        key = (
            detection.get("label", "unknown"),
            tracking_id,
            round(_safe_number(detection.get("x")) or 0, 1),
            round(_safe_number(detection.get("y")) or 0, 1),
        )
        last_seen = self._recent.get(key, 0)
        if now - last_seen < self.dedup_seconds:
            return None
        self._recent[key] = now
        if len(self._recent) > 1000:
            cutoff = now - max(5.0, self.dedup_seconds * 4)
            self._recent = {item: seen for item, seen in self._recent.items() if seen >= cutoff}

        record = {
            "timestamp": detection.get("timestamp") or datetime.now(timezone.utc).isoformat(),
            "detection_id": detection.get("detection_id") or uuid.uuid4().hex,
            "object_class": str(detection.get("label") or "unknown"),
            "class_name": str(detection.get("class_name") or detection.get("label") or "unknown"),
            "confidence": _safe_number(detection.get("confidence")),
            "tracking_id": "" if tracking_id is None else str(tracking_id),
            "x": _safe_number(detection.get("x")),
            "y": _safe_number(detection.get("y")),
            "center_x_px": _safe_number(detection.get("center_x_px")),
            "center_y_px": _safe_number(detection.get("center_y_px")),
            "x1_px": _safe_number(detection.get("x1_px", detection.get("bbox_x1_px"))),
            "y1_px": _safe_number(detection.get("y1_px", detection.get("bbox_y1_px"))),
            "x2_px": _safe_number(detection.get("x2_px", detection.get("bbox_x2_px"))),
            "y2_px": _safe_number(detection.get("y2_px", detection.get("bbox_y2_px"))),
            "bbox_x1_px": _safe_number(detection.get("bbox_x1_px")),
            "bbox_y1_px": _safe_number(detection.get("bbox_y1_px")),
            "bbox_x2_px": _safe_number(detection.get("bbox_x2_px")),
            "bbox_y2_px": _safe_number(detection.get("bbox_y2_px")),
            "frame_width_px": _safe_number(detection.get("frame_width_px")),
            "frame_height_px": _safe_number(detection.get("frame_height_px")),
            "coordinate_units": detection.get("coordinate_units") or "pixels",
            "coordinate_origin": detection.get("coordinate_origin") or "top-left",
            "relative_inverse_depth": _safe_number(detection.get("relative_inverse_depth")),
            "depth_reliability": _safe_number(detection.get("depth_reliability")),
            "fps": _safe_number(fps),
            "session_id": self.session_id,
        }
        try:
            self._queue.put_nowait(record)
        except queue.Full:
            return None
        return record

    def _writer_loop(self) -> None:
        while True:
            record = self._queue.get()
            try:
                if record is None:
                    return
                with self._write_lock, self.path.open("a", newline="", encoding="utf-8") as handle:
                    csv.DictWriter(handle, fieldnames=self.fields).writerow(record)
            finally:
                self._queue.task_done()

    def flush(self) -> None:
        self._queue.join()

    def read(self, limit: int = 200, offset: int = 0) -> tuple[list[dict[str, Any]], int]:
        self.flush()
        with self._write_lock, self.path.open("r", newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        total = len(rows)
        start = max(0, total - max(0, offset) - max(1, limit))
        end = max(0, total - max(0, offset))
        return list(reversed(rows[start:end])), total

    def close(self) -> None:
        self._queue.put(None)
        self._queue.join()
        self._writer.join(timeout=2)
