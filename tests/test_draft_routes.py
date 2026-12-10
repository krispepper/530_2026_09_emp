# Purpose: Unit tests for Save a Review as a draft (save, resume, My Drafts, submit).
# Author: Maaz Majeed
from datetime import date, timedelta

import pytest

from app import app
from models.review_period import ReviewPeriod

TODAY = date.today()
OPEN_PERIOD, CLOSED_PERIOD = 2, 1
NAMES = {10021: 'Emily Clark', 10022: 'Olivia Lewis', 10041: 'Noah Turner'}


class FakeDatabase:
    """In-memory SubmitReview and ReviewPeriods tables for the draft queries."""

    def __init__(self):
        self.reviews = []
        self.deadlines = {OPEN_PERIOD: TODAY + timedelta(days=7), CLOSED_PERIOD: TODAY - timedelta(days=1)}

    def insert(self, sql, params):
        reviewer, employee, period, feedback, status, review_type, day = params
        self.reviews.append(dict(reviewID=len(self.reviews) + 1, reviewerID=reviewer, employeeID=int(employee),
                                 periodID=int(period), feedback=feedback, status=status,
                                 reviewType=review_type, submissionDate=day))
        return len(self.reviews)

    def _draft(self, review_id, reviewer):
        return next((r for r in self.reviews if r['reviewID'] == int(review_id)
                     and r['reviewerID'] == reviewer and r['status'] == 'In Progress'), None)

    def execute(self, sql, params):
        if 'SET employeeID' in sql:  # update a draft
            employee, period, review_type, feedback, day, review_id, reviewer, _ = params
            draft = self._draft(review_id, reviewer)
            if draft:
                draft.update(employeeID=int(employee), periodID=int(period), reviewType=review_type,
                             feedback=feedback, submissionDate=day)
            return 1 if draft else 0
        feedback, period, day, status, review_id, reviewer, _ = params  # submit a draft
        draft = self._draft(review_id, reviewer)
        if draft:
            draft.update(feedback=feedback, periodID=int(period), submissionDate=day, status=status)
        return 1 if draft else 0

    def query(self, sql, params):
        if 'FROM ReviewPeriods WHERE periodID' in sql:
            deadline = self.deadlines.get(int(params[0]))
            return [{'deadlineDate': deadline}] if deadline else []
        if 'AND reviewType = %s' in sql:  # duplicate check
            reviewer, employee, period, review_type, status = params
            return [r for r in self.reviews if (r['reviewerID'], r['employeeID'], r['periodID'],
                                                 r['reviewType'], r['status'])
                    == (reviewer, employee, int(period), review_type, status)]
        if 'WHERE reviewID = %s' in sql:  # one draft
            draft = self._draft(params[0], params[1])
            return [dict(draft)] if draft else []
        reviewer, status = params  # My Drafts
        return [dict(r, employeeName=NAMES[r['employeeID']], periodName='winter 2026')
                for r in reversed(self.reviews) if r['reviewerID'] == reviewer and r['status'] == status]


@pytest.fixture
def db(monkeypatch):
    fake = FakeDatabase()
    monkeypatch.setattr('models.submit_draft.Database.get_instance', lambda: fake)
    monkeypatch.setattr('routes.submit_review_routes.get_employees',
                        lambda: [{'employeeID': k, 'firstName': v.split()[0], 'lastName': v.split()[1]}
                                 for k, v in NAMES.items()])
    monkeypatch.setattr('routes.submit_review_routes.ReviewPeriod.get_all', lambda: [
        ReviewPeriod(OPEN_PERIOD, 'winter 2026', TODAY, TODAY + timedelta(days=7), False, 10021)])
    return fake


def client_for(reviewer_id):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['reviewerID'] = reviewer_id
    return client


DRAFT_FORM = {'employeeID': '10041', 'periodID': str(OPEN_PERIOD), 'reviewType': 'open',
              'feedback': 'Good start on the project'}


# Scenario: Save a draft
def test_save_draft_returns_its_id_and_draft_saved(db):
    response = client_for(10021).post('/save-draft', data=DRAFT_FORM)
    assert response.status_code == 200
    assert response.get_json() == {'message': 'Draft saved', 'reviewID': 1}
    assert db.reviews[0]['status'] == 'In Progress'


