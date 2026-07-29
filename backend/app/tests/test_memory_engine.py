"""
Unit and Integration Tests for the Business Memory Engine.
"""

import asyncio
import unittest

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.models.business import Company, Customer, Supplier
from app.services.business_memory import BusinessMemoryService


class TestBusinessMemoryEngine(unittest.IsolatedAsyncioTestCase):
    """Test suite verifying all 5 pillars of the Business Memory Engine."""

    async def asyncSetUp(self):
        # In-memory SQLite database for fast unit testing
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_company_memory(self):
        """Test Company Memory initialization, retrieval, and updating."""
        async with self.session_factory() as db:
            # Test default retrieval
            memory = await BusinessMemoryService.get_company_memory(db)
            self.assertIsNotNone(memory)
            self.assertIn("goals", memory)
            self.assertIn("business_rules", memory)

            # Test updating memory
            updated = await BusinessMemoryService.update_company_memory(
                db=db,
                memory_data={
                    "profile_summary": "High-tech manufacturing SME specializing in electronics.",
                    "goals": {"annual_revenue_target": 1200000.0, "target_gpm_pct": 0.40},
                    "industry_sector": "Electronics Manufacturing",
                    "business_rules": {"min_gross_margin_pct": 0.40, "reorder_safety_multiplier": 2.0},
                },
            )
            self.assertEqual(updated["industry_sector"], "Electronics Manufacturing")
            self.assertEqual(updated["goals"]["annual_revenue_target"], 1200000.0)
            self.assertEqual(updated["business_rules"]["min_gross_margin_pct"], 0.40)

    async def test_supplier_memory(self):
        """Test Supplier Memory delay, quality, and price change logging."""
        async with self.session_factory() as db:
            # Seed a test supplier
            supplier = Supplier(
                name="Acme Components Ltd",
                email="sales@acme.com",
                reliability_score=0.95,
                average_lead_days=5,
            )
            db.add(supplier)
            await db.commit()

            # 1. Log supplier delay
            delay = await BusinessMemoryService.log_supplier_delay(
                db=db,
                supplier_id=supplier.id,
                days_delayed=4,
                reason="Customs inspection backlog",
            )
            self.assertEqual(delay.days_delayed, 4)

            # 2. Log quality breach
            quality = await BusinessMemoryService.log_supplier_quality(
                db=db,
                supplier_id=supplier.id,
                defect_rate=0.08,
                rejected_quantity=15,
                description="Soldering defect on batch #402",
                severity="HIGH",
            )
            self.assertEqual(quality.severity, "HIGH")

            # 3. Log price change
            price_log = await BusinessMemoryService.log_supplier_price_change(
                db=db,
                supplier_id=supplier.id,
                old_price=10.0,
                new_price=12.5,
                reason="Raw material aluminum price surge",
            )
            self.assertEqual(price_log.price_change_pct, 25.0)

            # 4. Retrieve full supplier memory
            sup_mem = await BusinessMemoryService.get_supplier_memory(db, supplier.id)
            self.assertIsNotNone(sup_mem)
            self.assertEqual(len(sup_mem["delays"]), 1)
            self.assertEqual(len(sup_mem["quality_issues"]), 1)
            self.assertEqual(len(sup_mem["price_changes"]), 1)

    async def test_customer_memory(self):
        """Test Customer Memory complaints, churn tracking, and retrieval."""
        async with self.session_factory() as db:
            customer = Customer(
                name="Global Tech Corp",
                email="procurement@globaltech.com",
                clv=25000.0,
                credit_score=720,
            )
            db.add(customer)
            await db.commit()

            # 1. Log complaint
            complaint = await BusinessMemoryService.log_customer_complaint(
                db=db,
                customer_id=customer.id,
                subject="Delayed shipment delivery",
                description="Order #902 arrived 3 days after promised SLA date.",
            )
            self.assertEqual(complaint.status, "OPEN")

            # 2. Log churn evaluation
            churn = await BusinessMemoryService.update_customer_churn(
                db=db,
                customer_id=customer.id,
                churn_probability=0.45,
                churn_risk_level="MEDIUM",
                risk_factors=["Order frequency decline", "Recent unresolved complaint"],
            )
            self.assertEqual(churn.churn_probability, 0.45)

            # 3. Retrieve customer memory
            cust_mem = await BusinessMemoryService.get_customer_memory(db, customer.id)
            self.assertIsNotNone(cust_mem)
            self.assertEqual(len(cust_mem["complaints"]), 1)
            self.assertEqual(len(cust_mem["churn_history"]), 1)

    async def test_financial_memory(self):
        """Test Financial Memory trends, warnings, and forecast tracking."""
        async with self.session_factory() as db:
            # 1. Record trend snapshot
            snapshot = await BusinessMemoryService.record_financial_snapshot(
                db=db,
                year=2026,
                month=7,
                total_revenue=150000.0,
                gross_profit=52500.0,
                operating_expenses=30000.0,
                net_cash_flow=22500.0,
            )
            self.assertEqual(snapshot.total_revenue, 150000.0)

            # 2. Record forecast history
            forecast = await BusinessMemoryService.record_forecast_history(
                db=db,
                forecast_type="REVENUE_90D",
                predicted_value=450000.0,
                confidence=0.88,
            )
            self.assertEqual(forecast.predicted_value, 450000.0)

            # 3. Retrieve financial memory
            fin_mem = await BusinessMemoryService.get_financial_memory(db)
            self.assertEqual(len(fin_mem["monthly_trends"]), 1)
            self.assertEqual(len(fin_mem["previous_forecasts"]), 1)

    async def test_decision_memory(self):
        """Test Decision Memory storing recommendations and tracking owner feedback."""
        async with self.session_factory() as db:
            # 1. Store recommendation
            rec = await BusinessMemoryService.store_recommendation(
                db=db,
                agent_name="FinanceAgent",
                recommendation="Defer non-critical AP payments by 14 days to preserve liquidity.",
                reasoning="Accounts Payable exceeds Accounts Receivable by $12,500.",
                roi=18.5,
                confidence=0.92,
                risk_level="MEDIUM",
            )
            self.assertIsNotNone(rec.id)

            # 2. Record decision outcome
            outcome = await BusinessMemoryService.record_decision_outcome(
                db=db,
                recommendation_id=rec.id,
                user_action="APPROVED",
                business_outcome="Cash reserve stabilized without vendor penalty.",
                outcome_revenue_impact=12500.0,
            )
            self.assertEqual(outcome.user_action, "APPROVED")

            # 3. Retrieve decision memory list
            dec_list = await BusinessMemoryService.get_decision_memory_list(db, agent_name="FinanceAgent")
            self.assertEqual(len(dec_list), 1)
            self.assertEqual(dec_list[0]["was_accepted"], "APPROVED")
            self.assertEqual(dec_list[0]["final_outcome"], "Cash reserve stabilized without vendor penalty.")


if __name__ == "__main__":
    unittest.main()
