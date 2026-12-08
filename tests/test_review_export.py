# Purpose: Unit tests for exporting an employee's review audit (Objective 6).
# Author: Maaz Majeed
import json
import re
from datetime import date, datetime, timezone

import pytest

from app import app
from models.review_export import ReviewExport

NOW = datetime(2026, 12, 6, 14, 30, 0, tzinfo=timezone.utc)
AUDITOR = {'employeeID': 10002, 'firstName': 'Maaz', 'lastName': 'Majeed', 'role': 'Auditor'}
MANAGER = {'employeeID': 10021, 'firstName': 'Emily', 'lastName': 'Clark', 'role': 'Manager'}
EMPLOYEES = [
    AUDITOR, MANAGER,
    {'employeeID': 10022, 'firstName': 'Olivia', 'lastName': 'Lewis', 'role': 'Manager'},
    {'employeeID': 10041, 'firstName': 'Noah', 'lastName': 'Turner', 'role': 'Employee'},
]
# Rows as ReviewVisibility returns them: submitted only, confidential reviewer already hidden.
REVIEWS = {
    10041: [
        {'reviewID': 7, 'employeeID': 10041, 'periodID': 2, 'reviewType': 'Confidential',
         'feedback': 'Needs more communication', 'submissionDate': date(2026, 12, 4),
         'status': 'Submitted', 'periodName': 'spring 2027', 'reviewerName': 'Anonymous'},
        {'reviewID': 1, 'employeeID': 10041, 'periodID': 2, 'reviewType': 'Open',
         'feedback': 'Great teamwork', 'submissionDate': date(2026, 12, 3),
         'status': 'Submitted', 'periodName': 'spring 2027', 'reviewerName': 'Emily Clark'},
    ],
    10022: [
        {'reviewID': 3, 'employeeID': 10022, 'periodID': 4, 'reviewType': 'Open',
         'feedback': 'Changed later', 'submissionDate': date(2026, 12, 1),
         'status': 'Submitted', 'periodName': 'fall 2027', 'reviewerName': 'Emily Clark'},
    ],
}
INTEGRITY = [
    {'reviewType': 'Open', 'reviewID': 1, 'status': 'Verified'},
    {'reviewType': 'Confidential', 'reviewID': 7, 'status': 'Verified'},
    {'reviewType': 'Open', 'reviewID': 3, 'status': 'Tampered'},
]


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.setattr('models.review_export.get_employees', lambda: [dict(e) for e in EMPLOYEES])
    monkeypatch.setattr('models.review_export.ReviewVisibility.submitted_for_employee',
                        lambda employee_id: [dict(r) for r in REVIEWS.get(int(employee_id), [])])
    monkeypatch.setattr('models.review_export.ReviewIntegrity.check_all', lambda: INTEGRITY)


def employee_in(document, employee_id):
    return next(e for e in document['employees'] if e['employeeId'] == f'EMP-{employee_id}')


def build(ids):
    """The export document only (build also returns the user message)."""
    return ReviewExport.build(ids, AUDITOR, now=NOW)[0]


# Export document
def test_single_export_follows_the_interface_spec():
    document, message = ReviewExport.build(['10041'], AUDITOR, now=NOW)
    assert message == 'Export complete: 1 employee, 2 reviews'
    assert document['exportId'] == 'EXP-20261206-143000'
    assert document['exportDate'] == '2026-12-06T14:30:00Z'
    assert document['exportedBy'] == 'Maaz Majeed'
    assert document['exportType'] == 'Single'
    noah = employee_in(document, 10041)
    assert (noah['employeeFirstName'], noah['employeeLastName']) == ('Noah', 'Turner')
    review = noah['reviews'][0]  # oldest first
    assert review['reviewId'] == 'REV-1' and review['cycleId'] == 'CYC-2'
    assert review['cycleName'] == 'spring 2027' and review['submissionDate'] == '2026-12-03'
    assert review['items'] == [{'itemQuestion': 'Overall feedback', 'itemRating': None,
                                'itemComment': 'Great teamwork'}]


def test_export_several_employees():
    document, message = ReviewExport.build(['10041', '10022'], AUDITOR, now=NOW)
    assert document['exportType'] == 'Selected' and len(document['employees']) == 2
    assert message == 'Export complete: 2 employees'


def test_export_all_leaves_out_employees_without_reviews():
    document, message = ReviewExport.build(None, AUDITOR, now=NOW)
    assert document['exportType'] == 'All'
    assert [e['employeeId'] for e in document['employees']] == ['EMP-10022', 'EMP-10041']
    assert message == 'Export complete: 2 employees (2 had no reviews)'


def test_open_reviewer_is_named_and_confidential_is_anonymous():
    noah = employee_in(build(['10041']), 10041)
    by_type = {r['cycleType']: r['reviewerName'] for r in noah['reviews']}
    assert by_type == {'Open': 'Emily Clark', 'Confidential': 'Anonymous'}
    submitted = [a for a in noah['auditTrail'] if a['auditAction'] == 'Submitted']
    assert [a['auditUser'] for a in submitted] == ['Emily Clark', 'Anonymous']


