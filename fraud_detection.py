from datetime import datetime, timedelta
from models import Transaction, FraudRule

# Helper to check if time is between 12 AM and 4 AM
def is_unusual_time(dt):
    return 0 <= dt.hour < 4

def check_fraud(transaction, user_history):
    """
    Analyzes a transaction against active fraud rules.
    Returns:
        risk_score (int): Total points accumulated.
        risk_level (str): 'Low', 'Medium', 'High'.
        triggered_rules (list): List of rule codes (e.g., ['R1', 'R5']).
    """
    triggered_rules = []
    risk_score = 0
    
    # Fetch active rules
    rules = {r.rule_code: r for r in FraudRule.query.filter_by(is_active=True).all()}

    # R1: Micro-Transaction Amount
    if 'R1' in rules and transaction.amount <= rules['R1'].threshold:
        triggered_rules.append('R1')
        risk_score += rules['R1'].points

    # R2: High-Frequency Transactions
    # Count transactions in the last X minutes
    if 'R2' in rules and user_history:
        window_start = transaction.timestamp - timedelta(minutes=rules['R2'].time_window)
        recent_txns = [t for t in user_history if t.timestamp >= window_start]
        if len(recent_txns) > rules['R2'].threshold:
            triggered_rules.append('R2')
            risk_score += rules['R2'].points

    # R3: Repeated Identical Amount
    if 'R3' in rules and user_history:
        window_start = transaction.timestamp - timedelta(minutes=rules['R3'].time_window)
        same_amount_txns = [t for t in user_history if t.timestamp >= window_start and t.amount == transaction.amount]
        # +1 because current transaction is one of them? The history passed should usually EXCLUDE current if haven't saved...
        # Let's assume user_history EXCLUDES the current transaction being checked.
        if len(same_amount_txns) >= rules['R3'].threshold - 1: # If threshold is 3, finding 2 past matches means this is the 3rd.
             triggered_rules.append('R3')
             risk_score += rules['R3'].points

    # R4: Unusual Transaction Time
    if 'R4' in rules and is_unusual_time(transaction.timestamp):
        triggered_rules.append('R4')
        risk_score += rules['R4'].points

    # R5: Sudden Amount Spike
    # Need user average. We can update this model-side or calculate on fly.
    # For now assuming user model has average_transaction_amount
    if 'R5' in rules and transaction.user.average_transaction_amount > 0:
        if transaction.amount > (transaction.user.average_transaction_amount * rules['R5'].threshold):
            triggered_rules.append('R5')
            risk_score += rules['R5'].points

    # R6: New Beneficiary
    if 'R6' in rules and user_history:
        past_beneficiaries = {t.beneficiary for t in user_history}
        if transaction.beneficiary not in past_beneficiaries:
             triggered_rules.append('R6')
             risk_score += rules['R6'].points
    
    # R7: Location Change
    # Simplified: Check if last transaction was in different location and very recent
    if 'R7' in rules and user_history:
        last_txn = user_history[-1] if user_history else None
        if last_txn and last_txn.location != transaction.location:
            # Check time diff. If < 1 hour (arbitrary for "short time" unless rule has time_window)
            time_diff = transaction.timestamp - last_txn.timestamp
            if time_diff < timedelta(hours=1): 
                triggered_rules.append('R7')
                risk_score += rules['R7'].points

    # R8: Failed Transaction Attempts
    # This requires logging failed attempts separately or having a status for 'failed' in DB.
    # For this simplified version, we might skip or assume we check 'failed' status txns in history.
    # Let's assume user_history includes all.
    # Not implementing R8 fully without "Failed" status logic in main flow.

    # Calculate Risk Level
    if risk_score == 0:
        risk_level = 'Low'
    elif risk_score == 1:
        risk_level = 'Medium'
    else:
        risk_level = 'High'

    return risk_score, risk_level, triggered_rules
