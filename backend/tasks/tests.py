from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from datetime import date, timedelta
from .scoring import (
    urgency_score, importance_score, effort_score,
    dependency_impact, score_tasks
)
from .models import Task
import json


class ScoringUnitTests(TestCase):
    def test_urgency_score_none(self):
        self.assertAlmostEqual(urgency_score(None), 0.3)

    def test_urgency_score_future(self):
        # 30 days in future => score 0
        due = date.today() + timedelta(days=30)
        self.assertAlmostEqual(urgency_score(due), 0.0, places=3)

        # 0 days left => max urgency 1
        due = date.today()
        self.assertAlmostEqual(urgency_score(due), 1.0, places=3)

    def test_urgency_score_past_due(self):
        due = date.today() - timedelta(days=3)
        self.assertAlmostEqual(urgency_score(due), 1.0)

    def test_importance_score(self):
        self.assertAlmostEqual(importance_score(10), 1.0)
        self.assertAlmostEqual(importance_score(5), 0.5)

    def test_effort_score_cap(self):
        # large hours capped at 16 -> effort score = 1 - 16/16 = 0
        self.assertAlmostEqual(effort_score(100), 0.0)
        # small hours
        self.assertAlmostEqual(effort_score(4), 1 - (4/16))

    def test_dependency_impact_basic(self):
        # t1 is depended on by t2 and t3 -> count 2
        tasks = [
            {"id": "t1", "dependencies": []},
            {"id": "t2", "dependencies": ["t1"]},
            {"id": "t3", "dependencies": ["t1"]}
        ]
        dep_scores = dependency_impact(tasks)
        # t1 should have highest normalized score = 1.0
        self.assertIn("t1", dep_scores)
        self.assertAlmostEqual(dep_scores["t1"], 1.0)
        self.assertAlmostEqual(dep_scores["t2"], 0.0)
        self.assertAlmostEqual(dep_scores["t3"], 0.0)

    def test_dependency_impact_with_none(self):
        # empty list should not crash
        dep_scores = dependency_impact([])
        self.assertEqual(dep_scores, {})

    def test_score_tasks_ordering_and_components(self):
        today = date.today()
        tasks = [
            {"id": "a", "title": "A", "due_date": today, "estimated_hours": 1, "importance": 10, "dependencies": []},
            {"id": "b", "title": "B", "due_date": today + timedelta(days=10), "estimated_hours": 8, "importance": 5, "dependencies": []},
            {"id": "c", "title": "C", "due_date": None, "estimated_hours": 16, "importance": 3, "dependencies": []},
        ]
        scored = score_tasks(tasks, strategy="SmartBalance")
        # Should return same length
        self.assertEqual(len(scored), 3)
        # top should be A (highest importance + urgent)
        self.assertEqual(scored[0]["id"], "a")
        # each item has score and components
        for item in scored:
            self.assertIn("score", item)
            self.assertIn("components", item)
            comps = item["components"]
            self.assertIn("urgency", comps)
            self.assertIn("importance", comps)
            self.assertIn("effort", comps)
            self.assertIn("dependency", comps)


class ViewsIntegrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        Task.objects.all().delete()

    def test_save_tasks_and_analyze_and_suggest_flow(self):
        # Prepare three tasks, with one depending on another
        today = date.today()
        payload = [
            {"id": "t1", "title": "Fix login", "due_date": today.isoformat(), "estimated_hours": 3, "importance": 8, "dependencies": []},
            {"id": "t2", "title": "Write tests", "due_date": (today + timedelta(days=2)).isoformat(), "estimated_hours": 5, "importance": 7, "dependencies": ["t1"]},
            {"id": "t3", "title": "Docs", "due_date": None, "estimated_hours": 2, "importance": 4, "dependencies": []},
        ]

        # 1) Save tasks via save endpoint
        save_resp = self.client.post("/api/tasks/save/", data=json.dumps(payload), content_type="application/json")
        self.assertTrue(save_resp.status_code in (200, 201))
        self.assertEqual(Task.objects.count(), 3)

        # 2) Analyze (GET)
        analyze_resp = self.client.get("/api/tasks/analyze/")
        self.assertEqual(analyze_resp.status_code, 200)
        analyzed = analyze_resp.json()
        # Should be list and include score + components
        self.assertIsInstance(analyzed, list)
        self.assertEqual(len(analyzed), 3)
        for t in analyzed:
            self.assertIn("score", t)
            self.assertIn("components", t)
            # due_date should be iso string or None
            if t.get("due_date"):
                self.assertIsInstance(t["due_date"], str)

        # 3) Suggest (GET top3)
        suggest_resp = self.client.get("/api/tasks/suggest/")
        self.assertEqual(suggest_resp.status_code, 200)
        suggested = suggest_resp.json()
        self.assertIsInstance(suggested, list)
        self.assertLessEqual(len(suggested), 3)
        for s in suggested:
            self.assertIn("explanation", s)
            self.assertIn("Urgency", s["explanation"])

    def test_save_invalid_payload_returns_400(self):
        # missing estimated_hours should fail (required in serializer/model)
        bad_payload = [
            {"id": "x1", "title": "NoHours", "importance": 5}
        ]
        resp = self.client.post("/api/tasks/save/", data=json.dumps(bad_payload), content_type="application/json")
        self.assertEqual(resp.status_code, 400)

    def test_circular_dependencies_do_not_crash(self):
        # circular deps: t1 -> t2 -> t1
        payload = [
            {"id": "t1", "title": "T1", "due_date": None, "estimated_hours": 1, "importance": 5, "dependencies": ["t2"]},
            {"id": "t2", "title": "T2", "due_date": None, "estimated_hours": 1, "importance": 5, "dependencies": ["t1"]},
        ]
        resp = self.client.post("/api/tasks/save/", data=json.dumps(payload), content_type="application/json")
        self.assertTrue(resp.status_code in (200, 201))
        analyze_resp = self.client.get("/api/tasks/analyze/")
        self.assertEqual(analyze_resp.status_code, 200)
        analyzed = analyze_resp.json()
        # ensure both tasks present with scores
        ids = set([t["id"] for t in analyzed])
        self.assertIn("t1", ids)
        self.assertIn("t2", ids)

    def test_strategy_query_parameter_changes_order(self):
        # two tasks: one low effort high importance, one urgent low importance
        today = date.today()
        payload = [
            {"id": "a", "title": "Quick high impact", "due_date": None, "estimated_hours": 1, "importance": 9, "dependencies": []},
            {"id": "b", "title": "Urgent low impact", "due_date": today.isoformat(), "estimated_hours": 10, "importance": 3, "dependencies": []},
        ]
        self.client.post("/api/tasks/save/", data=json.dumps(payload), content_type="application/json")

        # SmartBalance (mix) - check it returns both
        resp_default = self.client.get("/api/tasks/analyze/")
        self.assertEqual(resp_default.status_code, 200)
        default_order = [t["id"] for t in resp_default.json()]

        # FastestWins should prefer the low effort (a) first
        resp_fast = self.client.get("/api/tasks/analyze/?strategy=FastestWins")
        fast_order = [t["id"] for t in resp_fast.json()]
        self.assertEqual(fast_order[0], "a")

        # HighImpact should prefer high importance (a) first
        resp_hi = self.client.get("/api/tasks/analyze/?strategy=HighImpact")
        hi_order = [t["id"] for t in resp_hi.json()]
        self.assertEqual(hi_order[0], "a")

    def test_analyze_empty_db_returns_empty_list(self):
        # ensure analyze on empty DB returns []
        Task.objects.all().delete()
        resp = self.client.get("/api/tasks/analyze/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), [])



