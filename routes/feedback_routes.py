# Purpose: "My feedback" page - shows the logged-in employee the reviews written about them
# for a chosen review period (controller only, no SQL here).
# Author: Maaz Majeed
from flask import Blueprint, abort, render_template, request, session
from models.employee import get_employees
from models.review_period import ReviewPeriod
from models.review_visibility import ReviewVisibility

feedback_bp = Blueprint('feedback', __name__)


def _logged_in_employee():
    employee_id = session.get('reviewerID')
    if employee_id is None:
        abort(401)
    return employee_id


# My feedback page: pick a review period and see the reviews received in it
@feedback_bp.route('/feedback')
def my_feedback():
    employee_id = _logged_in_employee()
    selected_period = request.args.get('periodID')
    feedback = ReviewVisibility.received_by(employee_id, selected_period) if selected_period else []
    return render_template('feedback.html', periods=ReviewPeriod.get_all(),
                           selected_period=selected_period, feedback=feedback)


@feedback_bp.route('/employee-reviews')
def employee_reviews():
    _logged_in_employee()
    employees = get_employees()
    selected_employee = request.args.get('employeeID')
    reviews = (ReviewVisibility.submitted_for_employee(selected_employee)
               if selected_employee else [])
    requested_review_id = request.args.get('reviewID')
    selected_review = next(
        (review for review in reviews
         if str(review['reviewID']) == str(requested_review_id)), None)
    return render_template('employee_reviews.html', employees=employees,
                           selected_employee=selected_employee, reviews=reviews,
                           selected_review=selected_review)


@feedback_bp.route('/feedback-given')
def feedback_given():
    reviewer_id = _logged_in_employee()
    reviews = ReviewVisibility.submitted_by(reviewer_id)
    return render_template('feedback_given.html', reviews=reviews)
