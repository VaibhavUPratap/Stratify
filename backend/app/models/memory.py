"""
Business Memory Models — Persistent domain memory storage across 5 core pillars:
  1. Company Memory        — Profile, annual goals, industry parameters, preferred suppliers, business rules
  2. Supplier Memory       — Reliability history, delivery delays, quality issues, price changes
  3. Customer Memory       — Lifetime value trends, purchase frequency, complaints, churn risk tracking
  4. Financial Memory      — Monthly financial trends, liquidity/margin warnings, forecast historical snapshots
  5. Decision Memory       — AI recommendations, confidence scores, owner acceptance, final business outcomes
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import relationship

from app.database import Base


class CompanyMemory(Base):
    """
    Company Memory — Long-term enterprise identity, goals, industry rules, and operational parameters.
    """
    __tablename__ = "company_memory"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, unique=True)
    profile_summary = Column(String(2000), nullable=True)
    goals = Column(JSON, nullable=True)                  # e.g. {"revenue_target": 1000000, "target_gpm": 0.35}
    industry_sector = Column(String(100), nullable=True)
    preferred_suppliers = Column(JSON, nullable=True)    # e.g. [1, 3, 5] or [{"supplier_id": 1, "rank": 1}]
    business_rules = Column(JSON, nullable=True)         # e.g. {"min_margin_pct": 0.35, "safety_stock_weeks": 2}
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    company = relationship("Company", backref="memory")


class SupplierDelayLog(Base):
    """
    Supplier Memory — Incident log tracking vendor delivery delays.
    """
    __tablename__ = "supplier_delay_logs"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True)
    days_delayed = Column(Integer, nullable=False)
    reason = Column(String(1000), nullable=True)
    impact = Column(String(1000), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    supplier = relationship("Supplier", backref="delay_logs")


class SupplierQualityLog(Base):
    """
    Supplier Memory — Inspection and defect logs tracking supplier quality breaches.
    """
    __tablename__ = "supplier_quality_logs"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    defect_rate = Column(Float, default=0.0)
    rejected_quantity = Column(Integer, default=0)
    description = Column(String(1000), nullable=False)
    severity = Column(String(20), default="MEDIUM")      # LOW | MEDIUM | HIGH | CRITICAL
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    supplier = relationship("Supplier", backref="quality_logs")


class SupplierPriceChangeLog(Base):
    """
    Supplier Memory — Audit history of vendor unit price adjustments and cost shifts.
    """
    __tablename__ = "supplier_price_change_logs"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    material_id = Column(Integer, ForeignKey("raw_materials.id", ondelete="SET NULL"), nullable=True)
    old_price = Column(Float, nullable=False)
    new_price = Column(Float, nullable=False)
    price_change_pct = Column(Float, nullable=False)
    reason = Column(String(500), nullable=True)
    effective_date = Column(DateTime, default=datetime.utcnow, index=True)

    supplier = relationship("Supplier", backref="price_change_logs")


class CustomerComplaintLog(Base):
    """
    Customer Memory — Dispute and feedback logs tracking customer issues.
    """
    __tablename__ = "customer_complaint_logs"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    description = Column(String(2000), nullable=False)
    status = Column(String(20), default="OPEN")         # OPEN | IN_PROGRESS | RESOLVED
    resolution_notes = Column(String(2000), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    customer = relationship("Customer", backref="complaint_logs")


class CustomerChurnLog(Base):
    """
    Customer Memory — Risk score trajectory and churn evaluations over time.
    """
    __tablename__ = "customer_churn_logs"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    churn_probability = Column(Float, nullable=False)   # 0.0 -> 1.0
    churn_risk_level = Column(String(20), default="LOW")  # LOW | MEDIUM | HIGH | CRITICAL
    risk_factors = Column(JSON, nullable=True)
    action_taken = Column(String(1000), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    customer = relationship("Customer", backref="churn_logs")


class FinancialMonthlyTrend(Base):
    """
    Financial Memory — Aggregated monthly performance snapshots.
    """
    __tablename__ = "financial_monthly_trends"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False, index=True)
    month = Column(Integer, nullable=False, index=True)
    total_revenue = Column(Float, default=0.0)
    gross_profit = Column(Float, default=0.0)
    operating_expenses = Column(Float, default=0.0)
    net_cash_flow = Column(Float, default=0.0)
    ar_outstanding = Column(Float, default=0.0)
    ap_outstanding = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class FinancialWarningLog(Base):
    """
    Financial Memory — Archived liquidity alerts, margin breach warnings, and credit risks.
    """
    __tablename__ = "financial_warning_logs"

    id = Column(Integer, primary_key=True, index=True)
    warning_type = Column(String(50), nullable=False, index=True) # LIQUIDITY_WARNING | MARGIN_ALERT | CREDIT_RISK
    severity = Column(String(20), default="WARNING")               # WARNING | CRITICAL
    message = Column(String(1000), nullable=False)
    metadata_json = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class FinancialForecastHistory(Base):
    """
    Financial Memory — Historical snapshots of 90-day revenue and 30-day cash flow predictions.
    """
    __tablename__ = "financial_forecast_history"

    id = Column(Integer, primary_key=True, index=True)
    forecast_type = Column(String(50), nullable=False, index=True) # REVENUE_90D | CASHFLOW_30D | DEMAND_30D
    predicted_value = Column(Float, nullable=False)
    confidence = Column(Float, default=0.8)
    parameters = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
