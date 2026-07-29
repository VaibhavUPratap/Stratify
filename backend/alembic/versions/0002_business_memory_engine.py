"""Add Business Memory Engine tables

Revision ID: 0002_business_memory_engine
Revises: 
Create Date: 2026-07-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002_business_memory_engine'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. company_memory
    op.create_table(
        'company_memory',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('profile_summary', sa.String(length=2000), nullable=True),
        sa.Column('goals', sa.JSON(), nullable=True),
        sa.Column('industry_sector', sa.String(length=100), nullable=True),
        sa.Column('preferred_suppliers', sa.JSON(), nullable=True),
        sa.Column('business_rules', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('company_id')
    )
    op.create_index(op.f('ix_company_memory_id'), 'company_memory', ['id'], unique=False)

    # 2. supplier_delay_logs
    op.create_table(
        'supplier_delay_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supplier_id', sa.Integer(), nullable=False),
        sa.Column('purchase_order_id', sa.Integer(), nullable=True),
        sa.Column('days_delayed', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(length=1000), nullable=True),
        sa.Column('impact', sa.String(length=1000), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['purchase_order_id'], ['purchase_orders.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_supplier_delay_logs_id'), 'supplier_delay_logs', ['id'], unique=False)
    op.create_index(op.f('ix_supplier_delay_logs_supplier_id'), 'supplier_delay_logs', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_supplier_delay_logs_timestamp'), 'supplier_delay_logs', ['timestamp'], unique=False)

    # 3. supplier_quality_logs
    op.create_table(
        'supplier_quality_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supplier_id', sa.Integer(), nullable=False),
        sa.Column('defect_rate', sa.Float(), nullable=True),
        sa.Column('rejected_quantity', sa.Integer(), nullable=True),
        sa.Column('description', sa.String(length=1000), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_supplier_quality_logs_id'), 'supplier_quality_logs', ['id'], unique=False)
    op.create_index(op.f('ix_supplier_quality_logs_supplier_id'), 'supplier_quality_logs', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_supplier_quality_logs_timestamp'), 'supplier_quality_logs', ['timestamp'], unique=False)

    # 4. supplier_price_change_logs
    op.create_table(
        'supplier_price_change_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supplier_id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=True),
        sa.Column('material_id', sa.Integer(), nullable=True),
        sa.Column('old_price', sa.Float(), nullable=False),
        sa.Column('new_price', sa.Float(), nullable=False),
        sa.Column('price_change_pct', sa.Float(), nullable=False),
        sa.Column('reason', sa.String(length=500), nullable=True),
        sa.Column('effective_date', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['material_id'], ['raw_materials.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_supplier_price_change_logs_effective_date'), 'supplier_price_change_logs', ['effective_date'], unique=False)
    op.create_index(op.f('ix_supplier_price_change_logs_id'), 'supplier_price_change_logs', ['id'], unique=False)
    op.create_index(op.f('ix_supplier_price_change_logs_supplier_id'), 'supplier_price_change_logs', ['supplier_id'], unique=False)

    # 5. customer_complaint_logs
    op.create_table(
        'customer_complaint_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=2000), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('resolution_notes', sa.String(length=2000), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_customer_complaint_logs_customer_id'), 'customer_complaint_logs', ['customer_id'], unique=False)
    op.create_index(op.f('ix_customer_complaint_logs_id'), 'customer_complaint_logs', ['id'], unique=False)
    op.create_index(op.f('ix_customer_complaint_logs_timestamp'), 'customer_complaint_logs', ['timestamp'], unique=False)

    # 6. customer_churn_logs
    op.create_table(
        'customer_churn_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('churn_probability', sa.Float(), nullable=False),
        sa.Column('churn_risk_level', sa.String(length=20), nullable=True),
        sa.Column('risk_factors', sa.JSON(), nullable=True),
        sa.Column('action_taken', sa.String(length=1000), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_customer_churn_logs_customer_id'), 'customer_churn_logs', ['customer_id'], unique=False)
    op.create_index(op.f('ix_customer_churn_logs_id'), 'customer_churn_logs', ['id'], unique=False)
    op.create_index(op.f('ix_customer_churn_logs_timestamp'), 'customer_churn_logs', ['timestamp'], unique=False)

    # 7. financial_monthly_trends
    op.create_table(
        'financial_monthly_trends',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('month', sa.Integer(), nullable=False),
        sa.Column('total_revenue', sa.Float(), nullable=True),
        sa.Column('gross_profit', sa.Float(), nullable=True),
        sa.Column('operating_expenses', sa.Float(), nullable=True),
        sa.Column('net_cash_flow', sa.Float(), nullable=True),
        sa.Column('ar_outstanding', sa.Float(), nullable=True),
        sa.Column('ap_outstanding', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_financial_monthly_trends_id'), 'financial_monthly_trends', ['id'], unique=False)
    op.create_index(op.f('ix_financial_monthly_trends_month'), 'financial_monthly_trends', ['month'], unique=False)
    op.create_index(op.f('ix_financial_monthly_trends_year'), 'financial_monthly_trends', ['year'], unique=False)

    # 8. financial_warning_logs
    op.create_table(
        'financial_warning_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('warning_type', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=True),
        sa.Column('message', sa.String(length=1000), nullable=False),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_financial_warning_logs_id'), 'financial_warning_logs', ['id'], unique=False)
    op.create_index(op.f('ix_financial_warning_logs_timestamp'), 'financial_warning_logs', ['timestamp'], unique=False)
    op.create_index(op.f('ix_financial_warning_logs_warning_type'), 'financial_warning_logs', ['warning_type'], unique=False)

    # 9. financial_forecast_history
    op.create_table(
        'financial_forecast_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('forecast_type', sa.String(length=50), nullable=False),
        sa.Column('predicted_value', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('parameters', sa.JSON(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_financial_forecast_history_forecast_type'), 'financial_forecast_history', ['forecast_type'], unique=False)
    op.create_index(op.f('ix_financial_forecast_history_id'), 'financial_forecast_history', ['id'], unique=False)
    op.create_index(op.f('ix_financial_forecast_history_timestamp'), 'financial_forecast_history', ['timestamp'], unique=False)


def downgrade() -> None:
    op.drop_table('financial_forecast_history')
    op.drop_table('financial_warning_logs')
    op.drop_table('financial_monthly_trends')
    op.drop_table('customer_churn_logs')
    op.drop_table('customer_complaint_logs')
    op.drop_table('supplier_price_change_logs')
    op.drop_table('supplier_quality_logs')
    op.drop_table('supplier_delay_logs')
    op.drop_table('company_memory')
