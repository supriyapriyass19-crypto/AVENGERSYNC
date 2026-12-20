import pytest
from app import create_app
from app.extensions import db
from app.models import Role
class TestConfig:
    TESTING=True
    SECRET_KEY='test-secret-not-for-production'
    SQLALCHEMY_DATABASE_URI='sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    WTF_CSRF_ENABLED=False
@pytest.fixture()
def app():
    app=create_app(TestConfig)
    with app.app_context():
        db.drop_all(); db.create_all()
        for name in ('organizer','hero','volunteer'): db.session.add(Role(name=name))
        db.session.commit()
        yield app
        db.session.remove(); db.drop_all()
@pytest.fixture()
def client(app): return app.test_client()
