# Purpose: "Review deadlines" page - shows the logged-in user the reviews assigned to them in
# each review period, their status (Pending or Submitted) and the deadline
# (controller only, no SQL here).
# Author: Maaz Majeed
from flask import Blueprint, abort, render_template, request, session
from models.employee import get_employeesID
from models.pending_review import REVIEW_ROLES, PendingReviews
from models.review_period import ReviewPeriod

deadline_bp = Blueprint('deadline', __name__)


# Review deadlines page: every period up to its deadline (or one chosen period), with the
# status of each assigned review and the time left
@deadline_bp.route('/pending-reviews')
def pending_reviews():
    reviewer_id = session.get('reviewerID')
    if reviewer_id is None:
        abort(401)

    # Role comes from the database, so it is always the employee's current role.
    employee = get_employeesID(reviewer_id)
    if employee is None:
        abort(401)

    selected_period = request.args.get('periodID', type=int)
    writes_reviews = employee['role'] in REVIEW_ROLES
    periods = (PendingReviews.for_reviewer(reviewer_id, selected_period)
               if writes_reviews else [])
    total_pending = sum(period['pendingCount'] for period in periods)
    return render_template('pending_reviews.html', employee=employee,
                           all_periods=ReviewPeriod.get_all(),
                           selected_period=selected_period, periods=periods,
                           writes_reviews=writes_reviews, total_pending=total_pending)
