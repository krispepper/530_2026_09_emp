# Purpose: Pending reviews - which colleagues the logged-in user still has to review in each
# review period, and how much time is left before the period's deadline.
# A review is pending until it has status "Submitted" ("In Progress" still counts as pending).
# Author: Maaz Majeed
from datetime import date
from models.db import Database

# Roles that write and receive performance reviews. Auditors check the reviews instead.
REVIEW_ROLES = ('Manager', 'Employee')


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
        """Pending reviews for one reviewer, grouped by review period.

        reviewer_id: the logged-in employee's ID.
        period_id: one period to show (open or closed). None shows every period whose
                   deadline has not passed yet.
        Returns: list of dicts (periodID, periodName, startDate, deadlineDate,
                 isConfidential, status, pending), soonest deadline first.
                 pending is a list of dicts (employeeID, employeeName, role).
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

        # Every colleague in every period, minus the ones this reviewer already submitted.
        rows = db.query(
            'SELECT p.periodID, e.employeeID, e.role, '
            'CONCAT(e.firstName, " ", e.lastName) AS employeeName '
            'FROM ReviewPeriods p '
            'JOIN Employees e ON e.employeeID <> %s AND e.role IN (%s, %s) '
            'WHERE ' + period_filter + ' '
            'AND NOT EXISTS (SELECT 1 FROM SubmitReview r '
            'WHERE r.reviewerID = %s AND r.employeeID = e.employeeID '
            'AND r.periodID = p.periodID AND r.status = %s) '
            'ORDER BY p.periodID, e.lastName, e.firstName',
            (reviewer_id, *REVIEW_ROLES, filter_value, reviewer_id, 'Submitted'))

        result = []
        for period in periods:
            result.append({
                'periodID': period['periodID'],
                'periodName': period['periodName'],
                'startDate': period['startDate'],
                'deadlineDate': period['deadlineDate'],
                'isConfidential': bool(period['isConfidential']),
                'status': PendingReviews.deadline_status(
                    period['startDate'], period['deadlineDate'], today),
                'pending': [{'employeeID': row['employeeID'],
                             'employeeName': row['employeeName'],
                             'role': row['role']}
                            for row in rows if row['periodID'] == period['periodID']],
            })
        return result
