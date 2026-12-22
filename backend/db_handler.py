# Tamper-evident log verification
import hashlib

def verify_log_chain():
	"""
	Verifies the hash chain in the Logs table.
	Returns (True, None) if valid, or (False, index) where index is the 0-based index of the first tampered log.
	"""
	with get_db() as conn:
		cur = conn.execute('SELECT LogID, Action, BagID, Result, Timestamp, PrevHash FROM Logs ORDER BY LogID ASC')
		logs = cur.fetchall()
		prev_hash = None
		for i, row in enumerate(logs):
			logid, action, bagid, result, timestamp, this_prev_hash = row
			if i == 0:
				if this_prev_hash is not None:
					return False, i
			else:
				expected_prev_string = f"{logs[i-1][0]}|{logs[i-1][1]}|{logs[i-1][2]}|{logs[i-1][3]}|{logs[i-1][4]}|{logs[i-1][5]}"
				expected_prev_hash = hashlib.sha256(expected_prev_string.encode('utf-8')).hexdigest()
				if this_prev_hash != expected_prev_hash:
					return False, i
		return True, None

# To enable full database encryption at rest:
# 1. Install SQLCipher (https://www.zetetic.net/sqlcipher/)
# 2. Install pysqlcipher3: pip install pysqlcipher3
# 3. Replace 'import sqlite3' with 'from pysqlcipher3 import dbapi2 as sqlite3'
# 4. Set DB_ENCRYPTION_KEY below and uncomment the PRAGMA key line in get_db()
#
# NOTE: Field-level encryption is already implemented for sensitive columns.
DB_ENCRYPTION_KEY = "your-strong-db-key"  # Change this and keep it secret!


import sqlite3
from contextlib import contextmanager
import os
from backend.secrets import encrypt_value, decrypt_value

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'seedguard.db')

TABLES = {
	'SeedBags': '''
		CREATE TABLE IF NOT EXISTS SeedBags (
			BagID TEXT PRIMARY KEY,
			BatchID TEXT,
			OwnerID TEXT,
			Status TEXT,
			CreatedAt TEXT
		);''',
	'Users': '''
		CREATE TABLE IF NOT EXISTS Users (
			UserID TEXT PRIMARY KEY,
			Role TEXT,
			Name TEXT,
			Phone TEXT,
			PasswordHash TEXT
		);''',
	'Transactions': '''
		CREATE TABLE IF NOT EXISTS Transactions (
			TransactionID INTEGER PRIMARY KEY AUTOINCREMENT,
			BagID TEXT,
			FromID TEXT,
			ToID TEXT,
			Type TEXT,
			Timestamp TEXT
		);''',
	'Logs': '''
		CREATE TABLE IF NOT EXISTS Logs (
			LogID INTEGER PRIMARY KEY AUTOINCREMENT,
			Action TEXT,
			BagID TEXT,
			Result TEXT,
			Timestamp TEXT,
			PrevHash TEXT
		);''',
	'FraudAlerts': '''
		CREATE TABLE IF NOT EXISTS FraudAlerts (
			AlertID INTEGER PRIMARY KEY AUTOINCREMENT,
			Type TEXT,
			BagID TEXT,
			Severity TEXT,
			Timestamp TEXT
		);''',
	'Sessions': '''
		CREATE TABLE IF NOT EXISTS Sessions (
			SessionID INTEGER PRIMARY KEY AUTOINCREMENT,
			UserID TEXT,
			Token TEXT,
			IssuedAt TEXT,
			LastActivity TEXT,
			Status TEXT
		);''',
	'ApiMetrics': '''
		CREATE TABLE IF NOT EXISTS ApiMetrics (
			MetricID INTEGER PRIMARY KEY AUTOINCREMENT,
			EventType TEXT,
			UserID TEXT,
			BagID TEXT,
			BatchID TEXT,
			Timestamp TEXT,
			Context TEXT
		);'''
}

def log_api_metric(event_type, user_id=None, bag_id=None, batch_id=None, context=None):
	import datetime, json
	ts = datetime.datetime.utcnow().isoformat()
	with get_db() as conn:
		conn.execute('INSERT INTO ApiMetrics (EventType, UserID, BagID, BatchID, Timestamp, Context) VALUES (?, ?, ?, ?, ?, ?)',
			(event_type, user_id, bag_id, batch_id, ts, json.dumps(context) if context else None))

def get_api_metrics(event_type=None, start=None, end=None):
	# Returns list of metrics filtered by type and date range
	with get_db() as conn:
		q = 'SELECT * FROM ApiMetrics WHERE 1=1'
		params = []
		if event_type:
			q += ' AND EventType = ?'
			params.append(event_type)
		if start:
			q += ' AND Timestamp >= ?'
			params.append(start)
		if end:
			q += ' AND Timestamp <= ?'
			params.append(end)
		cur = conn.execute(q, params)
		return [dict(zip([c[0] for c in cur.description], row)) for row in cur.fetchall()]


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    # For SQLCipher, uncomment the next line:
    # conn.execute(f"PRAGMA key = '{DB_ENCRYPTION_KEY}';")
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()

