from alembic import op
import sqlalchemy as sa

revision = '0004_monthly_ledger'
down_revision = '0003_audit_revision'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('opening_balances', sa.Column('effective_date', sa.Date(), nullable=True))
    op.add_column('ledger_entries', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('ledger_entries', sa.Column('deleted_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True))
    op.add_column('ledger_entries', sa.Column('deletion_reason', sa.String(500), nullable=True))


def downgrade():
    op.drop_column('ledger_entries', 'deletion_reason')
    op.drop_column('ledger_entries', 'deleted_by')
    op.drop_column('ledger_entries', 'deleted_at')
    op.drop_column('opening_balances', 'effective_date')
