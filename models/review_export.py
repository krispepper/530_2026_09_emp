# Purpose: Builds the review audit export (Objective 6) for one, selected or all employees,
# following the interface specification (one JSON document for all included employees).
# Confidential reviewers are always "Anonymous" (same rules as ReviewVisibility), and each
# review carries its integrity check result (ReviewIntegrity).
# Author: Maaz Majeed
import hashlib
from datetime import datetime, timezone

from models.employee import get_employees
from models.review_integrity import ReviewIntegrity
from models.review_visibility import ReviewVisibility

SINGLE, SELECTED, ALL = 'Single', 'Selected', 'All'
# Reviews have one feedback text and no rating yet, so it is sent as one review item.
ITEM_QUESTION = 'Overall feedback'


class ReviewExport:

    @staticmethod
    def export_hash(review, employee_id, feedback):
        """SHA-256 of the exported review fields, so the receiver can check what it got.

        Built only from values that are in the file (never the reviewer's ID), so it
        cannot be used to work out who wrote a confidential review.
        Returns: str, 64-character hex digest.
        """
        values = [review[key] for key in ('reviewId', 'cycleId', 'cycleType',
                                          'reviewerName', 'submissionDate')]
        content = '|'.join(str(value) for value in values + [employee_id, feedback])
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    @staticmethod
    def _review(row, integrity):
        review = {
            'reviewId': f"REV-{row['reviewID']}",
            'cycleId': f"CYC-{row['periodID']}",
            'cycleName': row['periodName'],
            'cycleType': row['reviewType'],  # Open / Confidential
            'reviewerName': row['reviewerName'],  # "Anonymous" when confidential
            'submissionDate': row['submissionDate'].isoformat(),
            'reviewStatus': integrity.get((row['reviewType'], row['reviewID']), 'Submitted'),
        }
        review['reviewHash'] = ReviewExport.export_hash(
            review, f"EMP-{row['employeeID']}", row['feedback'])
        review['items'] = [{'itemQuestion': ITEM_QUESTION, 'itemRating': None,
                            'itemComment': row['feedback']}]
        return review

    @staticmethod
    def summary(exported_employees, skipped):
        """User message after an export, e.g. "Export complete: 1 employee, 2 reviews" or
        "Export complete: 15 employees (5 had no reviews)".

        exported_employees: list of exported employee dicts (each with a reviews list).
        skipped: int, how many selected employees had no submitted reviews.
        Returns: str.
        """
        if len(exported_employees) == 1:
            count = len(exported_employees[0]['reviews'])
            message = f"Export complete: 1 employee, {count} review{'' if count == 1 else 's'}"
        else:
            message = f'Export complete: {len(exported_employees)} employees'
        if skipped:
            message += f' ({skipped} had no reviews)'
        return message

    @staticmethod
    def build(employee_ids, exported_by, now=None):
        """Build the export document.

        employee_ids: list of employee IDs, or None for all employees.
        exported_by: dict of the auditor running the export (firstName, lastName).
        now: datetime of the export (UTC); defaults to the current time.
        Returns: (document, message) - document is a dict in the interface specification's
                 format with only the employees that have submitted reviews; message is the
                 "Export complete: ..." text for the user.
        Raises: ValueError if no employees are selected, an ID is unknown, or none of the
                selected employees has a submitted review.
        """
        now = now or datetime.now(timezone.utc)
        employees = get_employees()
        if employee_ids is not None:
            wanted = [str(employee_id) for employee_id in employee_ids]
            if not wanted:
                raise ValueError('Please select at least one employee')
            known = {str(e['employeeID']) for e in employees}
            if any(employee_id not in known for employee_id in wanted):
                raise ValueError('Employee not found')
            employees = [e for e in employees if str(e['employeeID']) in wanted]

        export_type = ALL if employee_ids is None else (SINGLE if len(employees) == 1 else SELECTED)
        export_date = now.strftime('%Y-%m-%dT%H:%M:%SZ')
        auditor = f"{exported_by['firstName']} {exported_by['lastName']}"

        # Integrity result of every submitted review: {(reviewType, reviewID): status}
        integrity = {(r['reviewType'], r['reviewID']): r['status']
                     for r in ReviewIntegrity.check_all()}

        exported_employees = []
        skipped = 0
        for employee in employees:
            rows = ReviewVisibility.submitted_for_employee(employee['employeeID'])
            if not rows:
                skipped += 1  # only employees with submitted reviews go in the file
                continue
            rows = sorted(rows, key=lambda row: (row['submissionDate'], row['reviewID']))
            # Only events the system really records: submissions and this export.
            audit_trail = [{'auditAction': 'Submitted', 'auditUser': row['reviewerName'],
                            'auditTimestamp': row['submissionDate'].isoformat()}
                           for row in rows]
            audit_trail.append({'auditAction': 'Exported', 'auditUser': auditor,
                                'auditTimestamp': export_date})
            exported_employees.append({
                'employeeId': f"EMP-{employee['employeeID']}",
                'employeeFirstName': employee['firstName'],
                'employeeLastName': employee['lastName'],
                'department': None,  # not stored in the Employees table
                'reviews': [ReviewExport._review(row, integrity) for row in rows],
                'auditTrail': audit_trail,
            })

        if not exported_employees:
            raise ValueError('No reviews available to export')

        document = {
            'exportId': 'EXP-' + now.strftime('%Y%m%d-%H%M%S'),
            'exportDate': export_date,
            'exportedBy': auditor,
            'exportType': export_type,
            'employees': exported_employees,
        }
        return document, ReviewExport.summary(exported_employees, skipped)
