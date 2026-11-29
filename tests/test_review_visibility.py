# Purpose: Unit tests for review visibility rules and the "My feedback" page.
# Author: Maaz Majeed
from datetime import date
from app import app
from models.review_visibility import ReviewVisibility, ANONYMOUS

OPEN_ROW = {'reviewID': 1, 'reviewerID': 10002, 'feedback': 'Great teamwork',
            'submissionDate': date(2026, 11, 20), 'status': 'Submitted', 'reviewerName': 'Rohan Verghese'}
CONF_ROW = {'reviewID': 7, 'reviewerID': 10005, 'feedback': 'Needs more communication',
            'submissionDate': date(2026, 11, 22), 'status': 'Submitted', 'reviewerName': 'Leila Okonkwo'}


# Fake database: returns the open row for the open table and the confidential row for the other
class FakeDatabase:
    def __init__(self):
        self.calls = []

    def query(self, sql, params=None):
        self.calls.append((sql, params))
        return [dict(OPEN_ROW)] if 'SubmitOpenReview' in sql else [dict(CONF_ROW)]


def use_fake(monkeypatch):
    fake = FakeDatabase()
    monkeypatch.setattr('models.review_visibility.Database.get_instance', lambda: fake)
    return fake


def test_confidential_reviewer_is_hidden(monkeypatch):
    use_fake(monkeypatch)
    confidential = [r for r in ReviewVisibility.received_by(10041, 2) if r['reviewType'] == 'Confidential'][0]
    assert confidential['reviewerName'] == ANONYMOUS
    assert 'reviewerID' not in confidential


def test_open_reviewer_name_is_shown(monkeypatch):
    use_fake(monkeypatch)
    open_review = [r for r in ReviewVisibility.received_by(10041, 2) if r['reviewType'] == 'Open'][0]
    assert open_review['reviewerName'] == 'Rohan Verghese'


def test_only_submitted_reviews_for_that_employee_and_period(monkeypatch):
    fake = use_fake(monkeypatch)
    ReviewVisibility.received_by(10041, 2)
    assert all(params == (10041, 2, 'Submitted') for _, params in fake.calls)


def test_newest_review_first(monkeypatch):
    use_fake(monkeypatch)
    assert [r['reviewID'] for r in ReviewVisibility.received_by(10041, 2)] == [7, 1]


def test_feedback_page_needs_a_selected_user():
    response = app.test_client().get('/feedback')
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/')


def test_feedback_page_shows_reviews_for_logged_in_user(monkeypatch):
    seen = []
    monkeypatch.setattr('routes.feedback_routes.ReviewPeriod.get_all', lambda: [])
    monkeypatch.setattr('routes.feedback_routes.ReviewVisibility.received_by',
                        lambda emp, period: seen.append((emp, period)) or [])
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10041'
    assert client.get('/feedback?periodID=2').status_code == 200
    assert seen == [('10041', '2')]