def test_integrity_status_is_included():
    olivia = employee_in(build(['10022']), 10022)
    assert olivia['reviews'][0]['reviewStatus'] == 'Tampered'
    noah = employee_in(build(['10041']), 10041)
    assert {r['reviewStatus'] for r in noah['reviews']} == {'Verified'}


def test_review_hash_changes_when_the_review_changes():
    review = employee_in(build(['10041']), 10041)['reviews'][0]
    assert len(review['reviewHash']) == 64
    assert review['reviewHash'] == ReviewExport.export_hash(review, 'EMP-10041', 'Great teamwork')
    assert review['reviewHash'] != ReviewExport.export_hash(review, 'EMP-10041', 'Edited text')


def test_audit_trail_has_only_real_events_and_ends_with_the_export():
    trail = employee_in(build(['10041']), 10041)['auditTrail']
    assert [a['auditAction'] for a in trail] == ['Submitted', 'Submitted', 'Exported']
    assert trail[-1] == {'auditAction': 'Exported', 'auditUser': 'Maaz Majeed',
                         'auditTimestamp': '2026-12-06T14:30:00Z'}


def test_no_reviews_to_export_is_rejected():
    with pytest.raises(ValueError, match='No reviews available to export'):
        ReviewExport.build(['10021'], AUDITOR, now=NOW)  # Emily has no submitted reviews


def test_no_selection_or_unknown_employee_is_rejected():
    with pytest.raises(ValueError, match='Please select at least one employee'):
        ReviewExport.build([], AUDITOR, now=NOW)
    with pytest.raises(ValueError, match='Employee not found'):
        ReviewExport.build(['99999'], AUDITOR, now=NOW)


# Page
def client_as(monkeypatch, person):
    monkeypatch.setattr('routes.export_routes.get_employeesID', lambda employee_id: person)
    monkeypatch.setattr('routes.export_routes.get_employees', lambda: EMPLOYEES)
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['reviewerID'] = person['employeeID']
        sess['role'] = person['role']
    return client


def test_page_requires_login():
    client = app.test_client()
    assert client.get('/export-audit').status_code == 401
    assert client.post('/export-audit', data={'scope': 'all'}).status_code == 401


def test_only_auditors_can_export(monkeypatch):
    client = client_as(monkeypatch, MANAGER)
    assert client.get('/export-audit').status_code == 403
    assert client.post('/export-audit', data={'scope': 'all'}).status_code == 403


def test_only_auditors_see_the_export_option(monkeypatch):
    monkeypatch.setattr('routes.login_routes.get_employees', lambda: EMPLOYEES)
    manager_menu = client_as(monkeypatch, MANAGER).get('/dashboard').get_data(as_text=True)
    auditor_menu = client_as(monkeypatch, AUDITOR).get('/dashboard').get_data(as_text=True)
    assert 'href="/export-audit"' not in manager_menu
    assert 'href="/export-audit"' in auditor_menu


def test_auditor_sees_the_employee_list(monkeypatch):
    html = client_as(monkeypatch, AUDITOR).get('/export-audit').get_data(as_text=True)
    assert 'Noah Turner' in html and 'Export all employees' in html


def test_export_downloads_one_json_file_with_a_message(monkeypatch):
    response = client_as(monkeypatch, AUDITOR).post(
        '/export-audit', data={'scope': 'selected', 'employeeID': ['10041', '10022']})
    assert response.status_code == 200
    assert response.mimetype == 'application/json'
    assert response.headers['Content-Disposition'].startswith('attachment; filename=review-audit-EXP-')
    assert response.headers['X-Export-Message'] == 'Export complete: 2 employees'
    document = json.loads(response.get_data(as_text=True))
    assert document['exportType'] == 'Selected' and len(document['employees']) == 2


def test_export_all_ignores_ticked_boxes(monkeypatch):
    response = client_as(monkeypatch, AUDITOR).post(
        '/export-audit', data={'scope': 'all', 'employeeID': '10041'})
    assert json.loads(response.get_data(as_text=True))['exportType'] == 'All'


def test_no_reviews_shows_message_and_no_file(monkeypatch):
    response = client_as(monkeypatch, AUDITOR).post(
        '/export-audit', data={'scope': 'selected', 'employeeID': '10021'},
        headers={'X-Requested-With': 'fetch'})
    assert response.status_code == 400
    assert response.get_data(as_text=True) == 'No reviews available to export'
    assert 'Content-Disposition' not in response.headers


def test_nothing_selected_shows_error_and_keeps_the_form(monkeypatch):
    response = client_as(monkeypatch, AUDITOR).post('/export-audit', data={'scope': 'selected'})
    assert response.status_code == 400
    assert 'Please select at least one employee' in response.get_data(as_text=True)


def test_unknown_employee_keeps_ticked_boxes(monkeypatch):
    response = client_as(monkeypatch, AUDITOR).post(
        '/export-audit', data={'scope': 'selected', 'employeeID': ['10041', '99999']})
    html = response.get_data(as_text=True)
    assert response.status_code == 400 and 'Employee not found' in html
    assert re.search(r'value="10041"\s+checked', html)
    assert not re.search(r'value="10022"\s+checked', html)
