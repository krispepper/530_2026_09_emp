# Author: Branson Jamanram
# Description: Submitting and editing a draft page
# Fixes by Maaz Majeed (PR #19 review): save-draft returns JSON with the draft's ID, and errors
# come back with a status code so the page shows them as errors.

from flask import Blueprint, jsonify, request, session, render_template
from models.submit_draft import submit_draft

submit_draft_bp = Blueprint('submit_draft', __name__)


# My Drafts page: lists the logged-in reviewer's own drafts so they can continue editing them
@submit_draft_bp.route('/display-draft', methods = ['GET'])
def display_draft_page():

    reviewer_id = session.get('reviewerID')

    if reviewer_id is None:
        return 'Please select your name on the login page first', 401

    draft = submit_draft.display_draft(reviewer_id)

    return render_template("display-draft.html", draft = draft)


# Submit a draft: the draft becomes a submitted review (blocked after the period's deadline)
@submit_draft_bp.route('/edit-draft', methods = ['POST'])
def edit_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    feedback = request.form.get('feedback')
    reviewer_id = session.get('reviewerID')

    if reviewer_id is None:
        return 'Please select your name on the login page first', 401

    message, status = submit_draft.edit_draft(review_id, reviewer_id, period_id, feedback)
    return message, status


# Save draft: creates a new draft, or updates the reviewer's own draft; returns its ID as JSON
@submit_draft_bp.route('/save-draft', methods = ['POST'])
def save_draft_page():

    review_id = request.form.get('reviewID') or None
    period_id = request.form.get('periodID')
    employee_id = request.form.get('employeeID')
    feedback = request.form.get('feedback')
    reviewer_id = session.get('reviewerID')
    reviewType = request.form.get('reviewType', '').lower()

    if reviewer_id is None:
        return jsonify(message='Please select your name on the login page first'), 401

    message, status, draft_id = submit_draft.save_draft(
        review_id, reviewer_id, employee_id, period_id, feedback, reviewType)
    return jsonify(message=message, reviewID=draft_id), status
