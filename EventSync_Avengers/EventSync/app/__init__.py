from pathlib import Path
from flask import Flask, render_template, request, jsonify, session
from config import Config
from app.extensions import db, login_manager
from flask_migrate import Migrate
from app.services.security import csrf_token, ensure_roles

def create_app(config_class=Config):
    app=Flask(__name__); app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app); login_manager.init_app(app); Migrate(app, db)
    from app.models import User
    @login_manager.user_loader
    def load_user(user_id): return db.session.get(User, int(user_id))
    from app.routes.auth import auth_bp
    from app.routes.core import core_bp
    from app.routes.organizer import organizer_bp
    from app.routes.checkin import checkin_bp
    app.register_blueprint(auth_bp); app.register_blueprint(core_bp); app.register_blueprint(organizer_bp); app.register_blueprint(checkin_bp)
    @app.context_processor
    def inject_globals(): return {'csrf_token':csrf_token, 'active_role':session.get('active_role')}
    @app.errorhandler(403)
    def forbidden(e): return render_template('error.html', code=403, message='Access denied for this operational identity.'),403
    @app.errorhandler(404)
    def missing(e): return render_template('error.html', code=404, message='This operation could not be found.'),404
    @app.errorhandler(400)
    def bad_request(e): return render_template('error.html', code=400, message=getattr(e,'description','Invalid request.')),400
    @app.cli.command('init-db')
    def init_db():
        db.create_all(); ensure_roles(); print('EventSync database initialized.')
    @app.cli.command('create-admin')
    def create_admin():
        import getpass
        from app.models import Role
        from app.models import User
        email=input('Organizer email: ').strip().lower(); name=input('Organizer name: ').strip(); password=getpass.getpass('Password (12+ characters): ')
        if len(password)<12: raise SystemExit('Password must be at least 12 characters.')
        if User.query.filter_by(email=email).first(): raise SystemExit('That email already exists.')
        u=User(name=name,email=email); u.set_password(password); u.roles.append(Role.query.filter_by(name='organizer').one()); db.session.add(u); db.session.commit(); print('Organizer created.')
    with app.app_context():
        db.create_all(); ensure_roles()
    return app
