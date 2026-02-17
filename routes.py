from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db, login_manager
from models import User, Transaction, AdminAction
from fraud_detection import check_fraud
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

main_bp = Blueprint('main', __name__)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
        return redirect(url_for('main.user_dashboard'))
    return redirect(url_for('main.login'))

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role') # 'user' or 'admin' logic toggle? Or just strict login
        
        # Simple Logic: Check user
        user = User.query.filter_by(username=username).first()
        
        # Auto-create if not exists for Demo purposes? 
        # Or Strict? Let's auto-create for ease of testing if it's a new username
        if not user:
            flash('Invalid credentials', 'danger')
            return redirect(url_for('main.login'))
        
        if check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('main.index'))
        else:
            flash('Invalid credentials', 'danger')
            
    return render_template('login.html')

@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/dashboard')
@login_required
def user_dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('main.admin_dashboard'))
    
    # Get user transactions
    transactions = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.timestamp.desc()).all()
    return render_template('user_dashboard.html', transactions=transactions)

@main_bp.route('/transaction/new', methods=['POST'])
@login_required
def new_transaction():
    amount = float(request.form.get('amount'))
    beneficiary = request.form.get('beneficiary')
    location = request.form.get('location')
    
    # Create Transaction Object (Pending)
    new_txn = Transaction(
        user_id=current_user.id,
        amount=amount,
        beneficiary=beneficiary,
        location=location,
        timestamp=datetime.utcnow()
    )
    # Explicitly set user for fraud check access
    new_txn.user = current_user
    
    # Run Fraud Detection
    user_history = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.timestamp.asc()).all()
    
    risk_score, risk_level, reasons = check_fraud(new_txn, user_history)
    
    new_txn.risk_score = risk_score
    new_txn.risk_level = risk_level
    new_txn.flagged_reasons = ",".join(reasons) if reasons else None
    
    if risk_level == 'High':
        new_txn.status = 'blocked'
        flash(f'Transaction Blocked! High Risk Detect: {reasons}', 'danger')
    elif risk_level == 'Medium':
        new_txn.status = 'flagged' # Requires admin review
        flash(f'Transaction Flagged for Review. Risk: Medium ({reasons})', 'warning')
    else:
        new_txn.status = 'approved'
        flash('Transaction Successful!', 'success')

    db.session.add(new_txn)
    
    # Update User Stats (Average Amount)
    # Simple moving average or total/count
    total_txns = len(user_history) + 1
    current_total = sum([t.amount for t in user_history]) + amount
    current_user.average_transaction_amount = current_total / total_txns
    
    # Deduct Balance
    current_user.balance -= amount
    
    db.session.commit()
    
    return redirect(url_for('main.user_dashboard'))

@main_bp.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access Denied', 'danger')
        return redirect(url_for('main.user_dashboard'))
    
    # Filter options
    filter_status = request.args.get('status')
    if filter_status:
        transactions = Transaction.query.filter_by(status=filter_status).order_by(Transaction.timestamp.desc()).all()
    else:
        transactions = Transaction.query.order_by(Transaction.timestamp.desc()).all()
        
    return render_template('admin_dashboard.html', transactions=transactions)

@main_bp.route('/transaction/<int:txn_id>/action', methods=['POST'])
@login_required
def admin_action(txn_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
        
    txn = Transaction.query.get_or_404(txn_id)
    action = request.form.get('action') # 'approve' or 'block'
    
    if action == 'approve':
        txn.status = 'approved'
        flash(f'Transaction {txn_id} Approved', 'success')
    elif action == 'block':
        txn.status = 'blocked'
        flash(f'Transaction {txn_id} Blocked', 'danger')
        
    # Log Action
    admin_log = AdminAction(
        transaction_id=txn.id,
        admin_id=current_user.id,
        action_type=action,
        note=f"Admin {current_user.username} {action}ed transaction."
    )
    db.session.add(admin_log)
    db.session.commit()
    
    return redirect(url_for('main.admin_dashboard'))
