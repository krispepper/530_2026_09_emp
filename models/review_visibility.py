# Purpose: Review visibility rules - which submitted reviews an employee can see, and
# hiding the reviewer's name on confidential reviews (shown as "Anonymous").
# Author: Maaz Majeed
from models.db import Database

ANONYMOUS = 'Anonymous'
_TYPE_NAMES = {'open': 'Open', 'confidential': 'Confidential'}


class ReviewVisibility:

    @staticmethod
    def _query_reviews(employee_id=None, period_id=None, reviewer_id=None):
        """Query SubmitReview while excluding confidential reviewer identity."""
        sql = (
            'SELECT r.reviewID, r.employeeID, r.periodID, r.reviewType, r.feedback, '
            'r.submissionDate, r.status, '
            'CONCAT(target.firstName, " ", target.lastName) AS employeeName, '
            'period.periodName, '
            'CASE WHEN LOWER(r.reviewType) = %s THEN %s '
            'ELSE CONCAT(reviewer.firstName, " ", reviewer.lastName) END AS reviewerName '
            'FROM SubmitReview r '
            'LEFT JOIN Employees target ON target.employeeID = r.employeeID '
            'LEFT JOIN Employees reviewer ON reviewer.employeeID = r.reviewerID '
            'AND LOWER(r.reviewType) <> %s '
            'LEFT JOIN ReviewPeriods period ON period.periodID = r.periodID '
            'WHERE r.status = %s'
        )
        params = ['confidential', ANONYMOUS, 'confidential', 'Submitted']
        if employee_id is not None:
            sql += ' AND r.employeeID = %s'
            params.append(employee_id)
        if period_id is not None:
            sql += ' AND r.periodID = %s'
            params.append(period_id)
        if reviewer_id is not None:
            sql += ' AND r.reviewerID = %s'
            params.append(reviewer_id)
        sql += ' ORDER BY r.submissionDate DESC, r.reviewID DESC'

        reviews = Database.get_instance().query(sql, tuple(params))
        for review in reviews:
            raw_type = str(review.get('reviewType', '')).lower()
            review['reviewType'] = _TYPE_NAMES.get(raw_type, raw_type.title())
            if raw_type == 'confidential':
                review['reviewerName'] = ANONYMOUS
                review.pop('reviewerID', None)
        return reviews

    @staticmethod
    def received_by(employee_id, period_id=None):
        """Return submitted reviews about one employee, optionally for one period."""
        return ReviewVisibility._query_reviews(employee_id=employee_id,
                                               period_id=period_id)

    @staticmethod
    def submitted_for_employee(employee_id):
        """Return all submitted reviews about an employee, newest first."""
        return ReviewVisibility._query_reviews(employee_id=employee_id)

    @staticmethod
    def submitted_by(reviewer_id):
        """Return all submitted reviews written by one reviewer."""
        return ReviewVisibility._query_reviews(reviewer_id=reviewer_id)
