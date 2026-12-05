# Author: Branson Jamanram
# Description: Submitting and editing a draft page 


from flask import Blueprint, request
from models.review_period import ReviewPeriod
from models.submit_draft import submit_draft


submit_draft_bp = Blueprint('submit_draft', __name__)


@submit_draft_bp.route('/edit-draft', methods = ['POST'])
def edit_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    feedback = request.form.get('feedback')
    status = request.form.get('status')

    return submit_draft.edit_draft(review_ID, feedback, period_ID, status)


@submit_draft_bp.route('/save-draft', methods = ['POST'])
def save_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    feedback = request.form.get('feedback')
    status = request.form.get('status')

    return submit_draft.save_draft(review_ID, feedback, period_ID, status)

