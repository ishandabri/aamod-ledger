from alembic import op
import sqlalchemy as sa

revision = '0002_opening_balance'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'opening_balances',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('amount', sa.Integer, nullable=False, server_default='0'),
        sa.Column('revision', sa.Integer, nullable=False, server_default='1'),
        sa.Column('updated_by', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        'opening_balance_audits',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('opening_balance_id', sa.Integer, sa.ForeignKey('opening_balances.id'), nullable=False),
        sa.Column('actor_id', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('event_type', sa.String(16), nullable=False),
        sa.Column('revision', sa.Integer, nullable=False),
        sa.Column('before', sa.JSON),
        sa.Column('after', sa.JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.execute("INSERT INTO opening_balances (id, amount, revision, updated_at) VALUES (1, 0, 1, CURRENT_TIMESTAMP)")
    op.execute("INSERT INTO opening_balance_audits (opening_balance_id, actor_id, event_type, revision, before, after, created_at) VALUES (1, NULL, 'created', 1, NULL, '{\"amount\": 0}', CURRENT_TIMESTAMP)")


def downgrade():
    op.drop_table('opening_balance_audits')
    op.drop_table('opening_balances')
