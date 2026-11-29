# Author: Branson Jamanram
# Description: Python flask code for submitting confidential reviews
# It calls the function from the model where the author name is hidden and can submit


from flask import Blueprint, request
from models.confidential_review import confidential_review


submit_confidential_bp = Blueprint('submit_confidential', __name__)

@submit_confidential_bp.route("/submit-reviews")
def openReview_page():

    employees = get_employees()
    periods = ReviewPeriod.get_all()

    return render_template("submit_review.html", employees = employees, periods = periods)


@submit_confidential_bp.route("/submitConfidential", methods = ['POST'])
def submitReview_page():
    
    reviewID = request.form['reviewID']
    reviewerID = session.get('reviewerID')

    if reviewerID is None:
        return "Please select your name on the login page first", 401

    message = confidential_review.submit_confidential(reviewID, reviewerID, employeeID, periodID, feedback, "Submitted")

    return message

# ** This function has not been implemented yet **

# @submit_confidential_bp.route("/deleteInProgress", methods = ['POST'])
# def delete_in_Progress_page():

#     reviewID = request.form['reviewID']
#     message = confidential_review.delete(reviewID, None)
#     return message
