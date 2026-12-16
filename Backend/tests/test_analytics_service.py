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
                writer.writerow({"timestamp":(start+timedelta(seconds=index*10)).isoformat(),"detection_id":str(index),"object_class":"drone","confidence":60+index,"tracking_id":"","center_x_px":index*10,"center_y_px":index*5,"relative_inverse_depth":2+index/30,"depth_reliability":.7+index/200,"fps":20+index/5,"session_id":"session-a" if index<15 else "session-b"})
        self.service=AnalyticsService(self.csv_path,self.model_dir)

    def tearDown(self): self.temp.cleanup()

    def test_summary_uses_real_csv_values(self):
        summary=self.service.summary()
        self.assertEqual(summary["total"],30)
        self.assertEqual(summary["class_distribution"],{"drone":30})
        self.assertAlmostEqual(summary["statistics"]["confidence"]["mean"],74.5)
        self.assertEqual(summary["statistics"]["confidence"]["count"],30)
        self.assertEqual(len(summary["correlation"]["columns"]),6)

    def test_regression_trains_and_saves_artifact(self):
        result=self.service.train({"task":"regression","features":["fps","center_x_px"],"target":"confidence","algorithm":"linear_regression","random_state":7})
        self.assertIn("r2",result["metrics"])
        self.assertIn("mse",result["metrics"])
        self.assertEqual(result["train_rows"]+result["test_rows"],30)
        self.assertTrue((self.model_dir/result["artifact"]).exists())
        self.assertEqual(self.service.experiments()[0]["random_state"],7)

    def test_multiple_linear_regression_requires_two_features(self):
        with self.assertRaisesRegex(AnalyticsError,"at least two features"):
            self.service.train({"task":"regression","features":["fps"],"target":"confidence","algorithm":"multiple_linear_regression"})
        result=self.service.train({"task":"regression","features":["fps","center_x_px"],"target":"confidence","algorithm":"multiple_linear_regression"})
        self.assertIn("mse",result["metrics"])

    def test_classification_rejects_single_real_class(self):
        with self.assertRaisesRegex(AnalyticsError,"two observed object classes"):
            self.service.train({"task":"classification","features":["fps"],"target":"object_class","algorithm":"random_forest"})

    def test_classification_metrics_with_two_class_fixture(self):
        import pandas as pd
        frame=pd.read_csv(self.csv_path)
        frame.loc[frame.index >= 15,"object_class"]="second-fixture-class"
        frame.to_csv(self.csv_path,index=False)
        service=AnalyticsService(self.csv_path,self.model_dir)
        result=service.train({"task":"classification","features":["fps"],"target":"object_class","algorithm":"logistic_regression","random_state":7})
        self.assertEqual(len(result["metrics"]["confusion_matrix"]),2)
        self.assertIn("precision",result["metrics"])
        self.assertIn("recall",result["metrics"])
        self.assertIn("f1",result["metrics"])
        self.assertIn("roc_curve",result["metrics"])

    def test_clustering_and_advanced_analysis(self):
        clustered=self.service.cluster({"features":["confidence","fps"],"clusters":3,"method":"kmeans"})
        self.assertEqual(len(clustered["points"]),30)
        self.assertEqual(sum(item["count"] for item in clustered["statistics"]),30)
        self.assertEqual(len(clustered["explained_variance"]),2)
        self.assertIsInstance(clustered["silhouette_score"],float)
        advanced=self.service.advanced()
        self.assertIsNotNone(advanced["pca"])
        self.assertTrue(advanced["tests"][0]["valid"])

    def test_regression_rejects_constant_target(self):
        import pandas as pd
        frame=pd.read_csv(self.csv_path)
        frame["confidence"]=75
        frame.to_csv(self.csv_path,index=False)
        service=AnalyticsService(self.csv_path,self.model_dir)
        with self.assertRaisesRegex(AnalyticsError,"distinct observed values"):
            service.train({"task":"regression","features":["fps"],"target":"confidence","algorithm":"linear_regression"})

    def test_single_observation_has_unavailable_sample_variance(self):
        import pandas as pd
        frame=pd.read_csv(self.csv_path).head(1)
        frame.to_csv(self.csv_path,index=False)
        service=AnalyticsService(self.csv_path,self.model_dir)
        summary=service.summary()
        self.assertEqual(summary["statistics"]["confidence"]["count"],1)
        self.assertIsNone(summary["statistics"]["confidence"]["variance"])

    def test_missing_pixel_centres_are_not_filled_from_legacy_xy(self):
        import pandas as pd
        frame=pd.read_csv(self.csv_path)
        frame["center_x_px"]=float("nan")
        frame["x"]=4.3
        frame.to_csv(self.csv_path,index=False)
        service=AnalyticsService(self.csv_path,self.model_dir)
        item=service.summary()["statistics"]["center_x_px"]
        self.assertEqual(item["count"],0)
        self.assertEqual(item["missing"],30)
        self.assertIsNone(item["mean"])

    def test_invalid_training_configuration_returns_clear_error(self):
        with self.assertRaisesRegex(AnalyticsError,"Task must be"):
            self.service.train({"task":"other","features":["fps"],"target":"confidence"})
        with self.assertRaisesRegex(AnalyticsError,"Unsupported linear_regression parameters"):
            self.service.train({"task":"regression","features":["fps"],"target":"confidence","algorithm":"linear_regression","parameters":{"n_estimators":5}})

    def test_unknown_clustering_method_is_rejected(self):
        with self.assertRaisesRegex(AnalyticsError,"Unknown clustering method"):
            self.service.cluster({"features":["confidence","fps"],"method":"unknown"})


if __name__ == "__main__": unittest.main()
