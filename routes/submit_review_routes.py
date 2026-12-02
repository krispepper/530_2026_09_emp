# Purpose: Routes for submitting open and confidential performance reviews.
# Author: Branson Jamanram
from flask import Blueprint, render_template, request, session
from models.confidential_review import confidential_review
from models.employee import get_employees
from models.open_review import open_review
from models.review_period import ReviewPeriod

submit_review_bp = Blueprint('submit_review', __name__)


@submit_review_bp.route('/submit-reviews')
def open_review_page():
    return render_template('submit_review.html', employees=get_employees(),
                           periods=ReviewPeriod.get_all())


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
        return open_review.submit_open(review_id, reviewer_id, employee_id,
                                       period_id, feedback, 'Submitted')
    if review_type == 'confidential':
        return confidential_review.submit_confidential(
            review_id, reviewer_id, employee_id, period_id, feedback, 'Submitted')
    return 'Please choose an open or confidential review', 400
