# Author: Branson Jamanram
# Description: Uses two functions that allow the user to edit a draft and submit it into the model
# Or save the draft and edit it later


from datetime import date
from models.db import Database

class submit_draft:

    @staticmethod
    def display_draft(reviewerID):
        message = Database.get_instance().query(
            'SELECT reviewID, employeeID, periodID, feedback, reviewType '
            'FROM SubmitReview '
            'WHERE reviewerID = %s '
            'AND status = %s ',
            (reviewerID, "In Progress"))
            
        return message


    # If a review is in progress, you are allowed to edit the draft and submit it
    @staticmethod
    def edit_draft(reviewID, reviewerID, periodID, feedback):
        if reviewID is not None:
            message = Database.get_instance().execute(
                'UPDATE SubmitReview '
                'SET feedback = %s, periodID = %s, submissionDate = %s, status = %s ' 
                'WHERE reviewID = %s '
                'AND reviewerID = %s '
                'AND status = %s ',
                (feedback, periodID, date.today(), "Submitted", reviewID, reviewerID, "In Progress"))
            
            if message == 0:
                return "You cannot edit this review"
            

            return "Review is now submitted"
        
        else:
            return "You cannot submit this review"

    # Allows the user to save the review as a draft
    @staticmethod
    def save_draft(reviewID, reviewerID, employeeID, periodID, feedback, reviewType):
        if reviewID is None:

            Database.get_instance().execute(
            'INSERT INTO SubmitReview (reviewerID, employeeID, periodID, feedback, status, reviewType, submissionDate) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s)',
            (reviewerID, employeeID, periodID, feedback, "In Progress", reviewType, date.today()))

        else:

            message = Database.get_instance().execute(
            'UPDATE SubmitReview '
            'SET feedback = %s, periodID = %s, status = %s ' 
            'WHERE reviewID = %s '
            'AND reviewerID = %s '
            'AND status = %s ',
            (feedback, periodID, "In Progress", reviewID, reviewerID, "In Progress"))

            if message == 0:
                return "You cannot edit this review"
            
        
        return "Review is now saved as a draft"

