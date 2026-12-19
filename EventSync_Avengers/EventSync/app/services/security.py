import hashlib, secrets
from functools import wraps
from flask import abort, session, request
from flask_login import current_user
from app.extensions import db
from app.models import Role

def csrf_token():
    token=session.get('_csrf')
    if not token:
        token=secrets.token_urlsafe(32); session['_csrf']=token
    return token

def require_csrf():
    supplied=request.form.get('_csrf') or request.headers.get('X-CSRF-Token')
    if not supplied or not secrets.compare_digest(supplied, session.get('_csrf','')): abort(400, 'CSRF validation failed')

def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated: abort(401)
            active=session.get('active_role')
            if active not in roles or not current_user.has_role(active): abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return deco

def ensure_roles():
    for name in ('organizer','hero','volunteer'):
        if not Role.query.filter_by(name=name).first(): db.session.add(Role(name=name))
    db.session.commit()

def new_token():
    raw=secrets.token_urlsafe(32)
    return raw, hashlib.sha256(raw.encode()).hexdigest()
