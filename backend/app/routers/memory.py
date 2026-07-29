"""
Business Memory API Router — RESTful endpoints for retrieval and persistence across all 5 memory domains:
  1. Company Memory
  2. Supplier Memory
  3. Customer Memory
  4. Financial Memory
  5. Decision Memory
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.memory import (
    CompanyMemorySchema,
    CompanyMemoryUpdate,
    CustomerChurnLogSchema,
    CustomerChurnUpdate,
    CustomerComplaintCreate,
    CustomerComplaintLogSchema,
    CustomerMemorySchema,
    DecisionMemoryItemSchema,
    DecisionOutcomeCreate,
    FinancialForecastHistorySchema,
    FinancialForecastRecord,
    FinancialMemorySchema,
    FinancialMonthlyTrendSchema,
    FinancialTrendSnapshot,
    MemorySummaryResponse,
    SupplierDelayCreate,
    SupplierDelayLogSchema,
    SupplierMemorySchema,
    SupplierPriceChangeCreate,
    SupplierPriceChangeLogSchema,
    SupplierQualityCreate,
    SupplierQualityLogSchema,
)
from app.services.business_memory import BusinessMemoryService

router = APIRouter(prefix="/memory", tags=["Business Memory Engine"])
logger = logging.getLogger(__name__)


# ============================================================
# 1. Company Memory Endpoints
# ============================================================

@router.get("/company", response_model=CompanyMemorySchema)
async def get_company_memory(db: AsyncSession = Depends(get_db)):
    """
    Retrieve Company Memory (profile, annual goals, industry parameters, preferred suppliers, business rules).
    """
    return await BusinessMemoryService.get_company_memory(db)


@router.put("/company", response_model=CompanyMemorySchema)
async def update_company_memory(
    memory_update: CompanyMemoryUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update Company Memory parameters (goals, business rules, preferred suppliers, profile summary).
    """
    update_dict = memory_update.model_dump(exclude_unset=True)
    return await BusinessMemoryService.update_company_memory(db, update_dict)


# ============================================================
# 2. Supplier Memory Endpoints
# ============================================================

@router.get("/supplier/{supplier_id}", response_model=SupplierMemorySchema)
async def get_supplier_memory(supplier_id: int, db: AsyncSession = Depends(get_db)):
    """
    Retrieve Supplier Memory including reliability history, delivery delays, quality issues, and price changes.
    """
    mem = await BusinessMemoryService.get_supplier_memory(db, supplier_id)
    if not mem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier #{supplier_id} not found",
        )
    return mem


@router.post("/supplier/{supplier_id}/delay", response_model=SupplierDelayLogSchema, status_code=status.HTTP_201_CREATED)
async def log_supplier_delay(
    supplier_id: int,
    payload: SupplierDelayCreate,
    db: AsyncSession = Depends(get_db),
):
    """Log a supplier delivery delay event and update vendor reliability."""
    return await BusinessMemoryService.log_supplier_delay(
        db=db,
        supplier_id=supplier_id,
        days_delayed=payload.days_delayed,
        purchase_order_id=payload.purchase_order_id,
        reason=payload.reason,
        impact=payload.impact,
    )


@router.post("/supplier/{supplier_id}/quality", response_model=SupplierQualityLogSchema, status_code=status.HTTP_201_CREATED)
async def log_supplier_quality(
    supplier_id: int,
    payload: SupplierQualityCreate,
    db: AsyncSession = Depends(get_db),
):
    """Log a supplier quality breach or defect incident."""
    return await BusinessMemoryService.log_supplier_quality(
        db=db,
        supplier_id=supplier_id,
        defect_rate=payload.defect_rate,
        rejected_quantity=payload.rejected_quantity,
        description=payload.description,
        severity=payload.severity,
    )


@router.post("/supplier/{supplier_id}/price-change", response_model=SupplierPriceChangeLogSchema, status_code=status.HTTP_201_CREATED)
async def log_supplier_price_change(
    supplier_id: int,
    payload: SupplierPriceChangeCreate,
    db: AsyncSession = Depends(get_db),
):
    """Log a supplier unit price shift or material cost adjustment."""
    return await BusinessMemoryService.log_supplier_price_change(
        db=db,
        supplier_id=supplier_id,
        old_price=payload.old_price,
        new_price=payload.new_price,
        product_id=payload.product_id,
        material_id=payload.material_id,
        reason=payload.reason,
    )


# ============================================================
# 3. Customer Memory Endpoints
# ============================================================

@router.get("/customer/{customer_id}", response_model=CustomerMemorySchema)
async def get_customer_memory(customer_id: int, db: AsyncSession = Depends(get_db)):
    """
    Retrieve Customer Memory including CLV, purchase frequency, complaints, and churn history.
    """
    mem = await BusinessMemoryService.get_customer_memory(db, customer_id)
    if not mem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer #{customer_id} not found",
        )
    return mem


@router.post("/customer/{customer_id}/complaint", response_model=CustomerComplaintLogSchema, status_code=status.HTTP_201_CREATED)
async def log_customer_complaint(
    customer_id: int,
    payload: CustomerComplaintCreate,
    db: AsyncSession = Depends(get_db),
):
    """Record a customer complaint event."""
    return await BusinessMemoryService.log_customer_complaint(
        db=db,
        customer_id=customer_id,
        subject=payload.subject,
        description=payload.description,
        status=payload.status,
        resolution_notes=payload.resolution_notes,
    )


