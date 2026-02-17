import unittest
from app import create_app, db
from models import User, Transaction, FraudRule
from datetime import datetime, timedelta
from fraud_detection import check_fraud

class FraudDetectionTestCase(unittest.TestCase):
    def setUp(self):
        try:
            test_config = {
                'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
                'TESTING': True
            }
            self.app = create_app(test_config)
            self.app_context = self.app.app_context()
            self.app_context.push()
            
            # Create Dummy User
            self.user = User(username='testuser', password='password', role='user', average_transaction_amount=100.0)
            db.session.add(self.user)
            db.session.commit()
        except Exception as e:
            print(f"SETUP ERROR: {e}")
            raise e

        # Ensure Rules are populated (create_app does this but let's be sure)
        # They should be there from create_app -> initialize_rules

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_r1_micro_transaction(self):
        """R1: Transaction amount <= 10"""
        txn = Transaction(user_id=self.user.id, amount=5.0, timestamp=datetime.utcnow(), beneficiary="Test")
        txn.user = self.user # Fix: Set user for Rule 5 check which accesses user.average_transaction_amount
        score, level, reasons = check_fraud(txn, [])
        self.assertIn('R1', reasons)

    def test_r2_high_frequency(self):
        """R2: > 5 transactions within 10 minutes"""
        # Create 6 past transactions in last 5 mins
        history = []
        for i in range(6):
            t = Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow() - timedelta(minutes=1), beneficiary=f"B{i}")
            history.append(t)
        
        txn = Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow(), beneficiary="New")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, history)
        self.assertIn('R2', reasons)

    def test_r3_repeated_amount(self):
        """R3: Same amount >= 3 times within 15 minutes"""
        # Create 2 past transactions with same amount
        history = [
            Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow() - timedelta(minutes=1), beneficiary="B1"),
            Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow() - timedelta(minutes=2), beneficiary="B2")
        ]
        txn = Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow(), beneficiary="B3")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, history)
        self.assertIn('R3', reasons)

    def test_r4_unusual_time(self):
        """R4: Transaction between 12:00 AM - 4:00 AM"""
        # Mock time - strictly, our function checks txn.timestamp.hour
        # Create a txn at 2 AM
        txn_time = datetime.utcnow().replace(hour=2, minute=0, second=0)
        txn = Transaction(user_id=self.user.id, amount=50.0, timestamp=txn_time, beneficiary="Test")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, [])
        self.assertIn('R4', reasons)

    def test_r5_sudden_spike(self):
        """R5: Amount > 3x user average"""
        # User avg is 100. Txn amount 301
        txn = Transaction(user_id=self.user.id, amount=301.0, timestamp=datetime.utcnow(), beneficiary="Test")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, [])
        self.assertIn('R5', reasons)

    def test_r6_new_beneficiary(self):
        """R6: Beneficiary not in history"""
        history = [Transaction(beneficiary="OldBen", timestamp=datetime.utcnow())]
        txn = Transaction(user_id=self.user.id, amount=50.0, timestamp=datetime.utcnow(), beneficiary="NewBen")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, history)
        self.assertIn('R6', reasons)

    def test_r7_location_change(self):
        """R7: Different location within short time"""
        history = [Transaction(
            location="New York", 
            timestamp=datetime.utcnow() - timedelta(minutes=30)
        )]
        txn = Transaction(user_id=self.user.id, amount=50.0, location="London", timestamp=datetime.utcnow(), beneficiary="Test")
        txn.user = self.user
        score, level, reasons = check_fraud(txn, history)
        self.assertIn('R7', reasons)

if __name__ == '__main__':
    unittest.main()
