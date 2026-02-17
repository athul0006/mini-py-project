from app import create_app
from extensions import db
from models import User, Transaction, FraudRule
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import random

app = create_app()

def seed():
    with app.app_context():
        # Clear existing data
        db.drop_all()
        db.create_all()
        
        # Initialize Rules
        from app import initialize_rules
        initialize_rules()
        
        print("Creating Users...")
        # Admin
        admin = User(username='admin', password=generate_password_hash('admin123', method='scrypt'), role='admin')
        
        # Normal User
        alice = User(username='alice', password=generate_password_hash('alice123', method='scrypt'), role='user', balance=5000.0)
        
        # High Frequency Fraudster
        bob = User(username='bob', password=generate_password_hash('bob123', method='scrypt'), role='user', balance=100.0)
        
        # Large Amount Fraudster
        charlie = User(username='charlie', password=generate_password_hash('charlie123', method='scrypt'), role='user', balance=10000.0)
        
        db.session.add_all([admin, alice, bob, charlie])
        db.session.commit()
        
        print("Creating Transactions...")
        
        # Alice: Normal transactions
        for i in range(5):
            t = Transaction(
                user_id=alice.id,
                amount=random.uniform(20, 100),
                beneficiary=f"Shop {i}",
                location="New York",
                timestamp=datetime.utcnow() - timedelta(days=1, hours=i),
                status='approved',
                risk_level='Low'
            )
            db.session.add(t)
            
        # Bob: High Frequency (R2)
        # 6 transactions in 5 minutes
        base_time = datetime.utcnow() - timedelta(minutes=30)
        for i in range(6):
            t = Transaction(
                user_id=bob.id,
                amount=15.0,
                beneficiary="QuickMart",
                location="Texas",
                timestamp=base_time + timedelta(seconds=i*30),
                status='pending' # To be checked? Or pre-flagged? Let's check logic in app.
            )
            # We can manually trigger checks or just insert raw and let system handle new ones. 
            # Requirements say "history" matters. So these are history.
            # If we want them to appear as "fraud", we might need to verify them or just let the logical check happen on NEW transactions based on these.
            # BUT user wants to See fraud in dashboard. So let's flag some.
            if i > 4:
                t.status = 'flagged'
                t.risk_level = 'Medium'
                t.flagged_reasons = 'R2'
            else:
                t.status = 'approved'
                t.risk_level = 'Low'
            db.session.add(t)

        # Charlie: Sudden Spike (R5)
        # Average is low, then huge amount
        # 1. Low History
        for i in range(3):
            t = Transaction(
                user_id=charlie.id,
                amount=50.0,
                beneficiary="Services",
                location="London",
                timestamp=datetime.utcnow() - timedelta(days=2),
                status='approved'
            )
            db.session.add(t)
        db.session.commit()
        
        # Update average
        charlie.average_transaction_amount = 50.0
        db.session.commit()
         
        # 2. Huge Transaction (Fraud)
        t_fraud = Transaction(
            user_id=charlie.id,
            amount=5000.0, # 100x average
            beneficiary="Luxury Store",
            location="London",
            timestamp=datetime.utcnow() - timedelta(minutes=5),
            status='blocked',
            risk_level='High',
            risk_score=5,
            flagged_reasons='R5'
        )
        db.session.add(t_fraud)
        
        db.session.commit()
        print("Database Seeded Successfully!")

if __name__ == '__main__':
    seed()
