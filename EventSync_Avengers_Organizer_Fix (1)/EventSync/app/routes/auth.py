from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models import User, Role, Participant
from app.services.audit import record
from app.services.security import require_csrf
import secrets

auth_bp=Blueprint('auth',__name__)
@auth_bp.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        require_csrf(); name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        if not name or len(name)>100 or '@' not in email or len(password)<10: flash('Enter valid details. Password must contain at least 10 characters.','error')
        elif User.query.filter_by(email=email).first(): flash('An account with this email already exists.','error')
        else:
            user=User(name=name,email=email); user.set_password(password); user.roles.append(Role.query.filter_by(name='hero').one()); db.session.add(user); db.session.flush()
            db.session.add(Participant(user_id=user.id,hero_code='HERO-'+secrets.token_hex(4).upper())); record('user_registration',details=email); db.session.commit(); flash('Account created. Sign in to continue.','success'); return redirect(url_for('auth.login'))
    return render_template('register.html')
@auth_bp.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        require_csrf(); user=User.query.filter_by(email=request.form.get('email','').strip().lower()).first()
        if user and user.active and user.check_password(request.form.get('password','')):
            login_user(user); session['user_id']=user.id; session.pop('active_role',None); record('login'); db.session.commit()
            roles=[r.name for r in user.roles]
            if len(roles)==1: session['active_role']=roles[0]; return redirect(url_for('core.dashboard'))
            return redirect(url_for('auth.select_role'))
        flash('Sign-in failed. Check your credentials or account status.','error')
    return render_template('login.html')
@auth_bp.route('/select-role')
@login_required
def select_role(): return render_template('role_select.html', roles=[r.name for r in current_user.roles])
@auth_bp.route('/switch-role', methods=['POST'])
@login_required
def switch_role():
    require_csrf(); role=request.form.get('role')
    if role not in ('organizer','hero','volunteer') or not current_user.has_role(role): abort(403)
    session['active_role']=role; record('role_switch',details=role); db.session.commit(); return redirect(url_for('core.dashboard'))
@auth_bp.route('/logout',methods=['POST'])
@login_required
def logout():
    require_csrf(); record('logout'); db.session.commit(); logout_user(); session.clear(); return redirect(url_for('core.index'))
