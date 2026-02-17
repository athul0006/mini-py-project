import sys
import traceback

print("Starting checks...", flush=True)

try:
    print("Importing flask...", flush=True)
    import flask
    print("Importing flask_sqlalchemy...", flush=True)
    import flask_sqlalchemy
    print("Importing flask_login...", flush=True)
    import flask_login
    print("Standard imports OK", flush=True)

    print("Importing app...", flush=True)
    from app import create_app
    from extensions import db
    print("App module imported", flush=True)

    print("Creating app...", flush=True)
    app = create_app()
    print("App created", flush=True)

    with app.app_context():
        print("Checking DB...", flush=True)
        db.create_all()
        from models import User, FraudRule
        print(f"User model: {User}")
        rule_count = FraudRule.query.count()
        print(f"Fraud Rules in DB: {rule_count}")

    print("Health Check PASSED", flush=True)

except Exception:
    print("Health Check FAILED", flush=True)
    traceback.print_exc()
