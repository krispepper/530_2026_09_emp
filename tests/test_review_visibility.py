# Purpose: Unit tests for feedback and submitted-review visibility.
# Author: Maaz Majeed
from datetime import date

from app import app
from models.review_visibility import ANONYMOUS, ReviewVisibility

OPEN_ROW = {
    'reviewID': 1, 'employeeID': 10041, 'periodID': 2, 'reviewType': 'open',
    'feedback': 'Great teamwork', 'submissionDate': date(2026, 11, 20),
    'status': 'Submitted', 'employeeName': 'Noah Turner',
    'periodName': 'spring 2028', 'reviewerName': 'Rohan Verghese',
    'reviewerID': 10002,
}
CONFIDENTIAL_ROW = {
    'reviewID': 7, 'employeeID': 10041, 'periodID': 2, 'reviewType': 'confidential',
    'feedback': 'Needs more communication', 'submissionDate': date(2026, 11, 22),
    'status': 'Submitted', 'employeeName': 'Noah Turner',
    'periodName': 'spring 2028', 'reviewerName': 'Leila Okonkwo',
    'reviewerID': 10002,
}
SECOND_OPEN_ROW = dict(OPEN_ROW, reviewID=3, submissionDate=date(2026, 11, 21))
DRAFT_ROW = dict(OPEN_ROW, reviewID=9, reviewerID=10003, status='In Progress')


class FakeDatabase:
    def __init__(self):
        self.calls = []

    def query(self, sql, params=None):
        self.calls.append((sql, params))
        rows = [dict(OPEN_ROW), dict(SECOND_OPEN_ROW),
                dict(CONFIDENTIAL_ROW), dict(DRAFT_ROW)]
        rows = [row for row in rows if row['status'] == 'Submitted']
        params = list(params or ())
        index = 4  # SQL parameters for confidential type, anonymous label, type join, status.
        if 'AND r.employeeID = %s' in sql:
            rows = [r for r in rows if str(r['employeeID']) == str(params[index])]
            index += 1
        if 'AND r.periodID = %s' in sql:
            rows = [r for r in rows if str(r['periodID']) == str(params[index])]
            index += 1
        if 'AND r.reviewerID = %s' in sql:
            rows = [r for r in rows if str(r['reviewerID']) == str(params[index])]
        return sorted(rows, key=lambda row: (row['submissionDate'], row['reviewID']),
                      reverse=True)


def use_fake(monkeypatch):
    fake = FakeDatabase()
    monkeypatch.setattr('models.review_visibility.Database.get_instance', lambda: fake)
    return fake


def test_confidential_reviewer_is_anonymous_and_id_is_removed(monkeypatch):
    fake = use_fake(monkeypatch)
    reviews = ReviewVisibility.received_by(10041, 2)
    confidential = next(r for r in reviews if r['reviewType'] == 'Confidential')
    assert confidential['reviewerName'] == ANONYMOUS
    assert 'reviewerID' not in confidential
    sql = fake.calls[0][0]
    assert "AND LOWER(r.reviewType) <> %s" in sql
    select_clause = sql.split('FROM SubmitReview', 1)[0]
    assert 'r.reviewerID' not in select_clause


def test_open_reviewer_name_is_shown(monkeypatch):
    use_fake(monkeypatch)
    reviews = ReviewVisibility.received_by(10041, 2)
    opened = next(r for r in reviews if r['reviewType'] == 'Open')
    assert opened['reviewerName'] == 'Rohan Verghese'


def test_received_reviews_are_scoped_to_employee_period_and_submitted(monkeypatch):
    fake = use_fake(monkeypatch)
    reviews = ReviewVisibility.received_by(10041, 2)
    sql, params = fake.calls[0]
    assert 'FROM SubmitReview r' in sql
    assert "WHERE r.status = %s AND r.employeeID = %s AND r.periodID = %s" in sql
    assert params == ('confidential', ANONYMOUS, 'confidential', 'Submitted', 10041, 2)
    assert len(reviews) == 3


def test_reviews_are_newest_first(monkeypatch):
    use_fake(monkeypatch)
    reviews = ReviewVisibility.received_by(10041)
    assert [r['reviewID'] for r in reviews] == [7, 3, 1]


def test_feedback_given_includes_open_and_confidential_but_not_drafts(monkeypatch):
    use_fake(monkeypatch)
    reviews = ReviewVisibility.submitted_by(10002)
    assert [r['reviewType'] for r in reviews] == ['Confidential', 'Open', 'Open']
    assert all(r['status'] == 'Submitted' for r in reviews)
    assert reviews[0]['reviewerName'] == ANONYMOUS


def test_feedback_route_requires_login():
    assert app.test_client().get('/feedback').status_code == 401


def test_feedback_route_uses_session_employee_and_selected_period(monkeypatch):
    seen = []
    monkeypatch.setattr('routes.feedback_routes.ReviewPeriod.get_all', lambda: [])
    monkeypatch.setattr('routes.feedback_routes.ReviewVisibility.received_by',
                        lambda employee, period: seen.append((employee, period)) or [])
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10041'
    assert client.get('/feedback?periodID=2').status_code == 200
    assert seen == [('10041', '2')]


def test_submitted_reviews_page_lists_and_selects_review(monkeypatch):
    monkeypatch.setattr('routes.feedback_routes.get_employees', lambda: [
        {'employeeID': 10041, 'firstName': 'Noah', 'lastName': 'Turner'}])
    monkeypatch.setattr('routes.feedback_routes.ReviewVisibility.submitted_for_employee',
                        lambda employee: [dict(OPEN_ROW, employeeID=employee)])
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10021'
    response = client.get('/employee-reviews?employeeID=10041&reviewID=1')
    assert response.status_code == 200
    assert b'Noah Turner' in response.data
    assert b'Rohan Verghese' in response.data
    assert b'Great teamwork' in response.data


def test_submitted_reviews_page_requires_login():
    assert app.test_client().get('/employee-reviews').status_code == 401


def test_feedback_given_uses_logged_in_reviewer(monkeypatch):
    seen = []
    monkeypatch.setattr('routes.feedback_routes.ReviewVisibility.submitted_by',
                        lambda reviewer: seen.append(reviewer) or [])
    client = app.test_client()
    with client.session_transaction() as session:
        session['reviewerID'] = '10022'
    assert client.get('/feedback-given').status_code == 200
    assert seen == ['10022']
