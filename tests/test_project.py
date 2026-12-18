"""Basic automated checks for the SkillScope project."""
import json
import unittest
from pathlib import Path

from app import app
from backend import analytics, data_loader, model


class SkillScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.postings, cls.job_skills = data_loader.load_data()
        cls.package = model.load_or_train(cls.postings, cls.job_skills)

    def test_dataset_loaded_from_uploaded_files(self):
        self.assertGreater(len(self.postings), 100000)
        self.assertGreater(len(self.job_skills), 100000)
        self.assertIn("annual_salary", self.postings.columns)
        self.assertIn("skill_name", self.job_skills.columns)

    def test_summary_uses_real_numbers(self):
        summary = analytics.get_summary(self.postings)
        self.assertEqual(summary["total_jobs"], len(self.postings))
        self.assertGreater(summary["companies"], 0)

    def test_filtering_reduces_or_keeps_rows(self):
        filtered = analytics.filter_postings(
            self.postings, self.job_skills,
            {"state": "NY", "salary_only": "true"}
        )
        self.assertLessEqual(len(filtered), len(self.postings))
        self.assertTrue(filtered["has_salary"].all())

    def test_models_were_evaluated(self):
        self.assertEqual(len(self.package["results"]), 3)
        for values in self.package["results"].values():
            self.assertGreaterEqual(values["r2"], -1)
            self.assertGreaterEqual(values["mae"], 0)
            self.assertGreaterEqual(values["rmse"], 0)
        self.assertIn(self.package["model_name"], self.package["results"])

    def test_prediction_returns_number(self):
        prediction = model.predict_salary(self.package, {
            "role_family": "Data & Analytics",
            "experience": "Entry level",
            "work_type": "Full-time",
            "state": "NY",
            "remote_status": "Remote allowed",
            "skill_count": 2
        })
        self.assertIsInstance(prediction, float)
        self.assertGreater(prediction, 0)

    def test_sidebar_targets_exist(self):
        html = Path("templates/index.html").read_text(encoding="utf-8")
        for section in ["overview", "job-market", "skills-demand",
                        "salary-analysis", "salary-prediction", "dataset"]:
            self.assertIn(f'id="{section}"', html)

    def test_api_endpoints(self):
        client = app.test_client()
        for endpoint in ["/", "/api/dataset-info", "/api/options", "/api/summary",
                         "/api/job-market", "/api/skills-demand",
                         "/api/salary-analysis", "/api/model-info"]:
            response = client.get(endpoint)
            self.assertEqual(response.status_code, 200, endpoint)

        info = json.loads(client.get("/api/dataset-info").data)
        self.assertEqual(info["primary_file"], "archive/postings.csv")
        self.assertGreater(info["total_postings"], 100000)
        self.assertGreater(len(info["supporting_files"]), 0)

        response = client.get("/api/summary?state=NY&salary_only=true")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(json.loads(response.data)["total_jobs"], 0)

        response = client.post("/api/predict", json={
            "role_family": "Engineering", "experience": "Mid-Senior level",
            "work_type": "Full-time", "state": "CA", "remote_status": "Remote allowed",
            "skill_count": 2
        })
        self.assertEqual(response.status_code, 200)
        self.assertGreater(json.loads(response.data)["predicted_salary"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
