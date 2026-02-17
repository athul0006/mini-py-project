import sys
print("Starting debug_test.py", flush=True)

try:
    from app import create_app, db
    print("Imported app", flush=True)
    from models import User, Transaction, FraudRule
    print("Imported models", flush=True)
    from fraud_detection import check_fraud
    print("Imported check_fraud", flush=True)

    test_config = {
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'TESTING': True
    }
    print("Creating app...", flush=True)
    app = create_app(test_config)
    print("App created", flush=True)

    with app.app_context():
        print("Inside app context", flush=True)
        # Create Dummy User
        user = User(username='testuser', password='password', role='user', average_transaction_amount=100.0)
        db.session.add(user)
        db.session.commit()
        print("User created", flush=True)

        # Check rules existence
        rules_count = FraudRule.query.count()
        print(f"Rules count: {rules_count}", flush=True)
        
        # Test R1
        from datetime import datetime
        txn = Transaction(user_id=user.id, amount=5.0, timestamp=datetime.utcnow(), beneficiary="Test")
        print("Transaction object created", flush=True)
        
        score, level, reasons = check_fraud(txn, [])
        print(f"Result: score={score}, level={level}, reasons={reasons}", flush=True)
        
        if 'R1' in reasons:
            print("R1 Verification PASSED", flush=True)
        else:
            print("R1 Verification FAILED", flush=True)

except Exception as e:
    import traceback
    traceback.print_exc()
    print(f"CRITICAL ERROR: {e}", flush=True)
