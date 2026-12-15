import unittest

from app import yolo_pixel_geometry


class DetectionGeometryTests(unittest.TestCase):
    def test_uses_actual_yolo_xyxy_and_preserves_half_pixel_centre(self):
        result = yolo_pixel_geometry([10.25, 20.5, 101.75, 81.5], 640, 480)
        self.assertEqual(result["bbox_x1_px"], 10.25)
        self.assertEqual(result["bbox_y1_px"], 20.5)
        self.assertEqual(result["bbox_x2_px"], 101.75)
        self.assertEqual(result["bbox_y2_px"], 81.5)
        self.assertEqual(result["center_x_px"], 56.0)
        self.assertEqual(result["center_y_px"], 51.0)

    def test_clamps_box_to_source_frame(self):
        result = yolo_pixel_geometry([-5, -2, 700, 500], 640, 480)
        self.assertEqual(result["bbox_x1_px"], 0.0)
        self.assertEqual(result["bbox_y1_px"], 0.0)
        self.assertEqual(result["bbox_x2_px"], 640.0)
        self.assertEqual(result["bbox_y2_px"], 480.0)


if __name__ == "__main__":
    unittest.main()
