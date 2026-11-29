# Purpose: "My feedback" page - shows the logged-in employee the reviews written about them
# for a chosen review period (controller only, no SQL here).
# Author: Maaz Majeed
from flask import Blueprint, redirect, render_template, request, session
from models.review_period import ReviewPeriod
from models.review_visibility import ReviewVisibility

feedback_bp = Blueprint('feedback', __name__)


# My feedback page: pick a review period and see the reviews received in it
@feedback_bp.route('/feedback')
def my_feedback():
    employee_id = session.get('reviewerID')  # set by the login page
    if employee_id is None:
        return redirect('/')
    selected_period = request.args.get('periodID')
    feedback = ReviewVisibility.received_by(employee_id, selected_period) if selected_period else []
    return render_template('feedback.html', periods=ReviewPeriod.get_all(),
                           selected_period=selected_period, feedback=feedback)
