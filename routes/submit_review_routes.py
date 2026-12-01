# Author: Branson Jamanram
# Description: The python flask code for submitting open reviews
# Checks all the cases where a review can be submitted

from flask import Blueprint, render_template, request, session
from models.open_review import open_review
from models.confidential_review import confidential_review
from models.employee import (get_employees, get_employeesID)
from models.review_period import ReviewPeriod


submit_review_bp = Blueprint('submit_review', __name__)


@submit_review_bp.route("/submit-reviews")
def openReview_page():

    employees = get_employees()
    periods = ReviewPeriod.get_all()

    return render_template("submit_review.html", employees = employees, periods = periods)
    

@submit_review_bp.route("/submitOpen", methods = ['POST'])
def submitReview_page():
    
    reviewID = request.form['reviewID']
    reviewerID = session.get('reviewerID')

    # No reviewer in the session means the user skipped the login page
    if reviewerID is None:
        return "Please select your name on the login page first", 401

    employeeID = request.form['employeeID']
    periodID = request.form['periodID']
    reviewType = request.form['reviewType']
    feedback = request.form['feedback']
    status = request.form['status']

    if reviewID == "":
        reviewID = None


    if reviewType == "open":
        message = open_review.submit_open(reviewID, reviewerID, employeeID, periodID, feedback, "Submitted")
        return message

    if reviewType == "confidential":
        message = confidential_review.submit_confidential(reviewID, reviewerID, employeeID, periodID, feedback, "Submitted")
        return message

    return "Please choose an open or confidential review", 400