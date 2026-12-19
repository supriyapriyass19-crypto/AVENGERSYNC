from datetime import datetime, timedelta
import hashlib
from flask import Blueprint, render_template, request, jsonify, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Participant, Event, WorkshopSession, CheckinToken, Checkin, Registration, Notification
from app.services.security import roles_required, require_csrf, new_token
from app.services.audit import record
checkin_bp=Blueprint('checkin',__name__,url_prefix='/ops')
@checkin_bp.route('/check-in',methods=['GET','POST'])
@login_required
@roles_required('volunteer')
def checkin():
    if request.method=='GET': return render_template('checkin.html',events=Event.query.filter(Event.status.in_(['published','active'])).all())
    require_csrf(); raw=request.form.get('token','').strip(); digest=hashlib.sha256(raw.encode()).hexdigest(); token=CheckinToken.query.filter_by(token_hash=digest).first()
    def fail(msg):
        record('checkin_failed','failure',msg); db.session.commit(); return jsonify(ok=False,message=msg),400
    if not token: return fail('Token not recognized.')
    if token.revoked: return fail('Token has been revoked.')
    if token.expires_at < datetime.utcnow(): return fail('Token has expired.')
    event=Event.query.get(token.event_id); sess=WorkshopSession.query.get(token.session_id); p=Participant.query.get(token.participant_id)
    if not event or not sess or not p: return fail('Token references unavailable records.')
    if not Registration.query.filter_by(participant_id=p.id,event_id=event.id).first(): return fail('Hero is not registered for this mission.')
    count=Checkin.query.filter_by(session_id=sess.id).count()
    if count>=sess.capacity: return fail('Session capacity reached.')
    if Checkin.query.filter_by(participant_id=p.id,session_id=sess.id).first(): return fail('Hero is already checked in for this session.')
    db.session.add(Checkin(participant_id=p.id,event_id=event.id,session_id=sess.id,checked_in_by=current_user.id)); token.revoked=True
    db.session.add(Notification(user_id=p.user_id,message=f'Check-in confirmed for {event.title} — {sess.title}.'))
    record('hero_checkin',details=p.hero_code,event_id=event.id); db.session.commit()
    return jsonify(ok=True,message='MISSION ACCESS VERIFIED. HERO SUCCESSFULLY CHECKED IN.',hero_code=p.hero_code,event=event.title,session=sess.title,attendance=count+1,updated_at=datetime.utcnow().isoformat())
@checkin_bp.route('/hero/<int:participant_id>/issue-token',methods=['POST'])
@login_required
@roles_required('organizer')
def issue_token(participant_id):
    require_csrf(); p=Participant.query.get_or_404(participant_id); event=Event.query.get_or_404(int(request.form['event_id'])); sess=WorkshopSession.query.get_or_404(int(request.form['session_id']))
    if sess.event_id!=event.id or not Registration.query.filter_by(participant_id=p.id,event_id=event.id).first(): abort(400)
    raw,digest=new_token(); t=CheckinToken(token_hash=digest,participant_id=p.id,event_id=event.id,session_id=sess.id,expires_at=datetime.utcnow()+timedelta(hours=12)); db.session.add(t); record('checkin_token_issued',details=p.hero_code,event_id=event.id); db.session.commit()
    return jsonify(token=raw,expires_at=t.expires_at.isoformat())
