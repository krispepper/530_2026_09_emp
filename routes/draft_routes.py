# Author: Branson Jamanram
# Description: Submitting and editing a draft page 

from flask import Blueprint, request, session, render_template
from models.submit_draft import submit_draft

submit_draft_bp = Blueprint('submit_draft', __name__)


@submit_draft_bp.route('/display-draft', methods = ['POST'])
def display_draft_page():

    reviewer_id = session.get('reviewerID')
    
    if reviewer_id is None:
        return 'Please select your name on the login page first', 401

    draft = submit_draft.display_draft(reviewer_id)

    return render_template("display-draft.html", draft = draft)



@submit_draft_bp.route('/edit-draft', methods = ['POST'])
def edit_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    feedback = request.form.get('feedback')
    reviewer_id = session.get('reviewerID')

    if reviewer_id is None:
        return 'Please select your name on the login page first', 401

    return submit_draft.edit_draft(review_id, reviewer_id, period_id, feedback)


@submit_draft_bp.route('/save-draft', methods = ['POST'])
def save_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    employee_id = request.form.get('employeeID')
    feedback = request.form.get('feedback')
    reviewer_id = session.get('reviewerID')
    reviewType = request.form.get('reviewType')


    if reviewer_id is None:
        return 'Please select your name on the login page first', 401


    return submit_draft.save_draft(review_id, reviewer_id, employee_id, period_id, feedback, reviewType)

