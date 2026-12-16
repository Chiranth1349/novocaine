import csv
import tempfile
import unittest
from pathlib import Path

from detection_store import DetectionStore


class DetectionStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "detections.csv"

    def tearDown(self):
        self.temp.cleanup()

    def test_records_survive_store_restart(self):
        store = DetectionStore(self.path, dedup_seconds=0)
        record = store.enqueue({"label":"drone","confidence":91,"x":1,"y":2,"relative_inverse_depth":4.2,"depth_reliability":.8}, 24)
        self.assertIsNotNone(record)
        store.close()
        reopened = DetectionStore(self.path, dedup_seconds=0)
        rows,total = reopened.read()
        reopened.close()
        self.assertEqual(total,1)
        self.assertEqual(rows[0]["detection_id"],record["detection_id"])
        self.assertEqual(rows[0]["relative_inverse_depth"],"4.2")

    def test_duplicate_event_is_suppressed(self):
        store = DetectionStore(self.path, dedup_seconds=10)
        detection={"label":"drone","confidence":80,"x":1.01,"y":2.01}
        self.assertIsNotNone(store.enqueue(detection,20))
        self.assertIsNone(store.enqueue(detection,20))
        store.close()
        with self.path.open(newline="",encoding="utf-8") as handle:
            self.assertEqual(len(list(csv.DictReader(handle))),1)

    def test_invalid_numbers_are_written_as_missing(self):
        store=DetectionStore(self.path,dedup_seconds=0)
        store.enqueue({"label":"drone","confidence":float("nan"),"x":"bad","y":2},30)
        store.close()
        with self.path.open(newline="",encoding="utf-8") as handle:
            row=next(csv.DictReader(handle))
        self.assertEqual(row["confidence"],"")
        self.assertEqual(row["x"],"")

    def test_yolo_pixel_coordinates_are_persisted(self):
        store = DetectionStore(self.path, dedup_seconds=0)
        store.enqueue({
            "label": "drone", "confidence": 92, "tracking_id": 7,
            "x": 150, "y": 100, "center_x_px": 150, "center_y_px": 100,
            "bbox_x1_px": 100, "bbox_y1_px": 60,
            "bbox_x2_px": 200, "bbox_y2_px": 140,
            "frame_width_px": 640, "frame_height_px": 480,
            "coordinate_units": "pixels",
        }, 30)
        store.close()
        with self.path.open(newline="", encoding="utf-8") as handle:
            row = next(csv.DictReader(handle))
        self.assertEqual(row["center_x_px"], "150.0")
        self.assertEqual(row["bbox_x2_px"], "200.0")
        self.assertEqual(row["frame_width_px"], "640.0")
        self.assertEqual(row["coordinate_units"], "pixels")

    def test_legacy_migration_preserves_unrecognized_columns_and_rows(self):
        with self.path.open("w",newline="",encoding="utf-8") as handle:
            writer=csv.DictWriter(handle,fieldnames=["timestamp","object_class","legacy_note"])
            writer.writeheader()
            writer.writerow({"timestamp":"2026-01-01T00:00:00Z","object_class":"drone","legacy_note":"retain me"})
        store=DetectionStore(self.path,dedup_seconds=0)
        store.enqueue({"label":"drone","confidence":75,"center_x_px":42},20)
        store.close()
        with self.path.open(newline="",encoding="utf-8") as handle:
            rows=list(csv.DictReader(handle))
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["legacy_note"],"retain me")
        self.assertEqual(rows[1]["center_x_px"],"42.0")


if __name__ == "__main__": unittest.main()
