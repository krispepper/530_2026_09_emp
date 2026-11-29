# Purpose: Review visibility rules - which submitted reviews an employee can see, and
# hiding the reviewer's name on confidential reviews (shown as "Anonymous").
# Author: Maaz Majeed
from models.db import Database
from models.review_integrity import REVIEW_TABLES

ANONYMOUS = 'Anonymous'


class ReviewVisibility:

    @staticmethod
    def _hide_confidential_reviewer(review):
        """Remove anything that identifies the reviewer of a confidential review.

        review: dict with reviewType, reviewerID and reviewerName.
        Returns: the same dict, with reviewerName "Anonymous" and no reviewerID if confidential.
        """
        if review['reviewType'] == 'Confidential':
            review['reviewerName'] = ANONYMOUS
            review.pop('reviewerID', None)
        return review

    @staticmethod
    def received_by(employee_id, period_id):
        """Submitted reviews written about one employee in one review period.

        employee_id: int or str, the employee the reviews are about.
        period_id: int or str, the review period.
        Returns: list of dicts (reviewType, reviewID, reviewerName, submissionDate, status, feedback),
        newest first. Drafts are never included. Confidential reviewers show as "Anonymous".
        """
        reviews = []
        for review_type, table in REVIEW_TABLES.items():
            rows = Database.get_instance().query(
                f'SELECT r.reviewID, r.reviewerID, r.feedback, r.submissionDate, r.status, '
                f'CONCAT(e.firstName, " ", e.lastName) AS reviewerName '
                f'FROM {table} r LEFT JOIN Employees e ON e.employeeID = r.reviewerID '
                f'WHERE r.employeeID = %s AND r.periodID = %s AND r.status = %s',
                (employee_id, period_id, 'Submitted'))
            for row in rows:
                row['reviewType'] = review_type
                reviews.append(ReviewVisibility._hide_confidential_reviewer(row))
        return sorted(reviews, key=lambda r: r['submissionDate'], reverse=True)
