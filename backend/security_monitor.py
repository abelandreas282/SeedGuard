from collections import defaultdict
# API abuse monitoring: per-user and per-IP
USER_API_LIMITS = defaultdict(lambda: {'count': 0, 'last': 0})
def user_api_rate_limit(user_id, max_per_min=30):
	now = time.time()
	entry = USER_API_LIMITS[user_id]
	if now - entry['last'] > 60:
		entry['count'] = 0
		entry['last'] = now
	entry['count'] += 1
	if entry['count'] > max_per_min:
		return True
	return False
def log_role_change(user_id, old_role, new_role):
	msg = f'Role change for {user_id}: {old_role} -> {new_role}'
	log_security_alert(msg)
	if new_role == 'admin':
		send_email_alert('SeedGuard Admin Role Alert', msg)
import smtplib
from email.mime.text import MIMEText

# Email alert config (set these for your environment)
ALERT_EMAIL = 'admin@example.com'
SMTP_SERVER = 'smtp.example.com'
SMTP_PORT = 587
SMTP_USER = 'alert@example.com'
SMTP_PASS = 'password'

def send_email_alert(subject, body):
	msg = MIMEText(body)
	msg['Subject'] = subject
	msg['From'] = SMTP_USER
	msg['To'] = ALERT_EMAIL
	try:
		with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
			server.starttls()
			server.login(SMTP_USER, SMTP_PASS)
			server.sendmail(SMTP_USER, [ALERT_EMAIL], msg.as_string())
	except Exception as e:
		# Log or print error in production
		pass
import hashlib
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE_DIR, '..', 'logs')
SECURITY_LOG = os.path.join(LOGS_DIR, 'security_logs.txt')
TRANSACTION_LOG = os.path.join(LOGS_DIR, 'transaction_logs.txt')
FRAUD_LOG = os.path.join(LOGS_DIR, 'fraud_logs.txt')
SMS_LOG = os.path.join(LOGS_DIR, 'sms_logs.txt')

# Tamper-evident log appending
def append_tamper_evident_log(logfile, message):
	prev_hash = ''
	try:
		with open(logfile, 'rb') as f:
			lines = f.readlines()
			if lines:
				last = lines[-1].decode(errors='ignore')
				prev_hash = last.split(' HASH=')[-1].strip() if 'HASH=' in last else ''
	except FileNotFoundError:
		pass
	line = f'{message} HASH={hashlib.sha256((message+prev_hash).encode()).hexdigest()}'
	with open(logfile, 'a') as f:
		f.write(line + '\n')

# Replace log_security_alert to use tamper-evident logging
def log_security_alert(message):
	timestamp = datetime.datetime.utcnow().isoformat() + 'Z'
	append_tamper_evident_log(SECURITY_LOG, f'[{timestamp}] [SECURITY] {message}')
	# Send real-time alert for critical events
	if 'fraud' in message.lower() or 'lock' in message.lower() or 'new device' in message.lower():
		send_email_alert('SeedGuard Security Alert', f'[{timestamp}] {message}')
# Track known devices/locations per user
USER_DEVICES = {}

def log_login_event(user_id, ip, user_agent):
	key = (user_id, ip, user_agent)
	known = USER_DEVICES.setdefault(user_id, set())
	is_new = key not in known
	if is_new:
		known.add(key)
		log_security_alert(f'New device/location for user {user_id}: IP={ip}, UA={user_agent}')
	return is_new

def log_transfer_event(user_id, ip, user_agent):
	# For demo, just log the event
	log_security_alert(f'Transfer by {user_id} from IP={ip}, UA={user_agent}')
# Account lockout and rate limiting
from collections import defaultdict
LOCKOUTS = defaultdict(lambda: {'count': 0, 'locked_until': None})
import time

def record_failed_login(user_id):
	entry = LOCKOUTS[user_id]
	entry['count'] += 1
	if entry['count'] >= 5:
		entry['locked_until'] = time.time() + 300  # lock for 5 min

def is_account_locked(user_id):
	entry = LOCKOUTS[user_id]
	if entry['locked_until'] and time.time() < entry['locked_until']:
		return True
	if entry['locked_until'] and time.time() >= entry['locked_until']:
		entry['count'] = 0
		entry['locked_until'] = None
	return False

# Simple rate limiting per IP (memory only, for demo)
IP_LIMITS = defaultdict(lambda: {'count': 0, 'last': 0})
def rate_limit(ip, max_per_min=10):
	now = time.time()
	entry = IP_LIMITS[ip]
	if now - entry['last'] > 60:
		entry['count'] = 0
		entry['last'] = now
	entry['count'] += 1
	if entry['count'] > max_per_min:
		return True
	return False
# Simulate SMS/USSD verification and log
import time
import random
SMS_LOG = 'logs/sms_logs.txt'

def simulate_sms_ussd_verification(bag_id, seller_id, otp):
	# Simulate network delay
	delay = random.uniform(1, 3)
	time.sleep(delay)
	# Simulate OTP check (reuse verify_otp)
	from backend.otp_verifier import verify_otp
	valid = verify_otp(bag_id, otp)
	timestamp = datetime.datetime.utcnow().isoformat() + 'Z'
	with open(SMS_LOG, 'a') as f:
		f.write(f'[{timestamp}] SMS/USSD VERIFY BAG={bag_id} SELLER={seller_id} OTP={otp} RESULT={"SUCCESS" if valid else "FAIL"}\n')
	return valid

import datetime

def log_security_alert(message):
	timestamp = datetime.datetime.utcnow().isoformat() + 'Z'
	with open(SECURITY_LOG, 'a') as f:
		f.write(f'[{timestamp}] [SECURITY] {message}\n')

# Example: track invalid OTP attempts per bag
invalid_otp_attempts = {}

def record_invalid_otp(bag_id):
	invalid_otp_attempts.setdefault(bag_id, 0)
	invalid_otp_attempts[bag_id] += 1
	if invalid_otp_attempts[bag_id] >= 3:
		log_security_alert(f'Repeated invalid OTPs for {bag_id} – possible fraud.')
