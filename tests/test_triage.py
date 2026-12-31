import unittest
from fastapi.testclient import TestClient
from securescan.main import app
from securescan.triage import normalize, normalize_issue, priority, MAX_BYTES
from securescan.demo import sample


def issue(**kwargs):
    seed = {"key": "TEST-1", "project": "demo", "severity": "CRITICAL", "type": "VULNERABILITY"}
    seed.update(kwargs)
    return seed


class TriageTests(unittest.TestCase):
    def test_deterministic_demo(self):
        a = normalize(sample())
        b = normalize(sample())
        self.assertEqual(a, b)
        self.assertEqual(len(a["issues"]), 48)

    def test_priority_score_and_bounds(self):
        self.assertEqual(priority("BLOCKER", "VULNERABILITY")["score"], 100)
        self.assertEqual(priority("CRITICAL", "VULNERABILITY")["label"], "Urgente")
        self.assertEqual(priority("INFO", "CODE_SMELL")["label"], "Baixa")

    def test_unknown_not_guessed(self):
        x = normalize_issue(issue(severity="invalid"))
        self.assertEqual(x["severity"], "UNKNOWN")
        self.assertIsNone(x["priority"]["score"])

    def test_modern_security_impact(self):
        x = normalize_issue(issue(severity="", impacts=[
            {"softwareQuality":"RELIABILITY","severity":"BLOCKER"},
            {"softwareQuality":"SECURITY","severity":"HIGH"}]))
        self.assertEqual(x["severity"], "CRITICAL")

    def test_nonsecurity_impact_not_assumed(self):
        x = normalize_issue(issue(severity="", impacts=[{"softwareQuality":"RELIABILITY","severity":"HIGH"}]))
        self.assertEqual(x["severity"], "UNKNOWN")

    def test_duplicate_keys(self):
        d = normalize({"issues":[issue(), issue(message="updated")]})
        self.assertEqual(d["duplicates"], 1)
        self.assertEqual(d["issues"][0]["message"], "updated")

    def test_project_separates_identity(self):
        d = normalize([issue(project="a"), issue(project="b")])
        self.assertEqual(len(d["issues"]), 2)

    def test_import_preserves_source_status_only(self):
        x = normalize_issue(issue(status="RESOLVED"))
        self.assertEqual(x["source_status"],"RESOLVED")
        self.assertNotIn("decision", x)

    def test_invalid_payloads(self):
        for data in ({}, {"issues":"invalid"}, [1], [{"key":""}]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                normalize(data)

    def test_limits_and_line(self):
        self.assertEqual(normalize_issue(issue(line=-2))["line"], None)
        self.assertEqual(len(normalize_issue(issue(message="x"*1000))["message"]),600)
        with self.assertRaises(ValueError):
            normalize([issue()] * 1001)


class APITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_demo_and_web(self):
        for path in ("/", "/health", "/api/demo", "/docs", "/static/app.js", "/static/style.css"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(len(self.client.get("/api/demo").json()["issues"]),48)

    def test_valid_import(self):
        r=self.client.post("/api/import",json={"issues":[issue()]})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["received"],1)

    def test_invalid_import(self):
        self.assertEqual(self.client.post("/api/import",content="not json").status_code,400)
        self.assertEqual(self.client.post("/api/import",json={"issues":[{}]}).status_code,422)

    def test_body_limit(self):
        self.assertEqual(self.client.post("/api/import",content=b"x"*(MAX_BYTES+1)).status_code,413)
