# Purpose: Unit tests for the Review deadlines page (story: Deadline to submit a review).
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
    {'reviewerID': 10021, 'employeeID': 10041, 'periodID': 2, 'status': 'Submitted',
     'submissionDate': date(2027, 3, 5)},
    {'reviewerID': 10021, 'employeeID': 10022, 'periodID': 2, 'status': 'In Progress',
     'submissionDate': date(2027, 3, 6)},
    # Emily already finished the future fall 2027 period.
    {'reviewerID': 10021, 'employeeID': 10041, 'periodID': 4, 'status': 'Submitted',
     'submissionDate': date(2027, 3, 7)},
    {'reviewerID': 10021, 'employeeID': 10022, 'periodID': 4, 'status': 'Submitted',
     'submissionDate': date(2027, 3, 7)},
]


class FakeDatabase:
    """Applies the same rules as the SQL so the model's grouping can be checked."""

    def __init__(self):
        self.calls = []

    def query(self, sql, params=None):
        self.calls.append((sql, params))
        reviews_query = 'FROM SubmitReview' in sql
        # The period filter value is the last parameter of both queries
        filter_value = params[-1]
        if 'p.deadlineDate >= %s' in sql:
            periods = [p for p in PERIODS if p['deadlineDate'] >= filter_value]
        else:
            periods = [p for p in PERIODS if p['periodID'] == filter_value]
        periods = sorted(periods, key=lambda p: (p['deadlineDate'], p['periodID']))
        if not reviews_query:
            return [dict(p) for p in periods]

        reviewer_id, submitted, roles = params[0], params[1], (params[3], params[4])
        rows = []
        for period in periods:
            for person in EMPLOYEES:
                if person['employeeID'] == reviewer_id or person['role'] not in roles:
                    continue
                dates = [r['submissionDate'] for r in REVIEWS
                         if r['reviewerID'] == reviewer_id and r['employeeID'] == person['employeeID']
                         and r['periodID'] == period['periodID'] and r['status'] == submitted]
                rows.append({'periodID': period['periodID'], 'employeeID': person['employeeID'],
                             'role': person['role'],
                             'employeeName': f"{person['firstName']} {person['lastName']}",
                             'submittedOn': max(dates) if dates else None})
        return rows


def use_fake(monkeypatch):
    fake = FakeDatabase()
    monkeypatch.setattr('models.pending_review.Database.get_instance', lambda: fake)
    return fake


def by_id(periods):
    return {period['periodID']: period for period in periods}


def statuses(period):
    return {review['employeeName']: review['status'] for review in period['reviews']}


# Deadline labels
def test_deadline_status_labels():
    start, deadline = date(2027, 3, 1), date(2027, 3, 15)
    assert PendingReviews.deadline_status(start, deadline, date(2027, 2, 20)) == 'Not open yet'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 10)) == '5 days left'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 14)) == '1 day left'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 15)) == 'Due today'
    assert PendingReviews.deadline_status(start, deadline, date(2027, 3, 16)) == 'Missed'


# Scenario 1: status of each review (Pending, Submitted) with the due date
def test_each_review_shows_pending_or_submitted(monkeypatch):
    use_fake(monkeypatch)
    spring = by_id(PendingReviews.for_reviewer(10021, today=TODAY))[2]
    assert statuses(spring) == {'Olivia Lewis': 'Pending', 'Noah Turner': 'Submitted'}
    assert spring['deadlineDate'] == date(2027, 3, 15)
    noah = next(r for r in spring['reviews'] if r['employeeName'] == 'Noah Turner')
    assert noah['submittedOn'] == date(2027, 3, 5)


def test_draft_still_counts_as_pending(monkeypatch):
    use_fake(monkeypatch)
    spring = by_id(PendingReviews.for_reviewer(10021, today=TODAY))[2]
    assert statuses(spring)['Olivia Lewis'] == 'Pending'  # her review is only "In Progress"
    assert spring['pendingCount'] == 1


# Scenario 2: deadline approaching and not submitted
def test_only_periods_up_to_deadline_are_shown_soonest_first(monkeypatch):
    use_fake(monkeypatch)
    periods = PendingReviews.for_reviewer(10021, today=TODAY)
    assert [p['periodID'] for p in periods] == [2, 4]  # fall 2026 is past its deadline
    assert periods[0]['status'] == '5 days left'


def test_future_period_already_complete_shows_all_submitted(monkeypatch):
    use_fake(monkeypatch)
    fall = by_id(PendingReviews.for_reviewer(10021, today=TODAY))[4]
    assert fall['status'] == 'Not open yet'
    assert set(statuses(fall).values()) == {'Submitted'} and fall['pendingCount'] == 0


def test_reviewer_never_has_to_review_themselves_or_auditors(monkeypatch):
    use_fake(monkeypatch)
    fall = by_id(PendingReviews.for_reviewer(10041, today=TODAY))[4]
    ids = [review['employeeID'] for review in fall['reviews']]
    assert ids == [10021, 10022]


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
    assert params == (10021, 'Submitted', 10021, 'Manager', 'Employee', TODAY)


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


def page_period(reviews):
    return {'periodID': 2, 'periodName': 'spring 2027', 'startDate': date(2027, 3, 1),
            'deadlineDate': date(2027, 3, 15), 'isConfidential': False, 'status': '5 days left',
            'reviews': reviews,
            'pendingCount': sum(1 for r in reviews if r['status'] == 'Pending')}


def test_page_requires_login():
    assert app.test_client().get('/pending-reviews').status_code == 401


def test_page_shows_status_due_date_and_total(monkeypatch):
    use_page_fakes(monkeypatch, periods=[page_period([
        {'employeeID': 10022, 'employeeName': 'Olivia Lewis', 'role': 'Manager',
         'status': 'Pending', 'submittedOn': None},
        {'employeeID': 10041, 'employeeName': 'Noah Turner', 'role': 'Employee',
         'status': 'Submitted', 'submittedOn': date(2027, 3, 5)}])])
    client = app.test_client()
    login_as(client, 10021)
    html = client.get('/pending-reviews').get_data(as_text=True)
    assert 'Olivia Lewis' in html and 'Pending' in html
    assert 'Submitted on 2027-03-05' in html
    assert 'Due date:</strong> 2027-03-15' in html and '5 days left' in html
    assert '<strong>1</strong>' in html and 'pending review.' in html


# Scenario 3: no reviews assigned
def test_no_reviews_assigned_when_no_period(monkeypatch):
    use_page_fakes(monkeypatch)
    client = app.test_client()
    login_as(client, 10021)
    assert 'No Reviews Assigned' in client.get('/pending-reviews').get_data(as_text=True)


def test_no_reviews_assigned_in_a_period(monkeypatch):
    use_page_fakes(monkeypatch, periods=[page_period([])])
    client = app.test_client()
    login_as(client, 10021)
    html = client.get('/pending-reviews').get_data(as_text=True)
    assert 'spring 2027' in html and 'No Reviews Assigned' in html


def test_auditor_has_no_reviews_assigned(monkeypatch):
    use_page_fakes(monkeypatch, role='Auditor')
    client = app.test_client()
    login_as(client, 10002)
    assert 'No Reviews Assigned' in client.get('/pending-reviews').get_data(as_text=True)