def test_saving_again_updates_the_same_draft(db):
    client = client_for(10021)
    client.post('/save-draft', data=DRAFT_FORM)
    response = client.post('/save-draft', data=dict(DRAFT_FORM, reviewID='1', feedback='Updated text'))
    assert response.get_json() == {'message': 'Draft saved', 'reviewID': 1}
    assert len(db.reviews) == 1 and db.reviews[0]['feedback'] == 'Updated text'


def test_incomplete_draft_is_rejected(db):
    response = client_for(10021).post('/save-draft', data=dict(DRAFT_FORM, reviewType=''))
    assert response.status_code == 400
    assert response.get_json()['message'] == 'Please complete all review fields'


def test_save_draft_requires_login(db):
    assert app.test_client().post('/save-draft', data=DRAFT_FORM).status_code == 401


# Scenario: Only my own drafts are shown / resume a draft
def test_cannot_change_someone_elses_draft(db):
    client_for(10021).post('/save-draft', data=DRAFT_FORM)
    response = client_for(10022).post('/save-draft', data=dict(DRAFT_FORM, reviewID='1'))
    assert response.status_code == 403
    assert db.reviews[0]['feedback'] == 'Good start on the project'


def test_my_drafts_shows_only_my_drafts(db):
    client_for(10021).post('/save-draft', data=DRAFT_FORM)
    client_for(10022).post('/save-draft', data=dict(DRAFT_FORM, feedback='Olivia draft'))
    html = client_for(10021).get('/display-draft').get_data(as_text=True)
    assert 'Good start on the project' in html and 'Olivia draft' not in html
    assert 'Noah Turner' in html
    assert app.test_client().get('/display-draft').status_code == 401


def test_continue_editing_fills_the_form(db):
    client_for(10021).post('/save-draft', data=DRAFT_FORM)
    html = client_for(10021).get('/submit-reviews?reviewID=1').get_data(as_text=True)
    assert 'value="1"' in html and '>Good start on the project</textarea>' in html
    other = client_for(10022).get('/submit-reviews?reviewID=1').get_data(as_text=True)
    assert 'Good start on the project' not in other


# Scenario: Submit a draft
def test_submit_draft_changes_status_to_submitted(db):
    client = client_for(10021)
    client.post('/save-draft', data=DRAFT_FORM)
    response = client.post('/edit-draft', data=dict(DRAFT_FORM, reviewID='1', feedback='Final text'))
    assert response.status_code == 200 and response.get_data(as_text=True) == 'Review was submitted'
    assert db.reviews[0]['status'] == 'Submitted' and db.reviews[0]['feedback'] == 'Final text'


# Scenario: Review period has closed
def test_draft_cannot_be_submitted_after_the_deadline(db):
    client = client_for(10021)
    client.post('/save-draft', data=dict(DRAFT_FORM, periodID=str(CLOSED_PERIOD)))
    response = client.post('/edit-draft', data=dict(DRAFT_FORM, reviewID='1', periodID=str(CLOSED_PERIOD)))
    assert response.status_code == 400
    assert response.get_data(as_text=True) == 'This review period has closed'
    assert db.reviews[0]['status'] == 'In Progress'


def test_draft_cannot_duplicate_a_submitted_review(db):
    client = client_for(10021)
    client.post('/save-draft', data=DRAFT_FORM)
    client.post('/edit-draft', data=dict(DRAFT_FORM, reviewID='1'))
    client.post('/save-draft', data=DRAFT_FORM)
    response = client.post('/edit-draft', data=dict(DRAFT_FORM, reviewID='2'))
    assert response.status_code == 409


# Direct submit: a duplicate is now an error, not a green "saved" message
def test_duplicate_direct_submit_is_an_error(monkeypatch):
    monkeypatch.setattr('routes.submit_review_routes.open_review.submit_open',
                        lambda *args: 'Duplicate reviews are not allowed')
    response = client_for(10021).post('/submitOpen', data=DRAFT_FORM)
    assert response.status_code == 409
    assert response.get_data(as_text=True) == 'Duplicate reviews are not allowed'
