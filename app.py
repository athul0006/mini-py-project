from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os

# Initialize Extensions
from extensions import db, login_manager

def create_app(test_config=None):
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-prod'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fraud_detection.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if test_config:
        app.config.update(test_config)

    # Init Extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'

    with app.app_context():
        # Import models to ensure they are registered
        from models import User, Transaction, FraudRule
        
        # Create Tables
        db.create_all()
        
        # Initialize default rules if not present (only if not testing or if explicitly desired)
        # For tests, we might want to opt-in or doing it manually.
        # But for now, let's just do it if DB is empty.
        if not FraudRule.query.first():
            initialize_rules()

    # Register Routes
    from routes import main_bp
    app.register_blueprint(main_bp)

    return app

def initialize_rules():
    """Populates the database with the default fraud detection rules."""
    from models import FraudRule
    rules = [
        FraudRule(rule_code='R1', name='Micro-Transaction Amount', description='Transaction amount <= 10', threshold=10.0, points=1),
        FraudRule(rule_code='R2', name='High-Frequency Transactions', description='> 5 transactions within 10 minutes', threshold=5.0, time_window=10, points=1),
        FraudRule(rule_code='R3', name='Repeated Identical Amount', description='Same amount >= 3 times within 15 minutes', threshold=3.0, time_window=15, points=1),
        FraudRule(rule_code='R4', name='Unusual Transaction Time', description='Transaction between 12:00 AM - 4:00 AM', points=1),
        FraudRule(rule_code='R5', name='Sudden Amount Spike', description='Amount > 3x user average', threshold=3.0, points=1),
        FraudRule(rule_code='R6', name='New Beneficiary', description='Beneficiary not in history', points=1),
        FraudRule(rule_code='R7', name='Location Change', description='Different location within short time', points=1),
        FraudRule(rule_code='R8', name='Failed Transaction Attempts', description='> 3 failures within 5 minutes', threshold=3.0, time_window=5, points=1),
    ]
    for rule in rules:
        db.session.add(rule)
    db.session.commit()
    print("Initialized Default Fraud Rules")

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
