from alembic import op

revision = '0003_audit_revision'
down_revision = '0002_opening_balance'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DO $$
    BEGIN
        IF EXISTS (SELECT 1 FROM ledger_audits GROUP BY entry_id, revision HAVING COUNT(*) > 1) THEN
            RAISE EXCEPTION 'Cannot add audit revision constraint: duplicate entry revisions exist';
        END IF;
    END $$;
    """)
    op.create_unique_constraint('uq_ledger_audit_revision', 'ledger_audits', ['entry_id', 'revision'])


def downgrade():
    op.drop_constraint('uq_ledger_audit_revision', 'ledger_audits', type_='unique')
