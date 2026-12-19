from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, Response
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Event, WorkshopSession, User, Role, Participant, Registration, Checkin, AuditEntry
from app.services.security import roles_required, require_csrf
from app.services.audit import record
import csv, io, secrets
organizer_bp=Blueprint('organizer',__name__,url_prefix='/commander')
@organizer_bp.route('/missions',methods=['GET','POST'])
@login_required
@roles_required('organizer')
def missions():
    if request.method=='POST':
        require_csrf()
        try:
            starts=datetime.fromisoformat(request.form['starts_at']); ends=datetime.fromisoformat(request.form['ends_at']); cap=int(request.form.get('capacity',50))
            if ends<=starts or cap<1: raise ValueError()
            e=Event(title=request.form['title'].strip(),description=request.form.get('description',''),venue=request.form['venue'].strip(),location=request.form['location'].strip(),starts_at=starts,ends_at=ends,capacity=cap,status='draft',created_by=current_user.id)
            db.session.add(e); db.session.flush(); record('mission_created',details=e.title,event_id=e.id); db.session.commit(); flash('Mission created. Publish it when ready.','success')
        except (ValueError,KeyError): db.session.rollback(); flash('Check the mission details and date range.','error')
        return redirect(url_for('organizer.missions'))
    return render_template('missions.html',events=Event.query.order_by(Event.id.desc()).all())
@organizer_bp.route('/missions/<int:event_id>/status',methods=['POST'])
@login_required
@roles_required('organizer')
def mission_status(event_id):
    require_csrf(); e=Event.query.get_or_404(event_id); status=request.form.get('status')
    if status not in ('draft','published','active','closed'): abort(400)
    e.status=status; record('mission_status_changed',details=f'{e.title}: {status}',event_id=e.id); db.session.commit(); return redirect(url_for('organizer.missions'))
@organizer_bp.route('/missions/<int:event_id>/sessions',methods=['GET','POST'])
@login_required
@roles_required('organizer')
def sessions(event_id):
    e=Event.query.get_or_404(event_id)
    if request.method=='POST':
        require_csrf()
        try:
            s=WorkshopSession(event_id=e.id,title=request.form['title'].strip(),starts_at=datetime.fromisoformat(request.form['starts_at']),ends_at=datetime.fromisoformat(request.form['ends_at']),capacity=int(request.form.get('capacity',e.capacity)))
            if s.ends_at<=s.starts_at or s.capacity<1: raise ValueError()
            db.session.add(s); record('session_created',details=s.title,event_id=e.id); db.session.commit(); flash('Session created.','success')
        except (ValueError,KeyError): db.session.rollback(); flash('Invalid session details.','error')
        return redirect(url_for('organizer.sessions',event_id=e.id))
    return render_template('sessions.html',event=e)
@organizer_bp.route('/users',methods=['GET','POST'])
@login_required
@roles_required('organizer')
def users():
    if request.method=='POST':
        require_csrf(); uid=int(request.form['user_id']); user=User.query.get_or_404(uid); role=request.form.get('role'); r=Role.query.filter_by(name=role).first_or_404()
        if r not in user.roles: user.roles.append(r); record('role_assigned',details=f'{user.email}: {role}'); db.session.commit()
        return redirect(url_for('organizer.users'))
    return render_template('users.html',users=User.query.order_by(User.id.desc()).all())
@organizer_bp.route('/users/<int:user_id>/toggle',methods=['POST'])
@login_required
@roles_required('organizer')
def toggle_user(user_id):
    require_csrf(); u=User.query.get_or_404(user_id)
    if u.id==current_user.id: abort(400)
    u.active=not u.active; record('account_status_changed',details=f'{u.email}: {u.active}'); db.session.commit(); return redirect(url_for('organizer.users'))
@organizer_bp.route('/attendance.csv')
@login_required
@roles_required('organizer')
def export_attendance():
    out=io.StringIO(); w=csv.writer(out); w.writerow(['Hero Code','Event ID','Session ID','Checked In At','Officer ID'])
    for c in Checkin.query.order_by(Checkin.checked_in_at.desc()).all():
        p=Participant.query.get(c.participant_id); w.writerow([p.hero_code if p else '',c.event_id,c.session_id,c.checked_in_at.isoformat(),c.checked_in_by])
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=eventsync-attendance.csv'})
@organizer_bp.route('/audit')
@login_required
@roles_required('organizer')
def audit(): return render_template('audit.html',entries=AuditEntry.query.order_by(AuditEntry.id.desc()).limit(200).all())
