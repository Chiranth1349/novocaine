import csv
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from analytics_service import AnalyticsError, AnalyticsService
from detection_store import FIELDS


class AnalyticsServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); root=Path(self.temp.name)
        self.csv_path=root/"detections.csv"; self.model_dir=root/"models"
        start=datetime(2026,1,1,tzinfo=timezone.utc)
        with self.csv_path.open("w",newline="",encoding="utf-8") as handle:
            writer=csv.DictWriter(handle,fieldnames=FIELDS);writer.writeheader()
            for index in range(30):
                writer.writerow({"timestamp":(start+timedelta(seconds=index*10)).isoformat(),"detection_id":str(index),"object_class":"drone","confidence":60+index,"tracking_id":"","x":index/10,"y":index/20,"relative_inverse_depth":2+index/30,"depth_reliability":.7+index/200,"fps":20+index/5,"session_id":"session-a" if index<15 else "session-b"})
        self.service=AnalyticsService(self.csv_path,self.model_dir)

    def tearDown(self): self.temp.cleanup()

    def test_summary_uses_real_csv_values(self):
        summary=self.service.summary()
        self.assertEqual(summary["total"],30)
        self.assertEqual(summary["class_distribution"],{"drone":30})
        self.assertAlmostEqual(summary["statistics"]["confidence"]["mean"],74.5)
        self.assertEqual(len(summary["correlation"]["columns"]),6)

    def test_regression_trains_and_saves_artifact(self):
        result=self.service.train({"task":"regression","features":["fps","x"],"target":"confidence","algorithm":"linear_regression","random_state":7})
        self.assertIn("r2",result["metrics"])
        self.assertTrue((self.model_dir/result["artifact"]).exists())
        self.assertEqual(self.service.experiments()[0]["random_state"],7)

    def test_classification_rejects_single_real_class(self):
        with self.assertRaisesRegex(AnalyticsError,"two observed object classes"):
            self.service.train({"task":"classification","features":["fps"],"target":"object_class","algorithm":"random_forest"})

    def test_clustering_and_advanced_analysis(self):
        clustered=self.service.cluster({"features":["confidence","fps"],"clusters":3,"method":"kmeans"})
        self.assertEqual(len(clustered["points"]),30)
        self.assertEqual(sum(item["count"] for item in clustered["statistics"]),30)
        advanced=self.service.advanced()
        self.assertIsNotNone(advanced["pca"])
        self.assertTrue(advanced["tests"][0]["valid"])


if __name__ == "__main__": unittest.main()
