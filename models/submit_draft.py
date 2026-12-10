# Author: Branson Jamanram
# Description: Uses functions that allow the user to save a review as a draft, edit it later,
# see their own drafts, and submit a draft.
# Fixes by Maaz Majeed (PR #19 review): return the new draft's ID, only the owner can open or
# change a draft, block submitting after the period's deadline or a duplicate review, and
# return a status code with each message so the page can show errors.

from datetime import date
from models.db import Database

DRAFT = "In Progress"      # status stored for a draft
SUBMITTED = "Submitted"
REVIEW_TYPES = ("open", "confidential")


class submit_draft:

    # All drafts written by this reviewer, newest first, with the employee and period names
    @staticmethod
    def display_draft(reviewerID):
        """reviewerID: the logged-in reviewer. Returns: list of dicts, one per draft."""
        return Database.get_instance().query(
            'SELECT r.reviewID, r.employeeID, r.periodID, r.feedback, r.reviewType, '
            'CONCAT(e.firstName, " ", e.lastName) AS employeeName, p.periodName '
            'FROM SubmitReview r '
            'LEFT JOIN Employees e ON e.employeeID = r.employeeID '
            'LEFT JOIN ReviewPeriods p ON p.periodID = r.periodID '
            'WHERE r.reviewerID = %s '
            'AND r.status = %s '
            'ORDER BY r.reviewID DESC',
            (reviewerID, DRAFT))

    # One draft, only if this reviewer wrote it and it is still a draft
    @staticmethod
    def get_draft(reviewID, reviewerID):
        """Returns: dict for the draft, or None if it is not this reviewer's draft."""
        rows = Database.get_instance().query(
            'SELECT reviewID, employeeID, periodID, feedback, reviewType '
            'FROM SubmitReview '
            'WHERE reviewID = %s '
            'AND reviewerID = %s '
            'AND status = %s ',
            (reviewID, reviewerID, DRAFT))
        return rows[0] if rows else None

    # Submit a draft: it becomes a submitted review (no longer a draft)
    @staticmethod
    def edit_draft(reviewID, reviewerID, periodID, feedback):
        """Returns: (message, status code)."""
        if reviewID is None:
            return "You cannot submit this review", 400
        if not feedback:
            return "Please complete all review fields", 400

        draft = submit_draft.get_draft(reviewID, reviewerID)
        if draft is None:
            return "You cannot edit this review", 403
        periodID = periodID or draft['periodID']

        # A draft cannot be submitted after its review period's deadline
        period = Database.get_instance().query(
            'SELECT deadlineDate FROM ReviewPeriods WHERE periodID = %s', (periodID,))
        if not period or period[0]['deadlineDate'] < date.today():
            return "This review period has closed", 400

        # Same rule as a direct submit: one submitted review per employee, period and type
        duplicate = Database.get_instance().query(
            'SELECT reviewID FROM SubmitReview '
            'WHERE reviewerID = %s AND employeeID = %s AND periodID = %s '
            'AND reviewType = %s AND status = %s',
            (reviewerID, draft['employeeID'], periodID, draft['reviewType'], SUBMITTED))
        if duplicate:
            return "Duplicate reviews are not allowed", 409

        Database.get_instance().execute(
            'UPDATE SubmitReview '
            'SET feedback = %s, periodID = %s, submissionDate = %s, status = %s '
            'WHERE reviewID = %s '
            'AND reviewerID = %s '
            'AND status = %s ',
            (feedback, periodID, date.today(), SUBMITTED, reviewID, reviewerID, DRAFT))
        return "Review was submitted", 200

    # Save the review as a draft: a new draft, or an update of the reviewer's own draft
    @staticmethod
    def save_draft(reviewID, reviewerID, employeeID, periodID, feedback, reviewType):
        """Returns: (message, status code, draft reviewID or None)."""
        if not employeeID or not periodID or not feedback or reviewType not in REVIEW_TYPES:
            return "Please complete all review fields", 400, None

        if reviewID is None:
            new_id = Database.get_instance().insert(
                'INSERT INTO SubmitReview (reviewerID, employeeID, periodID, feedback, status, reviewType, submissionDate) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s)',
                (reviewerID, employeeID, periodID, feedback, DRAFT, reviewType, date.today()))
            return "Draft saved", 200, new_id

        changed = Database.get_instance().execute(
            'UPDATE SubmitReview '
            'SET employeeID = %s, periodID = %s, reviewType = %s, feedback = %s, submissionDate = %s '
            'WHERE reviewID = %s '
            'AND reviewerID = %s '
            'AND status = %s ',
            (employeeID, periodID, reviewType, feedback, date.today(), reviewID, reviewerID, DRAFT))
        if changed == 0:
            return "You cannot edit this review", 403, None
        return "Draft saved", 200, int(reviewID)
