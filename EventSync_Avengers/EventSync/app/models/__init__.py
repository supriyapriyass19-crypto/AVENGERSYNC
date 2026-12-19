from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app.extensions import db

user_roles = db.Table('user_roles',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True))

def utcnow(): return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    __tablename__='users'
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash=db.Column(db.String(255), nullable=False)
    active=db.Column(db.Boolean, default=True, nullable=False)
    created_at=db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    roles=db.relationship('Role', secondary=user_roles, back_populates='users', lazy='selectin')
    participant=db.relationship('Participant', back_populates='user', uselist=False, cascade='all, delete-orphan')
    def set_password(self, password): self.password_hash=generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)
    def has_role(self, role): return any(r.name == role for r in self.roles)

class Role(db.Model):
    __tablename__='roles'
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(30), unique=True, nullable=False)
    users=db.relationship('User', secondary=user_roles, back_populates='roles')

class Participant(db.Model):
    __tablename__='participants'
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    hero_code=db.Column(db.String(32), unique=True, nullable=False, index=True)
    cosmetic=db.Column(db.String(30), default='shield-blue')
    user=db.relationship('User', back_populates='participant')

class Event(db.Model):
    __tablename__='events'
    id=db.Column(db.Integer, primary_key=True)
    title=db.Column(db.String(160), nullable=False)
    description=db.Column(db.Text, default='')
    venue=db.Column(db.String(160), nullable=False)
    location=db.Column(db.String(200), nullable=False)
    starts_at=db.Column(db.DateTime, nullable=False)
    ends_at=db.Column(db.DateTime, nullable=False)
    capacity=db.Column(db.Integer, nullable=False, default=50)
    status=db.Column(db.String(20), default='draft', nullable=False)
    created_by=db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    sessions=db.relationship('WorkshopSession', back_populates='event', cascade='all, delete-orphan')

class WorkshopSession(db.Model):
    __tablename__='workshop_sessions'
    id=db.Column(db.Integer, primary_key=True)
    event_id=db.Column(db.Integer, db.ForeignKey('events.id', ondelete='CASCADE'), nullable=False, index=True)
    title=db.Column(db.String(120), nullable=False)
    starts_at=db.Column(db.DateTime, nullable=False)
    ends_at=db.Column(db.DateTime, nullable=False)
    capacity=db.Column(db.Integer, nullable=False, default=50)
    event=db.relationship('Event', back_populates='sessions')

class Registration(db.Model):
    __tablename__='registrations'
    id=db.Column(db.Integer, primary_key=True)
    participant_id=db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    event_id=db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    created_at=db.Column(db.DateTime, default=utcnow, nullable=False)
    __table_args__=(db.UniqueConstraint('participant_id','event_id',name='uq_participant_event'),)

class CheckinToken(db.Model):
    __tablename__='checkin_tokens'
    id=db.Column(db.Integer, primary_key=True)
    token_hash=db.Column(db.String(64), unique=True, nullable=False, index=True)
    participant_id=db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    event_id=db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    session_id=db.Column(db.Integer, db.ForeignKey('workshop_sessions.id'), nullable=False)
    expires_at=db.Column(db.DateTime, nullable=False)
    revoked=db.Column(db.Boolean, default=False, nullable=False)
    created_at=db.Column(db.DateTime, default=utcnow, nullable=False)

class Checkin(db.Model):
    __tablename__='checkins'
    id=db.Column(db.Integer, primary_key=True)
    participant_id=db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    event_id=db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    session_id=db.Column(db.Integer, db.ForeignKey('workshop_sessions.id'), nullable=False)
    checked_in_by=db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    checked_in_at=db.Column(db.DateTime, default=utcnow, nullable=False)
    __table_args__=(db.UniqueConstraint('participant_id','session_id',name='uq_participant_session'),)

class AuditEntry(db.Model):
    __tablename__='audit_entries'
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    role=db.Column(db.String(30), nullable=True)
    action=db.Column(db.String(80), nullable=False)
    result=db.Column(db.String(30), nullable=False, default='success')
    details=db.Column(db.Text, default='')
    event_id=db.Column(db.Integer, db.ForeignKey('events.id'), nullable=True)
    created_at=db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

class Notification(db.Model):
    __tablename__='notifications'
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    message=db.Column(db.String(300), nullable=False)
    read=db.Column(db.Boolean, default=False, nullable=False)
    created_at=db.Column(db.DateTime, default=utcnow, nullable=False)
