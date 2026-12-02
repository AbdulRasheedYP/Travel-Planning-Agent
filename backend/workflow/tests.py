from unittest.mock import patch

from django.test import SimpleTestCase

from workflow.chunking import chunk_text
from workflow.executor import execute_travel_workflow
from workflow.planner import create_travel_plan
from workflow.validator import validate_budget, validate_itinerary


class PlannerTests(SimpleTestCase):
    def test_create_travel_plan_returns_four_steps(self):
        request_data = {
            "starting_location": "Kochi",
            "destination": "Munnar",
            "budget": 15000,
            "duration": 3,
            "travelers": 2,
        }
        plan = create_travel_plan(request_data)
        self.assertEqual(plan["agent"], "Travel Planning Agent")
        self.assertEqual(plan["travel_request"], request_data)
        self.assertEqual(len(plan["tasks"]), 4)


class ValidatorTests(SimpleTestCase):
    def test_validate_itinerary_valid(self):
        itinerary = {
            "trip_title": "Munnar Escape",
            "days": [
                {"day": 1, "title": "Arrival", "activities": ["Tea Museum"]},
                {"day": 2, "title": "Sightseeing", "activities": ["Eravikulam Park"]},
            ],
        }
        result = validate_itinerary(itinerary, 2)
        self.assertTrue(result["valid"])
        self.assertEqual(result["errors"], [])

    def test_validate_itinerary_wrong_duration_and_empty_activities(self):
        itinerary = {
            "trip_title": "Short Trip",
            "days": [{"day": 1, "title": "Empty Day", "activities": []}],
        }
        result = validate_itinerary(itinerary, 2)
        self.assertFalse(result["valid"])
        self.assertIn("Incorrect itinerary duration", result["errors"])
        self.assertIn("Activities missing on day 1", result["errors"])

    def test_validate_budget_within_and_exceeded(self):
        within = validate_budget(12000, 15000)
        self.assertTrue(within["valid"])
        self.assertEqual(within["remaining_budget"], 3000)

        exceeded = validate_budget(18000, 15000)
        self.assertFalse(exceeded["valid"])
        self.assertEqual(exceeded["exceeded_amount"], 3000)


class ChunkingTests(SimpleTestCase):
    def test_empty_text_returns_empty_list(self):
        self.assertEqual(chunk_text("   "), [])

    def test_chunk_text_splits_large_sections_with_overlap(self):
        text = "\n\n".join(["A" * 40, "B" * 40, "C" * 40])
        chunks = chunk_text(text, chunk_size=60, overlap=10)
        self.assertEqual(len(chunks), 3)
        self.assertTrue(chunks[1].startswith("A" * 10))


class WorkflowExecutorTests(SimpleTestCase):
    @patch("workflow.executor.generate_itinerary")
    @patch("workflow.executor.get_weather")
    def test_weather_failure_falls_back_gracefully_and_validates_budget(
        self, mock_weather, mock_generate
    ):
        mock_weather.return_value = {"success": False, "error": "Timeout"}
        mock_generate.return_value = {
            "success": True,
            "itinerary": {
                "trip_title": "Test Trip",
                "estimated_cost": 18000,
                "days": [{"day": 1, "title": "Day 1", "activities": ["Walk"]}],
            },
        }

        result = execute_travel_workflow(
            {
                "starting_location": "Kochi",
                "destination": "Munnar",
                "budget": 15000,
                "duration": 1,
                "travelers": 2,
            }
        )

        self.assertTrue(result["success"])
        self.assertIsNone(result["weather"])
        self.assertIsNotNone(result["budget_summary"])
        self.assertFalse(result["budget_summary"]["valid"])
        self.assertEqual(len(result["warnings"]), 2)


class ApiEndpointTests(SimpleTestCase):
    def test_root_and_api_health_checks(self):
        for url in ["/", "/api/"]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "success")

    def test_generate_trip_missing_fields_returns_400(self):
        response = self.client.post(
            "/api/generate-trip/",
            data={"destination": "Munnar"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_generate_trip_invalid_values_returns_400(self):
        response = self.client.post(
            "/api/generate-trip/",
            data={
                "starting_location": "Kochi",
                "destination": "Munnar",
                "budget": -100,
                "duration": 2,
                "travelers": 2,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("workflow.views.execute_travel_workflow")
    def test_generate_trip_success_returns_200(self, mock_execute):
        mock_execute.return_value = {
            "success": True,
            "plan": [],
            "itinerary": {"trip_title": "Munnar Trip", "days": []},
            "budget_summary": {"valid": True, "remaining_budget": 1000},
            "weather": None,
            "warnings": [],
        }
        response = self.client.post(
            "/api/generate-trip/",
            data={
                "starting_location": "Kochi",
                "destination": "Munnar",
                "budget": 15000,
                "duration": 2,
                "travelers": 2,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
