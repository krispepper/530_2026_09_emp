# Purpose: Unit tests for the pending reviews / review deadline page.
# Author: Maaz Majeed
from datetime import date

from app import app
from models.pending_review import PendingReviews

TODAY = date(2027, 3, 10)

EMPLOYEES = [
    {'employeeID': 10021, 'firstName': 'Emily', 'lastName': 'Clark', 'role': 'Manager'},
    {'employeeID': 10022, 'firstName': 'Olivia', 'lastName': 'Lewis', 'role': 'Manager'},
    {'employeeID': 10041, 'firstName': 'Noah', 'lastName': 'Turner', 'role': 'Employee'},
    {'employeeID': 10002, 'firstName': 'Maaz', 'lastName': 'Majeed', 'role': 'Auditor'},
]
PERIODS = [
    {'periodID': 2, 'periodName': 'spring 2027', 'startDate': date(2027, 3, 1),
     'deadlineDate': date(2027, 3, 15), 'isConfidential': 0},
    {'periodID': 4, 'periodName': 'fall 2027', 'startDate': date(2027, 9, 1),
     'deadlineDate': date(2027, 9, 30), 'isConfidential': 1},
    {'periodID': 1, 'periodName': 'fall 2026', 'startDate': date(2026, 9, 1),
     'deadlineDate': date(2026, 9, 30), 'isConfidential': 0},
]
REVIEWS = [
    # Emily submitted Noah for spring 2027; her review of Olivia is only a draft.
    {'reviewerID': 10021, 'employeeID': 10041, 'periodID': 2, 'status': 'Submitted'},
    {'reviewerID': 10021, 'employeeID': 10022, 'periodID': 2, 'status': 'In Progress'},
    # Emily already finished the future fall 2027 period.
    {'reviewerID': 10021, 'employeeID': 10041, 'periodID': 4, 'status': 'Submitted'},
    {'reviewerID': 10021, 'employeeID': 10022, 'periodID': 4, 'status': 'Submitted'},
]


class FakeDatabase:
    """Applies the same rules as the SQL so the model's grouping can be checked."""

    def __init__(self):
        self.calls = []

    def query(self, sql, params=None):
        self.calls.append((sql, params))
        # The period filter value is the only parameter of the periods query,
        # and the 4th parameter of the pending query.
        filter_value = params[3] if 'NOT EXISTS' in sql else params[0]
        if 'p.deadlineDate >= %s' in sql:
            periods = [p for p in PERIODS if p['deadlineDate'] >= filter_value]
        else:
            periods = [p for p in PERIODS if p['periodID'] == filter_value]
        periods = sorted(periods, key=lambda p: (p['deadlineDate'], p['periodID']))
        if 'NOT EXISTS' not in sql:
            return [dict(p) for p in periods]

        reviewer_id, role_a, role_b = params[0], params[1], params[2]
        rows = []
        for period in periods:
            for person in EMPLOYEES:
                if person['employeeID'] == reviewer_id or person['role'] not in (role_a, role_b):
                    continue
                submitted = any(r['reviewerID'] == reviewer_id
                                and r['employeeID'] == person['employeeID']
                                and r['periodID'] == period['periodID']
                                and r['status'] == params[-1] for r in REVIEWS)
                if not submitted:
                    rows.append({'periodID': period['periodID'],
                                 'employeeID': person['employeeID'], 'role': person['role'],
                                 'employeeName': f"{person['firstName']} {person['lastName']}"})
        return rows


def use_fake(monkeypatch):
    fake = FakeDatabase()
    monkeypatch.setattr('models.pending_review.Database.get_instance', lambda: fake)
    return fake


def by_id(periods):
    return {period['periodID']: period for period in periods}


# Deadline labels
def test_deadline_status_labels():
    start, deadline = date(2027, 3, 1), date(2027, 3, 15)
    assert PendingReviews.deadline_status(start, deadline, date(2027, 2, 20)) == 'Not open yet'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 10)) == '5 days left'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 14)) == '1 day left'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 15)) == 'Due today'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 16)) == 'Missed'