@router.post("/customer/{customer_id}/churn", response_model=CustomerChurnLogSchema, status_code=status.HTTP_201_CREATED)
async def update_customer_churn(
    customer_id: int,
    payload: CustomerChurnUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Record a customer churn evaluation update."""
    return await BusinessMemoryService.update_customer_churn(
        db=db,
        customer_id=customer_id,
        churn_probability=payload.churn_probability,
        churn_risk_level=payload.churn_risk_level,
        risk_factors=payload.risk_factors,
        action_taken=payload.action_taken,
    )


# ============================================================
# 4. Financial Memory Endpoints
# ============================================================

@router.get("/financial", response_model=FinancialMemorySchema)
async def get_financial_memory(db: AsyncSession = Depends(get_db)):
    """
    Retrieve Financial Memory (monthly trends, liquidity/margin warnings, historical forecasts).
    """
    return await BusinessMemoryService.get_financial_memory(db)


@router.post("/financial/snapshot", response_model=FinancialMonthlyTrendSchema, status_code=status.HTTP_201_CREATED)
async def record_financial_snapshot(
    payload: FinancialTrendSnapshot,
    db: AsyncSession = Depends(get_db),
):
    """Record a monthly financial trend performance snapshot."""
    return await BusinessMemoryService.record_financial_snapshot(
        db=db,
        year=payload.year,
        month=payload.month,
        total_revenue=payload.total_revenue,
        gross_profit=payload.gross_profit,
        operating_expenses=payload.operating_expenses,
        net_cash_flow=payload.net_cash_flow,
        ar_outstanding=payload.ar_outstanding,
        ap_outstanding=payload.ap_outstanding,
    )


@router.post("/financial/forecast", response_model=FinancialForecastHistorySchema, status_code=status.HTTP_201_CREATED)
async def record_forecast_history(
    payload: FinancialForecastRecord,
    db: AsyncSession = Depends(get_db),
):
    """Snapshot a 90-day revenue or 30-day cash flow forecast."""
    return await BusinessMemoryService.record_forecast_history(
        db=db,
        forecast_type=payload.forecast_type,
        predicted_value=payload.predicted_value,
        confidence=payload.confidence,
        parameters=payload.parameters,
    )


# ============================================================
# 5. Decision Memory Endpoints
# ============================================================

@router.get("/decision", response_model=List[DecisionMemoryItemSchema])
async def get_decision_memory(
    limit: int = Query(50, ge=1, le=200),
    agent_name: Optional[str] = Query(None, description="Filter by agent (e.g. CEOAgent, FinanceAgent)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve stored Decision Memory (all agent recommendations, confidence scores, owner acceptance, final outcomes).
    """
    return await BusinessMemoryService.get_decision_memory_list(
        db=db,
        limit=limit,
        agent_name=agent_name,
    )


@router.post("/decision/{recommendation_id}/outcome", status_code=status.HTTP_200_OK)
async def record_decision_outcome(
    recommendation_id: int,
    payload: DecisionOutcomeCreate,
    db: AsyncSession = Depends(get_db),
):
    """Record owner decision outcome (APPROVED/REJECTED/MODIFIED) and observed business impact."""
    dec = await BusinessMemoryService.record_decision_outcome(
        db=db,
        recommendation_id=recommendation_id,
        user_action=payload.user_action,
        modification_notes=payload.modification_notes,
        business_outcome=payload.business_outcome,
        outcome_revenue_impact=payload.outcome_revenue_impact,
        feedback=payload.feedback,
    )
    return {
        "status": "success",
        "message": f"Recorded owner action '{payload.user_action}' for recommendation #{recommendation_id}",
        "decision_id": dec.id,
    }


# ============================================================
# 6. Aggregated Business Memory Summary Endpoint
# ============================================================

@router.get("/summary", response_model=MemorySummaryResponse)
async def get_memory_summary(db: AsyncSession = Depends(get_db)):
    """
    Retrieve unified Business Memory Engine summary across all 5 memory domains.
    """
    context = await BusinessMemoryService.compile_context(db)
    financial_mem = await BusinessMemoryService.get_financial_memory(db)
    decision_mem = await BusinessMemoryService.get_decision_memory_list(db, limit=10)

    return MemorySummaryResponse(
        company_memory=context.get("company_memory", {}),
        supplier_memory_overview={
            "risky_suppliers_count": len(context.get("risky_suppliers", [])),
            "material_tracked_count": len(context.get("material_price_history", [])),
            "risky_suppliers": context.get("risky_suppliers", []),
        },
        customer_memory_overview={
            "top_customers_count": len(context.get("top_customers", [])),
            "top_customers": context.get("top_customers", []),
        },
        financial_memory_overview={
            "monthly_trends_count": len(financial_mem.get("monthly_trends", [])),
            "warnings_count": len(financial_mem.get("previous_warnings", [])),
            "latest_warning": financial_mem["previous_warnings"][0] if financial_mem.get("previous_warnings") else None,
        },
        decision_memory_overview={
            "total_recommendations_logged": len(decision_mem),
            "recent_decisions": decision_mem[:5],
        },
    )
