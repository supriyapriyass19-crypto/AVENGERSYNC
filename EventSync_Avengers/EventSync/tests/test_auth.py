from app.extensions import db
from app.models import User, Role, Participant

def csrf(client):
    with client.session_transaction() as s: return s.get('_csrf')

def create_user(app, roles):
    with app.app_context():
        u=User(name='Test User',email='test@example.com'); u.set_password('correct-horse-battery');
        u.roles=[Role.query.filter_by(name=r).one() for r in roles]; db.session.add(u); db.session.flush()
        if 'hero' in roles: db.session.add(Participant(user_id=u.id,hero_code='HERO-TEST001'))
        db.session.commit()

def test_dual_role_selection_and_switch(app,client):
    create_user(app,['hero','volunteer'])
    r=client.get('/login'); token=csrf(client)
    r=client.post('/login',data={'email':'test@example.com','password':'correct-horse-battery','_csrf':token},follow_redirects=True)
    assert b'Select your' in r.data and b'HERO' in r.data and b'volunteer' in r.data.lower()
    with client.session_transaction() as s: token=s['_csrf']
    r=client.post('/switch-role',data={'role':'volunteer','_csrf':token},follow_redirects=True)
    assert r.status_code==200 and b'Field Operations' in r.data
    with client.session_transaction() as s: token=s['_csrf']
    r=client.post('/switch-role',data={'role':'organizer','_csrf':token})
    assert r.status_code==403

def test_password_is_hashed(app):
    create_user(app,['hero'])
    with app.app_context():
        user=User.query.filter_by(email='test@example.com').one()
        assert user.password_hash!='correct-horse-battery'
        assert user.check_password('correct-horse-battery')
