# Purpose: Starts the Flask app and registers every Blueprint. Run: python3 app.py
# The only place to launch the app. Port comes from .env (PORT), default 5001.
import os
from flask import Flask
from dotenv import load_dotenv
from routes.login_routes import login_bp
from routes.period_routes import period_bp
from routes.submit_review_routes import submit_review_bp
from routes.integrity_routes import integrity_bp
from routes.feedback_routes import feedback_bp
from routes.export_routes import export_bp
from routes.draft_routes import submit_draft_bp
from routes.deadline_routes import deadline_bp

load_dotenv()

app = Flask(__name__)
app.secret_key = '123'
app.register_blueprint(login_bp)   # /  and  /login
app.register_blueprint(period_bp)  # /periods
app.register_blueprint(submit_review_bp) # /submitOpen
app.register_blueprint(integrity_bp)  # /integrity
app.register_blueprint(feedback_bp)  # /feedback
app.register_blueprint(export_bp)  # /export-audit
app.register_blueprint(submit_draft_bp) # /edit-draft and /save-draft
app.register_blueprint(deadline_bp)  # /pending-reviews

if __name__ == '__main__':
    app.run(debug=True, port=int(os.environ.get('PORT', 5001)))
