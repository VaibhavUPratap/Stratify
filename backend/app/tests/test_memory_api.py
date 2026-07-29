"""
Integration Tests for the Business Memory Engine API Endpoints.
"""

import unittest
from fastapi.testclient import TestClient

from app.main import app


class TestBusinessMemoryAPI(unittest.TestCase):
    """Integration test suite for /api/v1/memory API endpoints."""

    def setUp(self):
        # Enter lifespan context to initialize DB tables
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)

    def test_company_memory_endpoint(self):
        """GET & PUT /api/v1/memory/company."""
        response = self.client.get("/api/v1/memory/company")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("company_id", data)
        self.assertIn("business_rules", data)

        # PUT update company memory
        update_res = self.client.put(
            "/api/v1/memory/company",
            json={
                "profile_summary": "Updated enterprise profile.",
                "goals": {"annual_revenue_target": 2000000.0},
                "industry_sector": "Automotive Engineering",
                "business_rules": {"min_gross_margin_pct": 0.38},
            },
        )
        self.assertEqual(update_res.status_code, 200)
        updated_data = update_res.json()
        self.assertEqual(updated_data["industry_sector"], "Automotive Engineering")
        self.assertEqual(updated_data["goals"]["annual_revenue_target"], 2000000.0)

    def test_financial_memory_endpoint(self):
        """GET & POST /api/v1/memory/financial."""
        # GET financial memory
        res = self.client.get("/api/v1/memory/financial")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("monthly_trends", data)
        self.assertIn("previous_warnings", data)
        self.assertIn("previous_forecasts", data)

        # POST snapshot
        snap_res = self.client.post(
            "/api/v1/memory/financial/snapshot",
            json={
                "year": 2026,
                "month": 8,
                "total_revenue": 180000.0,
                "gross_profit": 65000.0,
                "operating_expenses": 35000.0,
                "net_cash_flow": 30000.0,
            },
        )
        self.assertEqual(snap_res.status_code, 201)

    def test_decision_memory_endpoint(self):
        """GET /api/v1/memory/decision & POST outcome."""
        res = self.client.get("/api/v1/memory/decision")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)

    def test_memory_summary_endpoint(self):
        """GET /api/v1/memory/summary."""
        res = self.client.get("/api/v1/memory/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("company_memory", data)
        self.assertIn("supplier_memory_overview", data)
        self.assertIn("customer_memory_overview", data)
        self.assertIn("financial_memory_overview", data)
        self.assertIn("decision_memory_overview", data)


if __name__ == "__main__":
    unittest.main()
