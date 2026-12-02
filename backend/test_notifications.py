import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

fake_pywebpush = types.ModuleType('pywebpush')


class FakeWebPushException(Exception):
    def __init__(self, response=None):
        self.response = response


fake_pywebpush.WebPushException = FakeWebPushException
fake_pywebpush.webpush = lambda **_: None
sys.modules['pywebpush'] = fake_pywebpush

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.main import (
    Base,
    Category,
    HTTPException,
    NotificationDelivery,
    NotificationOutbox,
    PushIn,
    PushSubscription,
    Role,
    User,
    enqueue_notifications,
    validate_push_subscription,
)
import worker


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        self.session_patch = patch.object(worker, 'SessionLocal', self.sessions)
        self.session_patch.start()
        self.env_patch = patch.dict('os.environ', {'VAPID_PRIVATE_KEY': 'private', 'VAPID_SUBJECT': 'mailto:test@example.com'})
        self.env_patch.start()

    def tearDown(self):
        self.env_patch.stop()
        self.session_patch.stop()

    def add_user(self, user_id, active=True):
        with self.sessions() as s:
            s.add(User(id=user_id, username=f'user{user_id}', password_hash='hash', role=Role.member, active=active))
            s.commit()

    def test_creator_does_not_receive_their_own_notification(self):
        self.add_user(1)
        self.add_user(2)
        with self.sessions() as s:
            enqueue_notifications(s, s.get(User, 1), Category.expense, 'Lunch', 'added')
            s.commit()
            recipients = set(s.scalars(select(NotificationOutbox.recipient_id)).all())
        self.assertEqual(recipients, {2})

    def test_expired_device_does_not_disable_healthy_device(self):
        self.add_user(1)
        with self.sessions() as s:
            s.add_all([
                PushSubscription(id=1, user_id=1, endpoint='https://fcm.googleapis.com/one', subscription={'endpoint': 'https://fcm.googleapis.com/one', 'keys': {'p256dh': 'a', 'auth': 'b'}}),
                PushSubscription(id=2, user_id=1, endpoint='https://fcm.googleapis.com/two', subscription={'endpoint': 'https://fcm.googleapis.com/two', 'keys': {'p256dh': 'a', 'auth': 'b'}}),
                NotificationOutbox(id=1, recipient_id=1, event_type='added', payload={'title': 'Expense added', 'body': 'user added Food.'}),
            ])
            s.commit()

        def send(**kwargs):
            if kwargs['subscription_info']['endpoint'].endswith('/two'):
                raise FakeWebPushException(SimpleNamespace(status_code=410))

        with patch.object(worker, 'webpush', side_effect=send) as push:
            worker.run_once()
            self.assertEqual(push.call_count, 2)

        with self.sessions() as s:
            first, second = s.scalars(select(PushSubscription).order_by(PushSubscription.id)).all()
            row = s.get(NotificationOutbox, 1)
            deliveries = s.scalars(select(NotificationDelivery).order_by(NotificationDelivery.subscription_id)).all()
            self.assertTrue(first.active)
            self.assertFalse(second.active)
            self.assertIsNotNone(row.delivered_at)
            self.assertIsNotNone(deliveries[0].delivered_at)
            self.assertIsNotNone(deliveries[1].failed_at)

    def test_inactive_recipient_is_not_sent_a_push(self):
        self.add_user(1, active=False)
        with self.sessions() as s:
            s.add(NotificationOutbox(id=1, recipient_id=1, event_type='updated', payload={}))
            s.commit()
        with patch.object(worker, 'webpush') as push:
            worker.run_once()
            push.assert_not_called()
        with self.sessions() as s:
            self.assertIsNotNone(s.get(NotificationOutbox, 1).failed_at)

    def test_notification_without_devices_is_finalized(self):
        self.add_user(1)
        with self.sessions() as s:
            s.add(NotificationOutbox(id=1, recipient_id=1, event_type='added', payload={}))
            s.commit()
        worker.run_once()
        with self.sessions() as s:
            row = s.get(NotificationOutbox, 1)
            self.assertIsNotNone(row.delivered_at)
            self.assertIsNone(row.failed_at)

    def test_legacy_endpoint_is_rejected_before_send(self):
        self.add_user(1)
        with self.sessions() as s:
            s.add(PushSubscription(id=1, user_id=1, endpoint='http://127.0.0.1:8000/internal', subscription={'endpoint': 'http://127.0.0.1:8000/internal', 'keys': {'p256dh': 'a', 'auth': 'b'}}))
            s.add(NotificationOutbox(id=1, recipient_id=1, event_type='added', payload={}))
            s.commit()
        with patch.object(worker, 'webpush') as push:
            worker.run_once()
            push.assert_not_called()
        with self.sessions() as s:
            self.assertFalse(s.get(PushSubscription, 1).active)
            self.assertIsNotNone(s.get(NotificationOutbox, 1).failed_at)

    def test_push_endpoint_requires_supported_https_provider_and_keys(self):
        invalid = PushIn(endpoint='http://127.0.0.1:8000/internal', keys={'p256dh': 'a', 'auth': 'b'})
        with self.assertRaises(HTTPException):
            validate_push_subscription(invalid)
        invalid_keys = PushIn(endpoint='https://fcm.googleapis.com/push', keys={'auth': 'b'})
        with self.assertRaises(HTTPException):
            validate_push_subscription(invalid_keys)
        validate_push_subscription(PushIn(endpoint='https://fcm.googleapis.com/push', keys={'p256dh': 'a', 'auth': 'b'}))


if __name__ == '__main__':
    unittest.main()
