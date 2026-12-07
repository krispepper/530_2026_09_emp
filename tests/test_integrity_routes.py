# Purpose: Unit tests for Admin-only access to the Integrity page.
# Author: Cynthia Luizia
from app import app


def client_with(monkeypatch, role):
    """Return a test browser logged in with the given role."""
    # Fake integrity check, so the tests don't need the MySQL database
    monkeypatch.setattr('routes.integrity_routes.ReviewIntegrity.check_all', lambda: [])
    client = app.test_client()
    # Fill the session the same way login does
    with client.session_transaction() as sess:
        sess['reviewerID'] = 10003
        sess['role'] = role
    return client


def test_admin_can_open_the_page(monkeypatch):
    # Admin: the page opens normally
    assert client_with(monkeypatch, 'Admin').get('/integrity').status_code == 200


def test_non_admin_gets_403(monkeypatch):
    # Logged in, but not an Admin: the page is forbidden
    assert client_with(monkeypatch, 'Auditor').get('/integrity').status_code == 403
