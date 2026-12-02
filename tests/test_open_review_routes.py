# Purpose: Unit tests for submitting an open review without selecting a user first.
# Author: Maaz Majeed
from app import app

FORM = {'reviewID': '', 'employeeID': '10041', 'periodID': '2', 'reviewType': 'open',
        'feedback': 'Great work', 'status': 'In Progress'}


def test_submit_without_login_is_rejected(monkeypatch):
    saved = []
    monkeypatch.setattr('routes.submit_review_routes.open_review.submit_open', lambda *args: saved.append(args))
    response = app.test_client().post('/submitOpen', data=FORM)
    assert response.status_code == 401
    assert saved == []


def test_submit_after_login_uses_session_reviewer(monkeypatch):
    saved = []
    monkeypatch.setattr('routes.submit_review_routes.open_review.submit_open',
                        lambda *args: saved.append(args) or 'Submitted')
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10001'
    response = client.post('/submitOpen', data=FORM)
    assert response.status_code == 200
    assert saved[0][1] == '10001'  # reviewerID comes from the session


def test_confidential_submission_uses_session_and_selected_period(monkeypatch):
    saved = []
    monkeypatch.setattr('routes.submit_review_routes.confidential_review.submit_confidential',
                        lambda *args: saved.append(args) or 'Submitted')
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10022'
    form = dict(FORM, reviewType='confidential', periodID='3')
    response = client.post('/submitOpen', data=form)
    assert response.status_code == 200
    assert saved[0][1] == '10022'
    assert saved[0][3] == '3'


def test_invalid_review_type_is_rejected():
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10022'
    response = client.post('/submitOpen', data=dict(FORM, reviewType='other'))
    assert response.status_code == 400
