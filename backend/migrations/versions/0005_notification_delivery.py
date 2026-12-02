from alembic import op
import sqlalchemy as sa


revision = '0005_notification_delivery'
down_revision = '0004_monthly_ledger'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        UPDATE push_subscriptions
        SET active = false
        WHERE active = true
          AND endpoint NOT LIKE 'https://fcm.googleapis.com/%'
          AND endpoint NOT LIKE 'https://%.push.services.mozilla.com/%'
          AND endpoint NOT LIKE 'https://%.notify.windows.com/%'
          AND endpoint NOT LIKE 'https://%.push.apple.com/%'
        """
    )
    op.create_table(
        'notification_deliveries',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('outbox_id', sa.Integer, sa.ForeignKey('notification_outbox.id'), nullable=False),
        sa.Column('subscription_id', sa.Integer, sa.ForeignKey('push_subscriptions.id'), nullable=False),
        sa.Column('attempts', sa.Integer, nullable=False, server_default='0'),
        sa.Column('delivered_at', sa.DateTime(timezone=True)),
        sa.Column('failed_at', sa.DateTime(timezone=True)),
        sa.UniqueConstraint('outbox_id', 'subscription_id', name='uq_notification_delivery'),
    )
    op.create_index('ix_notification_deliveries_outbox_id', 'notification_deliveries', ['outbox_id'])
    op.create_index('ix_notification_deliveries_subscription_id', 'notification_deliveries', ['subscription_id'])


def downgrade():
    op.drop_index('ix_notification_deliveries_subscription_id', table_name='notification_deliveries')
    op.drop_index('ix_notification_deliveries_outbox_id', table_name='notification_deliveries')
    op.drop_table('notification_deliveries')