def init_db():
    with get_db() as conn:
        c = conn.cursor()
        for table_sql in TABLES.values():
            c.execute(table_sql)

# --- DB Migration: Ensure PrevHash column exists in Logs table ---
def migrate_add_prevhash():
	with get_db() as conn:
		cur = conn.execute("PRAGMA table_info(Logs)")
		columns = [row[1] for row in cur.fetchall()]
		if 'PrevHash' not in columns:
			conn.execute("ALTER TABLE Logs ADD COLUMN PrevHash TEXT")


# Run migration on import
migrate_add_prevhash()


def add_user(user_id, role, name, phone, password_hash):
	# Encrypt phone for privacy
	enc_phone = encrypt_value(phone) if phone else None
	with get_db() as conn:
		conn.execute('INSERT INTO Users (UserID, Role, Name, Phone, PasswordHash) VALUES (?, ?, ?, ?, ?)',
					 (user_id, role, name, enc_phone, password_hash))


def get_user(user_id):
	with get_db() as conn:
		cur = conn.execute('SELECT * FROM Users WHERE UserID = ?', (user_id,))
		row = cur.fetchone()
		if row:
			# Decrypt phone
			row = list(row)
			row[3] = decrypt_value(row[3]) if row[3] else None
			return tuple(row)
		return None


# --- SeedBags CRUD ---

def add_seed_bag(bag_id, batch_id, owner_id, status, created_at):
	enc_owner_id = encrypt_value(owner_id)
	with get_db() as conn:
		conn.execute('INSERT INTO SeedBags (BagID, BatchID, OwnerID, Status, CreatedAt) VALUES (?, ?, ?, ?, ?)',
					 (bag_id, batch_id, enc_owner_id, status, created_at))


def get_seed_bag(bag_id):
	with get_db() as conn:
		cur = conn.execute('SELECT * FROM SeedBags WHERE BagID = ?', (bag_id,))
		row = cur.fetchone()
		if row:
			row = list(row)
			row[2] = decrypt_value(row[2]) if row[2] else None
			return tuple(row)
		return None


def update_seed_bag_owner(bag_id, new_owner_id):
	enc_owner_id = encrypt_value(new_owner_id)
	with get_db() as conn:
		conn.execute('UPDATE SeedBags SET OwnerID = ? WHERE BagID = ?', (enc_owner_id, bag_id))

# --- Transactions CRUD ---
def add_transaction(bag_id, from_id, to_id, tx_type, timestamp):
	with get_db() as conn:
		conn.execute('INSERT INTO Transactions (BagID, FromID, ToID, Type, Timestamp) VALUES (?, ?, ?, ?, ?)',
					 (bag_id, from_id, to_id, tx_type, timestamp))

def get_transactions_by_bag(bag_id):
	with get_db() as conn:
		cur = conn.execute('SELECT * FROM Transactions WHERE BagID = ?', (bag_id,))
		return cur.fetchall()

# --- Logs CRUD ---
import hashlib

def add_log(action, bag_id, result, timestamp):
	"""
	Add a log entry with tamper-evident hash chaining.
	Each log stores the hash of the previous log entry's contents in PrevHash.
	"""
	with get_db() as conn:
		# Get the most recent log entry (by LogID)
		cur = conn.execute('SELECT LogID, Action, BagID, Result, Timestamp, PrevHash FROM Logs ORDER BY LogID DESC LIMIT 1')
		prev_row = cur.fetchone()
		if prev_row:
			prev_string = f"{prev_row[0]}|{prev_row[1]}|{prev_row[2]}|{prev_row[3]}|{prev_row[4]}|{prev_row[5]}"
			prev_hash = hashlib.sha256(prev_string.encode('utf-8')).hexdigest()
		else:
			prev_hash = None
		conn.execute('INSERT INTO Logs (Action, BagID, Result, Timestamp, PrevHash) VALUES (?, ?, ?, ?, ?)',
					 (action, bag_id, result, timestamp, prev_hash))

def get_logs():
	with get_db() as conn:
		cur = conn.execute('SELECT * FROM Logs ORDER BY Timestamp DESC')
		return cur.fetchall()

# --- FraudAlerts CRUD ---
def add_fraud_alert(alert_type, bag_id, severity, timestamp):
	with get_db() as conn:
		conn.execute('INSERT INTO FraudAlerts (Type, BagID, Severity, Timestamp) VALUES (?, ?, ?, ?)',
					 (alert_type, bag_id, severity, timestamp))

def get_fraud_alerts():
	with get_db() as conn:
		cur = conn.execute('SELECT * FROM FraudAlerts ORDER BY Timestamp DESC')
		return cur.fetchall()
