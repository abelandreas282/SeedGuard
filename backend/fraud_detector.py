
import datetime
from backend.db_handler import get_transactions_by_bag, get_fraud_alerts, add_fraud_alert

def detect_fraud_for_bag(bag_id):
	txs = get_transactions_by_bag(bag_id)
	# Example rule: more than 3 transfers in 1 hour
	times = [datetime.datetime.fromisoformat(tx[5].replace('Z','')) for tx in txs]
	times.sort()
	suspicious = False
	for i in range(len(times)-3):
		if (times[i+3] - times[i]).total_seconds() < 3600:
			suspicious = True
			break
	if suspicious:
		add_fraud_alert('RapidTransfers', bag_id, 'HIGH', datetime.datetime.utcnow().isoformat()+'Z')
		return True
	return False
