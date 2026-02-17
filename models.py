from extensions import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False) # In real app, hash this!
    role = db.Column(db.String(20), default='user') # 'user' or 'admin'
    balance = db.Column(db.Float, default=1000.0)
    average_transaction_amount = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    beneficiary = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Status: 'pending', 'approved', 'blocked', 'flagged'
    status = db.Column(db.String(20), default='pending')
    
    # Fraud Analysis Results
    risk_score = db.Column(db.Integer, default=0)
    risk_level = db.Column(db.String(20), default='Low') # Low, Medium, High
    flagged_reasons = db.Column(db.String(500), nullable=True) # Comma separated rule codes

    user = db.relationship('User', backref=db.backref('transactions', lazy=True))

class FraudRule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rule_code = db.Column(db.String(10), unique=True, nullable=False) # R1, R2...
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200))
    threshold = db.Column(db.Float, nullable=True)     # e.g., 10.0 for amount
    time_window = db.Column(db.Integer, nullable=True) # in minutes
    points = db.Column(db.Integer, default=1)          # Risk points
    is_active = db.Column(db.Boolean, default=True)

class AdminAction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'), nullable=False)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action_type = db.Column(db.String(20), nullable=False) # 'approve', 'block'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    note = db.Column(db.String(200))
