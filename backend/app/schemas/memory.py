"""
Pydantic Schemas — Data Transfer Objects for the Business Memory Engine.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Company Memory Schemas
# ---------------------------------------------------------------------------

class CompanyMemoryBase(BaseModel):
    profile_summary: Optional[str] = Field(None, description="Operational summary & mission")
    goals: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Target annual revenue, margins, KPIs")
    industry_sector: Optional[str] = Field(None, description="Industry domain or sub-sector")
    preferred_suppliers: Optional[List[Any]] = Field(default_factory=list, description="Ranked list of preferred vendor IDs/preferences")
    business_rules: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Operational constraints (min margin %, safety stock, etc.)")


class CompanyMemoryUpdate(CompanyMemoryBase):
    pass


class CompanyMemorySchema(CompanyMemoryBase):
    id: Optional[int] = None
    company_id: int
    name: Optional[str] = None
    industry: Optional[str] = None
    tax_id: Optional[str] = None
    cash_balance: Optional[float] = 0.0
    annual_revenue_target: Optional[float] = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)



# ---------------------------------------------------------------------------
# Supplier Memory Schemas
# ---------------------------------------------------------------------------

class SupplierDelayCreate(BaseModel):
    purchase_order_id: Optional[int] = None
    days_delayed: int = Field(..., ge=1, description="Number of days delivery was delayed")
    reason: Optional[str] = None
    impact: Optional[str] = None


class SupplierDelayLogSchema(SupplierDelayCreate):
    id: int
    supplier_id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class SupplierQualityCreate(BaseModel):
    defect_rate: float = Field(0.0, ge=0.0, le=1.0, description="Defect rate percentage 0.0 -> 1.0")
    rejected_quantity: int = Field(0, ge=0)
    description: str = Field(..., description="Description of quality issue or defect")
    severity: str = Field("MEDIUM", description="LOW | MEDIUM | HIGH | CRITICAL")


class SupplierQualityLogSchema(SupplierQualityCreate):
    id: int
    supplier_id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class SupplierPriceChangeCreate(BaseModel):
    product_id: Optional[int] = None
    material_id: Optional[int] = None
    old_price: float
    new_price: float
    reason: Optional[str] = None


class SupplierPriceChangeLogSchema(SupplierPriceChangeCreate):
    id: int
    supplier_id: int
    price_change_pct: float
    effective_date: datetime

    model_config = ConfigDict(from_attributes=True)


class SupplierMemorySchema(BaseModel):
    supplier_id: int
    name: str
    reliability_score: float
    average_lead_days: int
    total_orders_placed: int
    total_delayed_orders: int
    delays: List[SupplierDelayLogSchema] = []
    quality_issues: List[SupplierQualityLogSchema] = []
    price_changes: List[SupplierPriceChangeLogSchema] = []


# ---------------------------------------------------------------------------
# Customer Memory Schemas
# ---------------------------------------------------------------------------

class CustomerComplaintCreate(BaseModel):
    subject: str = Field(..., description="Complaint title or summary")
    description: str = Field(..., description="Detailed issue text")
    status: str = Field("OPEN", description="OPEN | IN_PROGRESS | RESOLVED")
    resolution_notes: Optional[str] = None


class CustomerComplaintLogSchema(CustomerComplaintCreate):
    id: int
    customer_id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerChurnUpdate(BaseModel):
    churn_probability: float = Field(..., ge=0.0, le=1.0, description="Estimated churn probability 0.0 -> 1.0")
    churn_risk_level: str = Field("LOW", description="LOW | MEDIUM | HIGH | CRITICAL")
    risk_factors: Optional[List[str]] = Field(default_factory=list)
    action_taken: Optional[str] = None


class CustomerChurnLogSchema(CustomerChurnUpdate):
    id: int
    customer_id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerMemorySchema(BaseModel):
    customer_id: int
    name: str
    email: str
    clv: float
    credit_score: int
    purchase_frequency_orders: int
    last_order_date: Optional[str] = None
    is_active: bool
    complaints: List[CustomerComplaintLogSchema] = []
    churn_history: List[CustomerChurnLogSchema] = []


# ---------------------------------------------------------------------------
# Financial Memory Schemas
# ---------------------------------------------------------------------------

class FinancialTrendSnapshot(BaseModel):
    year: int
    month: int
    total_revenue: float = 0.0
    gross_profit: float = 0.0
    operating_expenses: float = 0.0
    net_cash_flow: float = 0.0
    ar_outstanding: float = 0.0
    ap_outstanding: float = 0.0


class FinancialMonthlyTrendSchema(FinancialTrendSnapshot):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FinancialWarningLogSchema(BaseModel):
    id: int
    warning_type: str
    severity: str
    message: str
    metadata_json: Optional[Dict[str, Any]] = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class FinancialForecastRecord(BaseModel):
    forecast_type: str = Field(..., description="REVENUE_90D | CASHFLOW_30D | DEMAND_30D")
    predicted_value: float
    confidence: float = 0.8
    parameters: Optional[Dict[str, Any]] = None


class FinancialForecastHistorySchema(FinancialForecastRecord):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class FinancialMemorySchema(BaseModel):
    monthly_trends: List[FinancialMonthlyTrendSchema] = []
    previous_warnings: List[FinancialWarningLogSchema] = []
    previous_forecasts: List[FinancialForecastHistorySchema] = []


# ---------------------------------------------------------------------------
# Decision Memory Schemas
# ---------------------------------------------------------------------------

class DecisionMemoryItemSchema(BaseModel):
    id: int
    agent_name: str
    recommendation: str
    reasoning: Optional[str] = None
    confidence: float
    risk_level: str
    was_accepted: str = Field(..., description="PENDING | APPROVED | REJECTED | MODIFIED")
    final_outcome: Optional[str] = Field(None, description="Observed business outcome")
    outcome_revenue_impact: Optional[float] = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class DecisionOutcomeCreate(BaseModel):
    user_action: str = Field(..., description="APPROVED | REJECTED | MODIFIED")
    modification_notes: Optional[str] = None
    business_outcome: Optional[str] = None
    outcome_revenue_impact: Optional[float] = None
    feedback: Optional[str] = None


# ---------------------------------------------------------------------------
# Business Memory Aggregated Summary Schema
# ---------------------------------------------------------------------------

class MemorySummaryResponse(BaseModel):
    company_memory: Dict[str, Any]
    supplier_memory_overview: Dict[str, Any]
    customer_memory_overview: Dict[str, Any]
    financial_memory_overview: Dict[str, Any]
    decision_memory_overview: Dict[str, Any]
