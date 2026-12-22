"""End-to-end tests using real test-split images. Run:  python -m unittest tests.test_app -v"""
import io
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

import config

_tmp = Path(tempfile.mkdtemp())            # tests never touch the real database or uploads
config.DB_PATH = _tmp / "scans.db"
config.UPLOAD_DIR = _tmp / "uploads"

import app as leafcare            # noqa: E402  (must come after the config patch)
from src import db                # noqa: E402


def sample(cls: str, n: int = 1):
    df = pd.read_csv(config.METADATA_CSV)
    rows = df[(df.split == "test") & (df.class_label == cls) & (df.source == "plantvillage")].head(n)
    return [config.BASE_DIR / p for p in rows.image_path]


class LeafCareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.init_db()
        cls.client = leafcare.app.test_client()

    def scan(self, path):
        with open(path, "rb") as fh:
            return self.client.post("/api/scan", data={"image": (fh, Path(path).name)}, content_type="multipart/form-data")

    def test_01_pages_load_when_empty(self):
        for url in ["/", "/scan", "/diseases", "/history", "/about", "/diseases/late-blight"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_02_every_disease_page_loads(self):
        from src import knowledge
        for d in knowledge.all_diseases():
            self.assertEqual(self.client.get(f"/diseases/{d['slug']}").status_code, 200, d["slug"])

    def test_03_upload_predicts_and_stores(self):
        hits = 0
        for cls in ["Healthy", "Late Blight", "Tomato Yellow Leaf Curl Virus"]:
            res = self.scan(sample(cls)[0])
            self.assertEqual(res.status_code, 200, res.data)
            scan_id = res.get_json()["id"]
            row = db.get_scan(scan_id)
            self.assertIn(row["predicted"], config.CLASS_NAMES)
            self.assertTrue(0 <= row["confidence"] <= 100)
            self.assertIn(row["severity"], {"Low", "Moderate", "High"})
            self.assertAlmostEqual(sum(row["prediction"]["all"].values()), 100, delta=1.0)
            for key in ("original_file", "overlay_file", "mask_file"):
                self.assertTrue((config.UPLOAD_DIR / row[key]).exists())
            hits += row["predicted"] == cls
        self.assertGreaterEqual(hits, 2, "model should get at least 2 of 3 clear lab photos right")

    def test_04_result_and_analysis_pages(self):
        scan_id = self.scan(sample("Early Blight")[0]).get_json()["id"]
        for url in (f"/result/{scan_id}", f"/analysis/{scan_id}"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"confidence" if "result" in url else b"Affected leaf area", res.data)

    def test_05_camera_base64_upload(self):
        import base64
        b64 = "data:image/jpeg;base64," + base64.b64encode(sample("Healthy")[0].read_bytes()).decode()
        res = self.client.post("/api/scan", data={"image_data": b64})
        self.assertEqual(res.status_code, 200)

    def test_06_bad_inputs_are_rejected(self):
        self.assertEqual(self.client.post("/api/scan", data={}).status_code, 400)
        bad = self.client.post("/api/scan", data={"image": (io.BytesIO(b"not an image"), "x.jpg")}, content_type="multipart/form-data")
        self.assertEqual(bad.status_code, 400)
        wrong_ext = self.client.post("/api/scan", data={"image": (io.BytesIO(b"hi"), "x.txt")}, content_type="multipart/form-data")
        self.assertEqual(wrong_ext.status_code, 400)
        self.assertEqual(self.client.get("/result/99999").status_code, 404)

    def test_07_history_filter_export_delete(self):
        self.scan(sample("Healthy")[0])
        self.assertIn(b"Scan history", self.client.get("/history").data)
        self.assertEqual(self.client.get("/history?label=Healthy&severity=Low").status_code, 200)
        csv_res = self.client.get("/history/export.csv")
        self.assertTrue(csv_res.data.startswith(b"id,date,prediction"))
        first = db.list_scans(limit=1)[0]
        self.client.post(f"/history/{first['id']}/delete")
        self.assertIsNone(db.get_scan(first["id"]))
        self.assertFalse((config.UPLOAD_DIR / first["original_file"]).exists())

    def test_08_dashboard_reflects_scans(self):
        stats = db.dashboard_stats()
        self.assertGreater(stats["total"], 0)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_09_clear_history(self):
        self.client.post("/history/clear")
        self.assertEqual(db.dashboard_stats()["total"], 0)


if __name__ == "__main__":
    unittest.main()
