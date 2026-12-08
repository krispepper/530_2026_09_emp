# Purpose: "Export review audit" page - lets an Auditor download the review audit of one,
# selected or all employees as one JSON file (controller only, no SQL here).
# Author: Maaz Majeed
import json

from flask import Blueprint, Response, abort, render_template, request, session
from models.employee import get_employees, get_employeesID
from models.review_export import ReviewExport

export_bp = Blueprint('export', __name__)


def _logged_in_auditor():
    """Return the logged-in employee if they are an Auditor (role read from the database)."""
    employee_id = session.get('reviewerID')
    if employee_id is None:
        abort(401)
    employee = get_employeesID(employee_id)
    if employee is None:
        abort(401)
    if employee['role'] != 'Auditor':
        abort(403, 'Only Auditors can export the review audit')
    return employee


# Export page: the list of employees to tick, with Export selected / Export all buttons
@export_bp.route('/export-audit')
def export_page():
    _logged_in_auditor()
    return render_template('export_audit.html', employees=get_employees(),
                           selected=[], error=None)


# Export submit: builds the JSON file and sends it as a download, with the
# "Export complete: ..." message in a header for the page to show
@export_bp.route('/export-audit', methods=['POST'])
def export_download():
    auditor = _logged_in_auditor()
    selected = request.form.getlist('employeeID')
    employee_ids = None if request.form.get('scope') == 'all' else selected
    try:
        document, message = ReviewExport.build(employee_ids, auditor)
    except ValueError as error:
        # The page's script only needs the message; ticked boxes stay as they are
        if request.headers.get('X-Requested-With') == 'fetch':
            return str(error), 400
        # Without the script: show the page again with the same boxes still ticked
        return render_template('export_audit.html', employees=get_employees(),
                               selected=selected, error=str(error)), 400

    filename = f"review-audit-{document['exportId']}.json"
    return Response(json.dumps(document, indent=2), mimetype='application/json',
                    headers={'Content-Disposition': f'attachment; filename={filename}',
                             'X-Export-Message': message})
