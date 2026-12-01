import json,os,time
from datetime import datetime,timezone
from pywebpush import webpush, WebPushException
from sqlalchemy import select
from app.main import SessionLocal,NotificationOutbox,PushSubscription
def run_once():
    with SessionLocal() as s:
        rows=s.scalars(select(NotificationOutbox).where(NotificationOutbox.delivered_at.is_(None),NotificationOutbox.failed_at.is_(None)).order_by(NotificationOutbox.id).limit(25).with_for_update(skip_locked=True)).all()
        for row in rows:
            row.attempts+=1; subs=s.scalars(select(PushSubscription).where(PushSubscription.user_id==row.recipient_id,PushSubscription.active.is_(True))).all()
            try:
                for sub in subs: webpush(subscription_info=sub.subscription,data=json.dumps(row.payload),vapid_private_key=os.environ['VAPID_PRIVATE_KEY'],vapid_claims={'sub':os.environ['VAPID_SUBJECT']})
                row.delivered_at=datetime.now(timezone.utc)
            except WebPushException as exc:
                if getattr(exc,'response',None) is not None and exc.response.status_code in (404,410):
                    for sub in subs: sub.active=False
                if row.attempts>=int(os.environ.get('PUSH_MAX_ATTEMPTS','5')): row.failed_at=datetime.now(timezone.utc)
            except Exception:
                if row.attempts>=int(os.environ.get('PUSH_MAX_ATTEMPTS','5')): row.failed_at=datetime.now(timezone.utc)
        s.commit()
if __name__=='__main__':
    while True: run_once(); time.sleep(int(os.environ.get('PUSH_POLL_SECONDS','5')))