# Pending rules
def test_only_periods_up_to_deadline_are_shown_soonest_first(monkeypatch):
    use_fake(monkeypatch)
    periods = PendingReviews.for_reviewer(10021, today=TODAY)
    assert [p['periodID'] for p in periods] == [2, 4]  # fall 2026 is past its deadline


def test_draft_still_counts_as_pending_and_submitted_does_not(monkeypatch):
    use_fake(monkeypatch)
    spring = by_id(PendingReviews.for_reviewer(10021, today=TODAY))[2]
    names = [person['employeeName'] for person in spring['pending']]
    assert names == ['Olivia Lewis']  # Noah submitted, Olivia only "In Progress"
    assert spring['status'] == '5 days left'


def test_reviewer_never_has_to_review_themselves_or_auditors(monkeypatch):
    use_fake(monkeypatch)
    fall = by_id(PendingReviews.for_reviewer(10041, today=TODAY))[4]
    ids = [person['employeeID'] for person in fall['pending']]
    assert 10041 not in ids and 10002 not in ids
    assert ids == [10021, 10022]


def test_future_period_already_complete_shows_no_pending(monkeypatch):
    use_fake(monkeypatch)
    fall = by_id(PendingReviews.for_reviewer(10021, today=TODAY))[4]
    assert fall['status'] == 'Not open yet'
    assert fall['pending'] == []


def test_one_closed_period_can_be_selected(monkeypatch):
    fake = use_fake(monkeypatch)
    periods = PendingReviews.for_reviewer(10021, period_id=1, today=TODAY)
    assert len(periods) == 1 and periods[0]['status'] == 'Missed'
    assert 'p.periodID = %s' in fake.calls[0][0]


def test_sql_only_counts_submitted_reviews_by_this_reviewer(monkeypatch):
    fake = use_fake(monkeypatch)
    PendingReviews.for_reviewer(10021, today=TODAY)
    sql, params = fake.calls[1]
    assert 'r.reviewerID = %s' in sql and 'r.status = %s' in sql
    assert params == (10021, 'Manager', 'Employee', TODAY, 10021, 'Submitted')


# Page
def login_as(client, employee_id):
    with client.session_transaction() as sess:
        sess['reviewerID'] = employee_id


def use_page_fakes(monkeypatch, role='Manager', periods=None):
    person = next(e for e in EMPLOYEES if e['role'] == role)
    monkeypatch.setattr('routes.deadline_routes.get_employeesID', lambda employee_id: person)
    monkeypatch.setattr('routes.deadline_routes.ReviewPeriod.get_all', lambda: [])
    monkeypatch.setattr('routes.deadline_routes.PendingReviews.for_reviewer',
                        lambda reviewer_id, period_id=None: periods or [])


def test_page_requires_login():
    assert app.test_client().get('/pending-reviews').status_code == 401


def test_page_lists_pending_colleagues_and_total(monkeypatch):
    use_page_fakes(monkeypatch, periods=[{
        'periodID': 2, 'periodName': 'spring 2027', 'startDate': date(2027, 3, 1),
        'deadlineDate': date(2027, 3, 15), 'isConfidential': False, 'status': '5 days left',
        'pending': [{'employeeID': 10022, 'employeeName': 'Olivia Lewis', 'role': 'Manager'}]}])
    client = app.test_client()
    login_as(client, 10021)
    html = client.get('/pending-reviews').get_data(as_text=True)
    assert 'Olivia Lewis' in html and '5 days left' in html
    assert '<strong>1</strong>' in html and 'pending review.' in html


def test_page_with_nothing_pending(monkeypatch):
    use_page_fakes(monkeypatch)
    client = app.test_client()
    login_as(client, 10021)
    html = client.get('/pending-reviews').get_data(as_text=True)
    assert 'You have no pending reviews' in html


def test_auditor_has_no_reviews_to_write(monkeypatch):
    use_page_fakes(monkeypatch, role='Auditor')
    client = app.test_client()
    login_as(client, 10002)
    html = client.get('/pending-reviews').get_data(as_text=True)
    assert 'Auditors do not write performance reviews' in html
