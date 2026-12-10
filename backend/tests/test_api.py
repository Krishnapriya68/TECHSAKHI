import pytest

from app import create_app
from app.models import db


@pytest.fixture
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "JWT_SECRET": "techsakhi-test-secret-with-32-characters",
    })
    with app.app_context():
        db.create_all()
    with app.test_client() as test_client:
        yield test_client


def register(client, name="Test Student"):
    response = client.post('/api/auth/register', json={
        'name': name,
        'email': 'test@student.org',
        'password': 'Student123!',
    })
    assert response.status_code == 201
    return response.get_json()['token']


def test_health(client):
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.get_json()['status'] == 'ok'


def test_registration_and_onboarding(client):
    token = register(client)
    headers = {'Authorization': f'Bearer {token}'}
    response = client.post('/api/onboarding', headers=headers, json={
        'interests': ['Python', 'Web Development'],
        'experience': 'Beginner',
        'objectives': ['Learn programming', 'Build projects'],
    })
    assert response.status_code == 200
    assert response.get_json()['profile']['onboarded'] is True


def test_admin_route_is_role_protected(client):
    token = register(client)
    response = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 403
