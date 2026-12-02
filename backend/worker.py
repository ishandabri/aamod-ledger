import json
import logging
import os
import time
from datetime import datetime, timezone

from pywebpush import WebPushException, webpush
from sqlalchemy import select

from app.main import (
    HTTPException,
    NotificationDelivery,
    NotificationOutbox,
    PushIn,
    PushSubscription,
    SessionLocal,
    User,
    mark_subscription_inactive,
    validate_push_subscription,
)

logger = logging.getLogger('aamod.push-worker')
MAX_ATTEMPTS = lambda: int(os.environ.get('PUSH_MAX_ATTEMPTS', '5'))
PUSH_TIMEOUT = float(os.environ.get('PUSH_TIMEOUT_SECONDS', '5'))


def finalize_row(row, deliveries, now):
    pending = [x for x in deliveries if x.delivered_at is None and x.failed_at is None]
    if pending:
        return
    if deliveries and not any(x.delivered_at is not None for x in deliveries):
        row.failed_at = now
    else:
        row.delivered_at = now


def run_once():
    with SessionLocal() as s:
        rows = s.scalars(
            select(NotificationOutbox)
            .where(NotificationOutbox.delivered_at.is_(None), NotificationOutbox.failed_at.is_(None))
            .order_by(NotificationOutbox.id)
            .limit(25)
            .with_for_update(skip_locked=True)
        ).all()
        for row in rows:
            now = datetime.now(timezone.utc)
            row.attempts += 1
            recipient = s.scalar(select(User).where(User.id == row.recipient_id).with_for_update())
            if not recipient or not recipient.active:
                row.failed_at = now
                continue
            subscriptions = s.scalars(
                select(PushSubscription)
                .where(PushSubscription.user_id == row.recipient_id, PushSubscription.active.is_(True))
                .order_by(PushSubscription.id)
                .with_for_update()
            ).all()
            deliveries = s.scalars(
                select(NotificationDelivery).where(NotificationDelivery.outbox_id == row.id)
            ).all()
            by_subscription = {delivery.subscription_id: delivery for delivery in deliveries}
            for sub in subscriptions:
                delivery = by_subscription.get(sub.id)
                if delivery is None:
                    delivery = NotificationDelivery(outbox_id=row.id, subscription_id=sub.id)
                    s.add(delivery)
                    s.flush()
                    by_subscription[sub.id] = delivery
                if delivery.delivered_at is not None or delivery.failed_at is not None:
                    continue
                try:
                    validate = PushIn(endpoint=sub.endpoint, keys=(sub.subscription or {}).get('keys', {}))
                    validate_push_subscription(validate)
                except (HTTPException, AttributeError, TypeError):
                    mark_subscription_inactive(s, sub, now)
                    delivery.failed_at = now
                    logger.warning('Rejected stored push endpoint: outbox=%s subscription=%s', row.id, sub.id)
                    continue
                delivery.attempts += 1
                try:
                    webpush(
                        subscription_info=sub.subscription,
                        data=json.dumps(row.payload),
                        vapid_private_key=os.environ['VAPID_PRIVATE_KEY'],
                        vapid_claims={'sub': os.environ['VAPID_SUBJECT']},
                        timeout=PUSH_TIMEOUT,
                    )
                except WebPushException as exc:
                    status = getattr(getattr(exc, 'response', None), 'status_code', None)
                    if status in (404, 410):
                        mark_subscription_inactive(s, sub, now)
                        delivery.failed_at = now
                    elif delivery.attempts >= MAX_ATTEMPTS():
                        delivery.failed_at = now
                    logger.warning('Push delivery failed: outbox=%s subscription=%s status=%s attempt=%s', row.id, sub.id, status, delivery.attempts)
                except Exception:
                    if delivery.attempts >= MAX_ATTEMPTS():
                        delivery.failed_at = now
                    logger.exception('Push delivery error: outbox=%s subscription=%s attempt=%s', row.id, sub.id, delivery.attempts)
                else:
                    delivery.delivered_at = now
            s.flush()
            deliveries = s.scalars(select(NotificationDelivery).where(NotificationDelivery.outbox_id == row.id)).all()
            finalize_row(row, deliveries, now)
        s.commit()


if __name__ == '__main__':
    logging.basicConfig(level=os.environ.get('LOG_LEVEL', 'INFO'))
    while True:
        run_once()
        time.sleep(int(os.environ.get('PUSH_POLL_SECONDS', '5')))
