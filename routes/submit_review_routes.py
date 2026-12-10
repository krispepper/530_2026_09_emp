# Purpose: Routes for submitting open and confidential performance reviews.
# Author: Branson Jamanram
# Fixes by Maaz Majeed (PR #19 review): reopen a saved draft in the form, and return
# "Duplicate reviews are not allowed" as an error so the page does not show it as saved.
from flask import Blueprint, render_template, request, session
from models.confidential_review import confidential_review
from models.employee import get_employees
from models.open_review import open_review
from models.review_period import ReviewPeriod
from models.submit_draft import submit_draft

submit_review_bp = Blueprint('submit_review', __name__)

DUPLICATE = 'Duplicate reviews are not allowed'


# Submit a Review page: the review form; ?reviewID=<id> reopens one of the reviewer's own drafts
@submit_review_bp.route('/submit-reviews')
def open_review_page():
    draft = None
    review_id = request.args.get('reviewID', type=int)
    reviewer_id = session.get('reviewerID')
    if review_id and reviewer_id is not None:
        draft = submit_draft.get_draft(review_id, reviewer_id)
    return render_template('submit_review.html', employees=get_employees(),
                           periods=ReviewPeriod.get_all(), draft=draft)


# Review form submit: saves an open or confidential review as Submitted
@submit_review_bp.route('/submitOpen', methods=['POST'])
def submit_review_page():
    reviewer_id = session.get('reviewerID')
    if reviewer_id is None:
        return 'Please select your name on the login page first', 401

    review_id = request.form.get('reviewID') or None
    employee_id = request.form.get('employeeID')
    period_id = request.form.get('periodID')
    review_type = request.form.get('reviewType', '').lower()
    feedback = request.form.get('feedback')

    if not employee_id or not period_id or not feedback:
        return 'Please complete all review fields', 400

    if review_type == 'open':
        result = open_review.submit_open(review_id, reviewer_id, employee_id,
                                         period_id, feedback, 'Submitted')
    elif review_type == 'confidential':
        result = confidential_review.submit_confidential(
            review_id, reviewer_id, employee_id, period_id, feedback, 'Submitted')
    else:
        return 'Please choose an open or confidential review', 400

    if result == DUPLICATE:
        return result, 409
    if result != 'Submitted':
        return result, 400
    return result
