from flask import Blueprint, render_template, redirect, url_for, session, jsonify
from flask_login import login_required, current_user
from app.models import Event, Checkin, Participant, Notification, Registration
from app.services.security import roles_required
from sqlalchemy import func
core_bp=Blueprint('core',__name__)
@core_bp.route('/')
def index(): return render_template('landing.html')
@core_bp.route('/dashboard')
@login_required
def dashboard():
    if not session.get('active_role'): return redirect(url_for('auth.select_role'))
    role=session['active_role']
    if not current_user.has_role(role): session.pop('active_role',None); return redirect(url_for('auth.select_role'))
    if role=='organizer':
        return render_template('dashboard.html', role=role, events=Event.query.order_by(Event.starts_at.desc()).limit(8).all(), heroes=Participant.query.count(), volunteers=__import__('app.models',fromlist=['User']).User.query.join(__import__('app.models',fromlist=['user_roles']).user_roles).join(__import__('app.models',fromlist=['Role']).Role).filter_by(name='volunteer').count(), checkins=Checkin.query.count(), sessions=__import__('app.models',fromlist=['WorkshopSession']).WorkshopSession.query.count())
    if role=='hero':
        participant=current_user.participant
        regs=Registration.query.filter_by(participant_id=participant.id).all() if participant else []
        return render_template('dashboard.html',role=role,events=Event.query.filter_by(status='published').all(),participant=participant,registrations=regs)
    return render_template('dashboard.html',role=role,events=Event.query.filter_by(status='published').all(),recent=Checkin.query.order_by(Checkin.checked_in_at.desc()).limit(12).all())
@core_bp.route('/api/activity')
@login_required
def activity():
    if not current_user.has_role(session.get('active_role','')): return jsonify(error='forbidden'),403
    from app.models import AuditEntry
    rows=AuditEntry.query.order_by(AuditEntry.id.desc()).limit(30).all()
    return jsonify(items=[{'id':r.id,'action':r.action,'result':r.result,'details':r.details,'at':r.created_at.isoformat()} for r in rows])
@core_bp.route('/notifications')
@login_required
def notifications():
    return render_template('notifications.html',items=Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(50).all())
