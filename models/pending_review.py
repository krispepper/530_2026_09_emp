# Purpose: Review deadlines - for each review period, the colleagues the logged-in user has to
# review, the status of each review (Pending or Submitted) and the time left before the deadline.
# A review is pending until it has status "Submitted" ("In Progress" still counts as pending).
# Author: Maaz Majeed
from datetime import date
from models.db import Database

# Roles that write and receive performance reviews. Auditors and Admins check the reviews instead.
REVIEW_ROLES = ('Manager', 'Employee')
PENDING, SUBMITTED = 'Pending', 'Submitted'


class PendingReviews:

    @staticmethod
    def deadline_status(start_date, deadline_date, today=None):
        """Short label for where a period is compared with today.

        Returns: 'Not open yet', 'N days left', '1 day left', 'Due today' or 'Missed'.
        """
        today = today or date.today()
        if today < start_date:
            return 'Not open yet'
        days_left = (deadline_date - today).days
        if days_left < 0:
            return 'Missed'
        if days_left == 0:
            return 'Due today'
        if days_left == 1:
            return '1 day left'
        return f'{days_left} days left'

    @staticmethod
    def for_reviewer(reviewer_id, period_id=None, today=None):
        """Reviews assigned to one reviewer, grouped by review period.

        reviewer_id: the logged-in employee's ID.
        period_id: one period to show (open or closed). None shows every period whose
                   deadline has not passed yet.
        Returns: list of dicts (periodID, periodName, startDate, deadlineDate,
                 isConfidential, status, reviews, pendingCount), soonest deadline first.
                 reviews is a list of dicts (employeeID, employeeName, role, status,
                 submittedOn); status is Pending or Submitted.
        """
        today = today or date.today()
        if period_id is None:
            period_filter, filter_value = 'p.deadlineDate >= %s', today
        else:
            period_filter, filter_value = 'p.periodID = %s', period_id

        db = Database.get_instance()
        periods = db.query(
            'SELECT p.periodID, p.periodName, p.startDate, p.deadlineDate, p.isConfidential '
            'FROM ReviewPeriods p WHERE ' + period_filter +
            ' ORDER BY p.deadlineDate, p.periodID', (filter_value,))

        # Every colleague in every period, with the date this reviewer submitted their review
        # (NULL while it is still pending; drafts do not count as submitted).
        rows = db.query(
            'SELECT p.periodID, e.employeeID, e.role, '
            'CONCAT(e.firstName, " ", e.lastName) AS employeeName, '
            '(SELECT MAX(r.submissionDate) FROM SubmitReview r '
            'WHERE r.reviewerID = %s AND r.employeeID = e.employeeID '
            'AND r.periodID = p.periodID AND r.status = %s) AS submittedOn '
            'FROM ReviewPeriods p '
            'JOIN Employees e ON e.employeeID <> %s AND e.role IN (%s, %s) '
            'WHERE ' + period_filter + ' '
            'ORDER BY p.periodID, e.lastName, e.firstName',
            (reviewer_id, SUBMITTED, reviewer_id, *REVIEW_ROLES, filter_value))

        result = []
        for period in periods:
            reviews = [{'employeeID': row['employeeID'],
                        'employeeName': row['employeeName'],
                        'role': row['role'],
                        'status': SUBMITTED if row['submittedOn'] else PENDING,
                        'submittedOn': row['submittedOn']}
                       for row in rows if row['periodID'] == period['periodID']]
            result.append({
                'periodID': period['periodID'],
                'periodName': period['periodName'],
                'startDate': period['startDate'],
                'deadlineDate': period['deadlineDate'],
                'isConfidential': bool(period['isConfidential']),
                'status': PendingReviews.deadline_status(
                    period['startDate'], period['deadlineDate'], today),
                'reviews': reviews,
                'pendingCount': sum(1 for review in reviews if review['status'] == PENDING),
            })
        return result
