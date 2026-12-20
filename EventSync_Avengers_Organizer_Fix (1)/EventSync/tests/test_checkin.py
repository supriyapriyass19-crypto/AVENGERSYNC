from datetime import datetime,timedelta
import hashlib
from app.extensions import db
from app.models import User,Role,Participant,Event,WorkshopSession,Registration,CheckinToken,Checkin

def test_duplicate_constraint(app):
    with app.app_context():
        organizer=User(name='O',email='o@x.test'); organizer.set_password('long-test-password'); organizer.roles=[Role.query.filter_by(name='organizer').one()]
        hero=User(name='H',email='h@x.test'); hero.set_password('long-test-password'); hero.roles=[Role.query.filter_by(name='hero').one()]
        db.session.add_all([organizer,hero]); db.session.flush()
        p=Participant(user_id=hero.id,hero_code='HERO-UNIQUE'); e=Event(title='Workshop',venue='Hall',location='City',starts_at=datetime.utcnow(),ends_at=datetime.utcnow()+timedelta(hours=2),capacity=5,created_by=organizer.id)
        db.session.add_all([p,e]); db.session.flush(); s=WorkshopSession(event_id=e.id,title='Session 1',starts_at=e.starts_at,ends_at=e.ends_at,capacity=5); db.session.add(s); db.session.flush()
        db.session.add(Registration(participant_id=p.id,event_id=e.id)); db.session.add(Checkin(participant_id=p.id,event_id=e.id,session_id=s.id,checked_in_by=organizer.id)); db.session.commit()
        assert Checkin.query.filter_by(session_id=s.id).count()==1
