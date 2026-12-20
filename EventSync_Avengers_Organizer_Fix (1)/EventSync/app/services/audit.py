from flask import session
from app.extensions import db
from app.models import AuditEntry

def record(action, result='success', details='', event_id=None):
    db.session.add(AuditEntry(user_id=session.get('user_id'), role=session.get('active_role'), action=action, result=result, details=details[:2000], event_id=event_id))
