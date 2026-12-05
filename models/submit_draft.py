# Author: Branson Jamanram
# Description: Uses two functions that allow the user to edit a draft and submit it into the model
# Or save the draft and edit it later


from datetime import date
from models.db import Database

class submit_draft:


    # If a review is in progress, you are allowed to edit the draft and submit it
    @staticmethod
    def edit_draft(reviewID, feedback, periodID, status):
        if reviewID is not None and status == "In Progress":
            Database.get_instance().execute(
                'UPDATE SubmitReview '
                'SET feedback = %s, periodID = %s, submissionDate = %s, status = %s ' 
                'WHERE reviewID = %s ',
                (feedback, periodID, date.today(), "Submitted", reviewID))
            
            return "Review is now submitted"
        
        else:
            return "You cannot submit this review"

    # Allows the user to save the review as a draft
    @staticmethod
    def save_draft(reviewID, feedback, periodID, status):
        if reviewID is not None and status == "In Progress":
            Database.get_instance().execute(
                'UPDATE SubmitReview '
                'SET feedback = %s, periodID = %s, status = %s ' 
                'WHERE reviewID = %s ',
                (feedback, periodID, "In Progress", reviewID))
            
            return "Review is now saved as a draft"
        
        else:
            return "You cannot save this draft"

