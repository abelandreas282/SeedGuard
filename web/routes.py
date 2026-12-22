from flask import render_template, request, jsonify, session
import sys
sys.path.append("..\\backend")
from backend.db_handler import get_seed_bag, update_seed_bag_owner, add_transaction, add_log
import datetime

def register_routes(app):
    # --- In-memory simulation session store (thread-safe) ---
    import threading
    import random
    import string
    sim_sessions = {}
    sim_sessions_lock = threading.Lock()

    import uuid
    sim_sms_sessions = {}
    sim_ussd_sessions = {}
    sim_sms_lock = threading.Lock()
    sim_ussd_lock = threading.Lock()

    # --- RBAC and Auth Decorators (must be defined before any use) ---
    import os
    import jwt
    from datetime import datetime, timedelta
    from backend.db_handler import get_user
    from backend.secrets import SECRET_KEY
    from functools import wraps
    from backend.security_monitor import user_api_rate_limit

    def generate_token(user_id, role, expires_in=15):
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': datetime.utcnow() + timedelta(minutes=expires_in)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    def decode_token(token):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def rbac_required(roles):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                auth = request.headers.get('Authorization', None)
                if not auth or not auth.startswith('Bearer '):
                    return jsonify({'error': 'Missing or invalid token'}), 401
                token = auth.split(' ')[1]
                data = decode_token(token)
                if not data or data.get('role') not in roles:
                    return jsonify({'error': 'Unauthorized'}), 403
                # Session management: check session status and update last activity
                from backend.db_handler import get_db
                import datetime
                now = datetime.datetime.utcnow().isoformat()
                with get_db() as conn:
                    cur = conn.execute('SELECT Status, LastActivity FROM Sessions WHERE Token = ?', (token,))
                    row = cur.fetchone()
                    if not row or row[0] != 'active':
                        return jsonify({'error': 'Session expired or revoked'}), 401
                    # Enforce session timeout (e.g., 30 min)
                    last_activity = row[1]
                    if last_activity:
                        last_dt = datetime.datetime.fromisoformat(last_activity)
                        if (datetime.datetime.utcnow() - last_dt).total_seconds() > 1800:
                            conn.execute('UPDATE Sessions SET Status = ? WHERE Token = ?', ('expired', token))
                            return jsonify({'error': 'Session timed out'}), 401
                    # Update last activity
                    conn.execute('UPDATE Sessions SET LastActivity = ? WHERE Token = ?', (now, token))
                # Remove API rate limit for admin users only
                user_id = data.get('user_id')
                user_role = data.get('role')
                if user_role != 'admin' and user_api_rate_limit(user_id):
                    return jsonify({'error': 'Too many requests, slow down.'}), 429
                request.user = data
                return f(*args, **kwargs)
            return wrapper
        return decorator

    # --- Simulation Endpoints ---
    @app.route('/api/sim/start', methods=['POST'])
    @rbac_required(['admin'])
    def api_sim_start():
        user = getattr(request, 'user', None)
        user_id = user['user_id'] if user else 'sim_user'
        token = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
        now = datetime.utcnow().isoformat() + 'Z'
        session = {
            'user_id': user_id,
            'created_at': now,
            'otp': None,
            'otp_expiry': None,
            'otp_attempts': 0,
            'active': True,
            'events': []
        }
        with sim_sessions_lock:
            sim_sessions[token] = session
        from backend.db_handler import log_api_metric
        log_api_metric('SIM_START', user_id, context={'sim_token': token})
        return jsonify({'sim_token': token, 'created_at': now})

    @app.route('/api/sim/otp', methods=['POST'])
    @rbac_required(['admin'])
    def api_sim_otp():
        data = request.get_json()
        sim_token = data.get('sim_token')
        action = data.get('action')  # 'send' or 'validate'
        otp_input = data.get('otp')
        now = datetime.utcnow()
        with sim_sessions_lock:
            session = sim_sessions.get(sim_token)
            if not session or not session['active']:
                return jsonify({'error': 'Invalid or expired simulation session'}), 400
            user_id = session['user_id']
            if action == 'send':
                otp = ''.join(random.choices(string.digits, k=6))
                expiry = now + timedelta(minutes=5)
                session['otp'] = otp
                session['otp_expiry'] = expiry.isoformat() + 'Z'
                session['otp_attempts'] = 0
                session['events'].append({'event': 'otp_sent', 'otp': otp, 'time': now.isoformat() + 'Z'})
                from backend.db_handler import log_api_metric
                log_api_metric('SIM_OTP_SENT', user_id, context={'sim_token': sim_token, 'otp': otp})
                return jsonify({'otp': otp, 'expiry': session['otp_expiry']})
            elif action == 'validate':
                if not session['otp'] or not session['otp_expiry']:
                    return jsonify({'error': 'No OTP sent'}), 400
                expiry_dt = datetime.fromisoformat(session['otp_expiry'].replace('Z',''))
                if now > expiry_dt:
                    session['events'].append({'event': 'otp_expired', 'time': now.isoformat() + 'Z'})
                    from backend.db_handler import log_api_metric
                    log_api_metric('SIM_OTP_EXPIRED', user_id, context={'sim_token': sim_token})
                    return jsonify({'error': 'OTP expired'}), 400
                session['otp_attempts'] += 1
                if session['otp_attempts'] > 3:
                    session['events'].append({'event': 'otp_locked', 'time': now.isoformat() + 'Z'})
                    from backend.db_handler import log_api_metric
                    log_api_metric('SIM_OTP_LOCKED', user_id, context={'sim_token': sim_token})
                    return jsonify({'error': 'Too many attempts'}), 403
                if otp_input == session['otp']:
                    session['events'].append({'event': 'otp_valid', 'time': now.isoformat() + 'Z'})
                    from backend.db_handler import log_api_metric
                    log_api_metric('SIM_OTP_VALID', user_id, context={'sim_token': sim_token})
                    return jsonify({'success': True, 'message': 'OTP valid'})
                else:
                    session['events'].append({'event': 'otp_invalid', 'time': now.isoformat() + 'Z'})
                    from backend.db_handler import log_api_metric
                    log_api_metric('SIM_OTP_INVALID', user_id, context={'sim_token': sim_token})
                    return jsonify({'error': 'Invalid OTP'}), 403
            else:
                return jsonify({'error': 'Invalid action'}), 400

    @app.route('/api/sim/transaction', methods=['POST'])
    @rbac_required(['admin'])
    def api_sim_transaction():
        data = request.get_json()
        sim_token = data.get('sim_token')
        tx_type = data.get('tx_type', 'TRANSFER')
        details = data.get('details', {})
        now = datetime.utcnow().isoformat() + 'Z'
        with sim_sessions_lock:
            session = sim_sessions.get(sim_token)
            if not session or not session['active']:
                return jsonify({'error': 'Invalid or expired simulation session'}), 400
            user_id = session['user_id']
            event = {'event': 'transaction', 'tx_type': tx_type, 'details': details, 'time': now}
            session['events'].append(event)
            from backend.db_handler import log_api_metric
            log_api_metric('SIM_TX', user_id, context={'sim_token': sim_token, 'tx_type': tx_type, 'details': details})
        return jsonify({'success': True, 'message': f'Simulated {tx_type} transaction', 'time': now})

    @app.route('/api/sim/end', methods=['POST'])
    @rbac_required(['admin'])
    def api_sim_end():
        data = request.get_json()
        sim_token = data.get('sim_token')
        now = datetime.utcnow().isoformat() + 'Z'
        with sim_sessions_lock:
            session = sim_sessions.get(sim_token)
            if not session or not session['active']:
                return jsonify({'error': 'Invalid or expired simulation session'}), 400
            session['active'] = False
            session['ended_at'] = now
            user_id = session['user_id']
            from backend.db_handler import log_api_metric
            log_api_metric('SIM_END', user_id, context={'sim_token': sim_token})
        return jsonify({'success': True, 'ended_at': now})

    @app.route('/api/sim/fraud', methods=['POST'])
    @rbac_required(['admin'])
    def api_sim_fraud():
        data = request.get_json()
        sim_token = data.get('sim_token')
        fraud_type = data.get('fraud_type', 'GENERIC')
        now = datetime.utcnow().isoformat() + 'Z'
        with sim_sessions_lock:
            session = sim_sessions.get(sim_token)
            if not session or not session['active']:
                return jsonify({'error': 'Invalid or expired simulation session'}), 400
            user_id = session['user_id']
            event = {'event': 'fraud', 'fraud_type': fraud_type, 'time': now}
            session['events'].append(event)
            from backend.db_handler import log_api_metric
            log_api_metric('SIM_FRAUD', user_id, context={'sim_token': sim_token, 'fraud_type': fraud_type})
        return jsonify({'success': True, 'fraud_type': fraud_type, 'time': now})

    # --- RBAC and Auth Decorators (must be defined before any use) ---
    import os
    import jwt
    from datetime import datetime, timedelta
    from backend.db_handler import get_user
    from backend.secrets import SECRET_KEY
    from functools import wraps
    from backend.security_monitor import user_api_rate_limit

    def generate_token(user_id, role, expires_in=15):
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': datetime.utcnow() + timedelta(minutes=expires_in)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    def decode_token(token):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def rbac_required(roles):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                auth = request.headers.get('Authorization', None)
                if not auth or not auth.startswith('Bearer '):
                    return jsonify({'error': 'Missing or invalid token'}), 401
                token = auth.split(' ')[1]
                data = decode_token(token)
                if not data or data.get('role') not in roles:
                    return jsonify({'error': 'Unauthorized'}), 403
                # Session management: check session status and update last activity
                from backend.db_handler import get_db
                import datetime
                now = datetime.datetime.utcnow().isoformat()
                with get_db() as conn:
                    cur = conn.execute('SELECT Status, LastActivity FROM Sessions WHERE Token = ?', (token,))
                    row = cur.fetchone()
                    if not row or row[0] != 'active':
                        return jsonify({'error': 'Session expired or revoked'}), 401
                    # Enforce session timeout (e.g., 30 min)
                    last_activity = row[1]
                    if last_activity:
                        last_dt = datetime.datetime.fromisoformat(last_activity)
                        if (datetime.datetime.utcnow() - last_dt).total_seconds() > 1800:
                            conn.execute('UPDATE Sessions SET Status = ? WHERE Token = ?', ('expired', token))
                            return jsonify({'error': 'Session timed out'}), 401
                    # Update last activity
                    conn.execute('UPDATE Sessions SET LastActivity = ? WHERE Token = ?', (now, token))
                # Remove API rate limit for admin users only
                user_id = data.get('user_id')
                user_role = data.get('role')
                if user_role != 'admin' and user_api_rate_limit(user_id):
                    return jsonify({'error': 'Too many requests, slow down.'}), 429
                request.user = data
                return f(*args, **kwargs)
            return wrapper
        return decorator

    # --- API: Admin Dashboard (fraud heatmap, alerts, real-time metrics) ---
    @app.route('/api/admin/dashboard', methods=['GET'])
    @rbac_required(['admin'])
    def api_admin_dashboard():
        from backend.db_handler import get_db
        dashboard = {}
        with get_db() as conn:
            # Fraud heatmap: fraud alerts per day (could be extended to region/bag if available)
            cur = conn.execute("""
                SELECT substr(Timestamp, 1, 10) as day, COUNT(*) FROM FraudAlerts GROUP BY day ORDER BY day DESC
            """)
            dashboard['fraud_heatmap'] = [{'date': row[0], 'count': row[1]} for row in cur.fetchall()]

            # Recent alerts (last 10)
            cur = conn.execute("SELECT AlertID, Type, BagID, Severity, Timestamp FROM FraudAlerts ORDER BY Timestamp DESC LIMIT 10")
            dashboard['recent_alerts'] = [dict(zip(['alert_id','type','bag_id','severity','timestamp'], row)) for row in cur.fetchall()]

            # High-severity alerts (last 10)
            cur = conn.execute("SELECT AlertID, Type, BagID, Severity, Timestamp FROM FraudAlerts WHERE Severity='high' ORDER BY Timestamp DESC LIMIT 10")
            dashboard['high_severity_alerts'] = [dict(zip(['alert_id','type','bag_id','severity','timestamp'], row)) for row in cur.fetchall()]

            # Real-time metrics: active alerts (last 24h), recent spikes (alerts in last hour)
            import datetime
            now = datetime.datetime.utcnow()
            last_24h = (now - datetime.timedelta(hours=24)).isoformat()
            last_1h = (now - datetime.timedelta(hours=1)).isoformat()
            cur = conn.execute("SELECT COUNT(*) FROM FraudAlerts WHERE Timestamp >= ?", (last_24h,))
            dashboard['active_alerts_24h'] = cur.fetchone()[0]
            cur = conn.execute("SELECT COUNT(*) FROM FraudAlerts WHERE Timestamp >= ?", (last_1h,))
            dashboard['recent_spike_1h'] = cur.fetchone()[0]

        return jsonify(dashboard)
    import os
    import jwt
    from datetime import datetime, timedelta
    from backend.db_handler import get_user
    from backend.secrets import SECRET_KEY
    from functools import wraps
    from backend.security_monitor import user_api_rate_limit


    
    def generate_token(user_id, role, expires_in=15):
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': datetime.utcnow() + timedelta(minutes=expires_in)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    def decode_token(token):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def rbac_required(roles):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                auth = request.headers.get('Authorization', None)
                if not auth or not auth.startswith('Bearer '):
                    return jsonify({'error': 'Missing or invalid token'}), 401
                token = auth.split(' ')[1]
                data = decode_token(token)
                if not data or data.get('role') not in roles:
                    return jsonify({'error': 'Unauthorized'}), 403
                # Session management: check session status and update last activity
                from backend.db_handler import get_db
                import datetime
                now = datetime.datetime.utcnow().isoformat()
                with get_db() as conn:
                    cur = conn.execute('SELECT Status, LastActivity FROM Sessions WHERE Token = ?', (token,))
                    row = cur.fetchone()
                    if not row or row[0] != 'active':
                        return jsonify({'error': 'Session expired or revoked'}), 401
                    # Enforce session timeout (e.g., 30 min)
                    last_activity = row[1]
                    if last_activity:
                        last_dt = datetime.datetime.fromisoformat(last_activity)
                        if (datetime.datetime.utcnow() - last_dt).total_seconds() > 1800:
                            conn.execute('UPDATE Sessions SET Status = ? WHERE Token = ?', ('expired', token))
                            return jsonify({'error': 'Session timed out'}), 401
                    # Update last activity
                    conn.execute('UPDATE Sessions SET LastActivity = ? WHERE Token = ?', (now, token))
                # Remove API rate limit for admin users only
                user_id = data.get('user_id')
                user_role = data.get('role')
                if user_role != 'admin' and user_api_rate_limit(user_id):
                    return jsonify({'error': 'Too many requests, slow down.'}), 429
                request.user = data
                return f(*args, **kwargs)
            return wrapper
        return decorator
    

    # --- API: Metrics (admin only, for analytics/fraud dashboard) ---
    from backend.db_handler import get_api_metrics, get_transactions_by_bag, get_fraud_alerts
    @app.route('/api/metrics', methods=['GET'])
    @rbac_required(['admin'])
    def api_metrics():
        event_type = request.args.get('event_type')
        start = request.args.get('start')  # ISO format string
        end = request.args.get('end')      # ISO format string
        metrics = get_api_metrics(event_type=event_type, start=start, end=end)
        return jsonify({'metrics': metrics})

    # --- Advanced Analytics Endpoints (admin only) ---
    @app.route('/api/admin/stats/transfers', methods=['GET'])
    @rbac_required(['admin'])
    def api_admin_stats_transfers():
        # Returns transfer counts per day/week/month
        from backend.db_handler import get_db
        stats = {'per_day': {}, 'per_week': {}, 'per_month': {}}
        with get_db() as conn:
            # Per day
            cur = conn.execute("""
                SELECT substr(Timestamp, 1, 10) as day, COUNT(*) FROM Transactions
                WHERE Type='TRANSFER'
                GROUP BY day ORDER BY day DESC
            """)
            for row in cur.fetchall():
                stats['per_day'][row[0]] = row[1]
            # Per week (ISO week)
            cur = conn.execute("""
                SELECT strftime('%Y-W%W', Timestamp) as week, COUNT(*) FROM Transactions
                WHERE Type='TRANSFER'
                GROUP BY week ORDER BY week DESC
            """)
            for row in cur.fetchall():
                stats['per_week'][row[0]] = row[1]
            # Per month
            cur = conn.execute("""
                SELECT substr(Timestamp, 1, 7) as month, COUNT(*) FROM Transactions
                WHERE Type='TRANSFER'
                GROUP BY month ORDER BY month DESC
            """)
            for row in cur.fetchall():
                stats['per_month'][row[0]] = row[1]
        return jsonify(stats)

    @app.route('/api/admin/stats/verifications', methods=['GET'])
    @rbac_required(['admin'])
    def api_admin_stats_verifications():
        # Returns fraud alert counts per day/week/month
        from backend.db_handler import get_db
        stats = {'per_day': {}, 'per_week': {}, 'per_month': {}}
        with get_db() as conn:
            # Per day
            cur = conn.execute("""
                SELECT substr(Timestamp, 1, 10) as day, COUNT(*) FROM FraudAlerts
                GROUP BY day ORDER BY day DESC
            """)
            for row in cur.fetchall():
                stats['per_day'][row[0]] = row[1]
            # Per week (ISO week)
            cur = conn.execute("""
                SELECT strftime('%Y-W%W', Timestamp) as week, COUNT(*) FROM FraudAlerts
                GROUP BY week ORDER BY week DESC
            """)
            for row in cur.fetchall():
                stats['per_week'][row[0]] = row[1]
            # Per month
            cur = conn.execute("""
                SELECT substr(Timestamp, 1, 7) as month, COUNT(*) FROM FraudAlerts
                GROUP BY month ORDER BY month DESC
            """)
            for row in cur.fetchall():
                stats['per_month'][row[0]] = row[1]
        return jsonify(stats)

    @app.route('/api/admin/stats/failures', methods=['GET'])
    @rbac_required(['admin'])
    def api_admin_stats_failures():
        # Returns failure counts per day/week/month for each failure type
        from backend.db_handler import get_db
        stats = {'login_fail': {'per_day': {}, 'per_week': {}, 'per_month': {}},
                 'transfer_fail': {'per_day': {}, 'per_week': {}, 'per_month': {}},
                 'add_user_fail': {'per_day': {}, 'per_week': {}, 'per_month': {}},
                 'add_seed_bag_fail': {'per_day': {}, 'per_week': {}, 'per_month': {}}}
        with get_db() as conn:
            for event, key in [('LOGIN_FAIL', 'login_fail'), ('TRANSFER_FAIL', 'transfer_fail'),
                               ('ADD_USER_FAIL', 'add_user_fail'), ('ADD_SEED_BAG_FAIL', 'add_seed_bag_fail')]:
                # Per day
                cur = conn.execute(f"""
                    SELECT substr(Timestamp, 1, 10) as day, COUNT(*) FROM ApiMetrics
                    WHERE EventType=? GROUP BY day ORDER BY day DESC
                """, (event,))
                for row in cur.fetchall():
                    stats[key]['per_day'][row[0]] = row[1]
                # Per week
                cur = conn.execute(f"""
                    SELECT strftime('%Y-W%W', Timestamp) as week, COUNT(*) FROM ApiMetrics
                    WHERE EventType=? GROUP BY week ORDER BY week DESC
                """, (event,))
                for row in cur.fetchall():
                    stats[key]['per_week'][row[0]] = row[1]
                # Per month
                cur = conn.execute(f"""
                    SELECT substr(Timestamp, 1, 7) as month, COUNT(*) FROM ApiMetrics
                    WHERE EventType=? GROUP BY month ORDER BY month DESC
                """, (event,))
                for row in cur.fetchall():
                    stats[key]['per_month'][row[0]] = row[1]
        return jsonify(stats)


    # --- API: List Sessions (admin only) ---
    @app.route('/api/list_sessions', methods=['GET'])
    @rbac_required(['admin'])
    def api_list_sessions():
        from backend.db_handler import get_db
        sessions = []
        with get_db() as conn:
            for row in conn.execute('SELECT SessionID, UserID, Token, IssuedAt, LastActivity, Status FROM Sessions'):
                sessions.append({
                    'session_id': row[0],
                    'user_id': row[1],
                    'token': row[2],
                    'issued_at': row[3],
                    'last_activity': row[4],
                    'status': row[5]
                })
        return jsonify({'sessions': sessions})

    # --- API: Revoke Session (admin only) ---
    @app.route('/api/revoke_session', methods=['POST'])
    @rbac_required(['admin'])
    def api_revoke_session():
        from backend.db_handler import get_db
        data = request.get_json()
        session_id = data.get('session_id')
        if not session_id:
            return jsonify({'error': 'Missing session_id'}), 400
        with get_db() as conn:
            conn.execute('UPDATE Sessions SET Status = ? WHERE SessionID = ?', ('revoked', session_id))
        return jsonify({'success': True})

    # --- API: Change User Role (RBAC management) ---
    @app.route('/api/change_user_role', methods=['POST'])
    @rbac_required(['admin'])
    def api_change_user_role():
        from backend.db_handler import get_db
        data = request.get_json()
        user_id = data.get('user_id')
        new_role = data.get('new_role')
        if not user_id or not new_role:
            return jsonify({'error': 'Missing user_id or new_role'}), 400
        if new_role not in ['admin', 'distributor', 'farmer']:
            return jsonify({'error': 'Invalid role'}), 400
        with get_db() as conn:
            conn.execute('UPDATE Users SET Role = ? WHERE UserID = ?', (new_role, user_id))
        return jsonify({'success': True})
    # --- API: List Users (admin only) ---


    @app.route('/api/list_users', methods=['GET'])
    @rbac_required(['admin'])
    def api_list_users():
        from backend.db_handler import get_db
        users = []
        with get_db() as conn:
            for row in conn.execute('SELECT UserID, Role, Name, Phone FROM Users'):
                users.append({
                    'user_id': row[0],
                    'role': row[1],
                    'name': row[2],
                    'phone': ('Protected (Fernet)' if isinstance(row[3], str) and row[3].startswith('gAAAAAB') else (row[3] or ''))
                })
        return jsonify({'users': users})

    # --- API: Remove User (admin only) ---
    @app.route('/api/remove_user', methods=['POST'])
    @rbac_required(['admin'])
    def api_remove_user():
        from backend.db_handler import get_db
        data = request.get_json()
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({'error': 'Missing user_id'}), 400
        with get_db() as conn:
            conn.execute('DELETE FROM Users WHERE UserID = ?', (user_id,))
        return jsonify({'success': True})

    # --- API: Verify Tamper-Evident Log Chain ---
    from backend.db_handler import verify_log_chain
    @app.route('/api/verify_log_chain', methods=['GET'])
    @rbac_required(['admin'])
    def api_verify_log_chain():
        valid, tamper_index = verify_log_chain()
        if valid:
            return jsonify({'valid': True, 'message': 'Log chain is intact.'})
        else:
            return jsonify({'valid': False, 'message': f'Log tampering detected at log index {tamper_index}.'}), 400

    # --- Login Page Route ---
    @app.route('/login')
    def login_page():
        return render_template('login.html')
    import os
    import jwt
    from datetime import datetime, timedelta
    from backend.db_handler import get_user
    from backend.secrets import SECRET_KEY
    from functools import wraps

    def generate_token(user_id, role, expires_in=15):
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': datetime.utcnow() + timedelta(minutes=expires_in)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    def decode_token(token):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    from backend.security_monitor import user_api_rate_limit

    def rbac_required(roles):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                auth = request.headers.get('Authorization', None)
                if not auth or not auth.startswith('Bearer '):
                    return jsonify({'error': 'Missing or invalid token'}), 401
                token = auth.split(' ')[1]
                data = decode_token(token)
                if not data or data.get('role') not in roles:
                    return jsonify({'error': 'Unauthorized'}), 403
                # API abuse monitoring: limit per user
                user_id = data.get('user_id')
                if user_api_rate_limit(user_id):
                    return jsonify({'error': 'Too many requests, slow down.'}), 429
                request.user = data
                return f(*args, **kwargs)
            return wrapper
        return decorator

    # --- API: Unified Activity Feed (SIEM-lite) ---
    import glob
    @app.route('/api/activity_feed', methods=['GET'])
    @rbac_required(['admin'])
    def api_activity_feed():
        logs = []
        import os
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        LOGS_DIR = os.path.abspath(os.path.join(BASE_DIR, '..', 'logs'))
        log_files = [
            os.path.join(LOGS_DIR, 'security_logs.txt'),
            os.path.join(LOGS_DIR, 'transaction_logs.txt'),
            os.path.join(LOGS_DIR, 'fraud_logs.txt')
        ]
        # Read from text log files (absolute paths)
        for log_path in log_files:
            try:
                with open(log_path, 'r') as f:
                    for line in f.readlines():
                        logs.append({'file': os.path.basename(log_path), 'line': line.strip(), 'source': 'file'})
            except Exception:
                pass
        # Read from database logs (add_user, add_seed_bag, etc)
        from backend.db_handler import get_logs
        db_logs = get_logs()
        # db_logs: (Action, BagID, Result, Timestamp)
        for row in db_logs:
            # row: (LogID, Action, BagID, Result, Timestamp)
            if len(row) == 5:
                _, action, bag_id, result, timestamp = row
            elif len(row) == 4:
                action, bag_id, result, timestamp = row
            else:
                continue
            line = f"[{timestamp}] {action} | BagID: {bag_id} | {result}"
            logs.append({'file': 'db', 'line': line, 'source': 'db'})
        # Sort by timestamp (try to extract from line, fallback to order)
        def extract_time(entry):
            import re
            m = re.match(r'\[(.*?)\]', entry['line'])
            return m.group(1) if m else ''
        logs.sort(key=extract_time, reverse=True)
        return jsonify({'activity': logs[:100]})  # Return latest 100 events
    from backend.security_monitor import user_api_rate_limit
    from backend.security_monitor import log_role_change

    # --- API: Export Security Log with Hash Verification ---
    @app.route('/api/export_security_log', methods=['GET'])
    @rbac_required(['admin'])
    def api_export_security_log():
        log_path = 'logs/security_logs.txt'
        try:
            with open(log_path, 'r') as f:
                lines = f.readlines()
            # Verify hash chain
            prev_hash = ''
            for i, line in enumerate(lines):
                if 'HASH=' in line:
                    msg, hashval = line.rsplit('HASH=', 1)
                    msg = msg.strip()
                    hashval = hashval.strip()
                    expected = hashlib.sha256((msg+prev_hash).encode()).hexdigest()
                    if hashval != expected:
                        return jsonify({'error': f'Log tampering detected at line {i+1}'}), 400
                    prev_hash = hashval
            return app.response_class(''.join(lines), mimetype='text/plain')
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    from backend.security_monitor import log_login_event, log_transfer_event
    from backend.security_monitor import record_failed_login, is_account_locked, rate_limit
    from backend.security_monitor import simulate_sms_ussd_verification

    from backend.fraud_detector import detect_fraud_for_bag

    # --- API: Run Fraud Detection for a Bag ---
    @app.route('/api/detect_fraud', methods=['POST'])
    def api_detect_fraud():
        data = request.get_json()
        bag_id = data.get('bag_id')
        if not bag_id:
            return jsonify({'error': 'Missing bag_id'}), 400
        found = detect_fraud_for_bag(bag_id)
        return jsonify({'fraud_detected': found})

    # --- Distributor Dashboard Route ---
    @app.route('/distributor_dashboard')
    def distributor_dashboard():
        return render_template('distributor_dashboard.html')

    # --- Admin Dashboard Route ---
    @app.route('/admin_dashboard')
    def admin_dashboard():
        return render_template('admin_dashboard.html')

    # --- Farmer Dashboard Route ---
    @app.route('/farmer_dashboard')
    def farmer_dashboard():
        return render_template('farmer_dashboard.html')

    # --- API: Add User (for testing/management) ---
    from backend.db_handler import add_user
    @app.route('/api/add_user', methods=['POST'])
    def api_add_user():
        import hashlib
        from backend.db_handler import log_api_metric
        data = request.get_json()
        user_id = data.get('user_id')
        role = data.get('role')
        name = data.get('name', '')
        phone = data.get('phone', '')
        password = data.get('password')
        if not user_id or not role or not password:
            log_api_metric('ADD_USER_FAIL', user_id, context={'reason': 'missing_fields'})
            return jsonify({'error': 'Missing user_id, role, or password'}), 400
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        try:
            # Check if user exists and role is changing
            existing = get_user(user_id)
            if existing and existing[1] != role:
                log_role_change(user_id, existing[1], role)
            elif not existing and role == 'admin':
                log_role_change(user_id, 'none', 'admin')
            add_user(user_id, role, name, phone, password_hash)
            # Log user addition
            from backend.db_handler import add_log
            from datetime import datetime
            add_log('ADD_USER', '', f'{user_id}:{role}', datetime.utcnow().isoformat() + 'Z')
            log_api_metric('ADD_USER_SUCCESS', user_id, context={'role': role, 'name': name, 'phone': phone})
            return jsonify({'success': True, 'message': 'User added.'})
        except Exception as e:
            log_api_metric('ADD_USER_FAIL', user_id, context={'reason': str(e)})
            return jsonify({'error': str(e)}), 500

    # --- JWT Auth Setup ---
    import jwt
    from datetime import datetime, timedelta
    from backend.db_handler import get_user
    from backend.secrets import SECRET_KEY
    from functools import wraps


    # Session management: short expiry, refresh endpoint
    def generate_token(user_id, role, expires_in=15):
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': datetime.utcnow() + timedelta(minutes=expires_in)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

    @app.route('/api/refresh_token', methods=['POST'])
    @rbac_required(['admin', 'distributor', 'farmer'])
    def api_refresh_token():
        auth = request.headers.get('Authorization', None)
        if not auth or not auth.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        token = auth.split(' ')[1]
        data = decode_token(token)
        if not data:
            return jsonify({'error': 'Invalid or expired token'}), 401
        new_token = generate_token(data['user_id'], data['role'])
        return jsonify({'token': new_token})

    def decode_token(token):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def rbac_required(roles):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                auth = request.headers.get('Authorization', None)
                if not auth or not auth.startswith('Bearer '):
                    return jsonify({'error': 'Missing or invalid token'}), 401
                token = auth.split(' ')[1]
                data = decode_token(token)
                if not data or data.get('role') not in roles:
                    return jsonify({'error': 'Unauthorized'}), 403
                # API abuse monitoring: limit per user
                user_id = data.get('user_id')
                if user_api_rate_limit(user_id):
                    return jsonify({'error': 'Too many requests, slow down.'}), 429
                request.user = data
                return f(*args, **kwargs)
            return wrapper
        return decorator

    # --- API: Login ---
    import hashlib
    @app.route('/api/login', methods=['POST'])
    def api_login():
        data = request.get_json()
        user_id = data.get('user_id')
        password = data.get('password')
        from backend.db_handler import log_api_metric
        if not user_id or not password:
            log_api_metric('LOGIN_FAIL', user_id, context={'reason': 'missing_user_or_password'})
            return jsonify({'error': 'Missing user_id or password'}), 400
        # Rate limit by IP
        ip = request.remote_addr
        if rate_limit(ip, max_per_min=10):
            log_api_metric('LOGIN_FAIL', user_id, context={'reason': 'rate_limited', 'ip': ip})
            return jsonify({'error': 'Too many login attempts, try later.'}), 429
        if is_account_locked(user_id):
            log_api_metric('LOGIN_FAIL', user_id, context={'reason': 'account_locked'})
            return jsonify({'error': 'Account locked due to repeated failures. Try again later.'}), 403
        user = get_user(user_id)
        if not user:
            record_failed_login(user_id)
            log_api_metric('LOGIN_FAIL', user_id, context={'reason': 'user_not_found'})
            return jsonify({'error': 'User not found'}), 404
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user[4] != password_hash:
            record_failed_login(user_id)
            log_api_metric('LOGIN_FAIL', user_id, context={'reason': 'invalid_password'})
            return jsonify({'error': 'Invalid password'}), 403
        ip = request.remote_addr
        user_agent = request.headers.get('User-Agent', '')
        token = generate_token(user_id, user[1])
        log_login_event(user_id, ip, user_agent)
        # Record session in Sessions table
        from backend.db_handler import get_db
        import datetime
        now = datetime.datetime.utcnow().isoformat()
        with get_db() as conn:
            conn.execute('INSERT INTO Sessions (UserID, Token, IssuedAt, LastActivity, Status) VALUES (?, ?, ?, ?, ?)',
                         (user_id, token, now, now, 'active'))
        log_api_metric('LOGIN_SUCCESS', user_id, context={'ip': ip, 'user_agent': user_agent})
        return jsonify({'token': token, 'role': user[1]})

    # Example: Protect logs endpoint for admin only
    @app.route('/api/protected_logs', methods=['GET'])
    @rbac_required(['admin'])
    def api_protected_logs():
        logs = get_logs()
        return jsonify({'logs': logs})

    # --- API: Get Logs ---
    from backend.db_handler import get_logs
    @app.route('/api/logs', methods=['GET'])
    def api_get_logs():
        logs = get_logs()
        return jsonify({'logs': logs})

    # --- API: Analytics (basic example) ---
    from backend.db_handler import get_transactions_by_bag, get_fraud_alerts
    @app.route('/api/analytics', methods=['GET'])
    def api_analytics():
        # Example: count of all transactions and fraud alerts
        # (Expand with more analytics as needed)
        bag_id = request.args.get('bag_id')
        tx_count = len(get_transactions_by_bag(bag_id)) if bag_id else 0
        fraud_count = len(get_fraud_alerts())
        return jsonify({
            'transactions_for_bag': tx_count,
            'total_fraud_alerts': fraud_count
        })

    # --- API: Add Seed Bag (for testing) ---
    from backend.db_handler import add_seed_bag
    @app.route('/api/add_seed_bag', methods=['POST'])
    def api_add_seed_bag():
        from backend.db_handler import log_api_metric
        data = request.get_json()
        bag_id = data.get('bag_id')
        batch_id = data.get('batch_id', 'BATCH1')
        owner_id = data.get('owner_id')
        status = data.get('status', 'ACTIVE')
        from datetime import datetime
        created_at = data.get('created_at', datetime.utcnow().isoformat() + 'Z')
        if not bag_id or not owner_id:
            log_api_metric('ADD_SEED_BAG_FAIL', None, bag_id, batch_id, context={'reason': 'missing_bag_or_owner'})
            return jsonify({'error': 'Missing bag_id or owner_id'}), 400
        try:
            add_seed_bag(bag_id, batch_id, owner_id, status, created_at)
            # Log seed batch addition
            from backend.db_handler import add_log
            add_log('ADD_SEED_BAG', bag_id, f'{batch_id}:{owner_id}', created_at)
            log_api_metric('ADD_SEED_BAG_SUCCESS', owner_id, bag_id, batch_id, context={'status': status})
            return jsonify({'success': True, 'message': 'Seed bag added.'})
        except Exception as e:
            log_api_metric('ADD_SEED_BAG_FAIL', owner_id, bag_id, batch_id, context={'reason': str(e)})
            return jsonify({'error': str(e)}), 500
    # --- API: List Batches (admin only) ---
    @app.route('/api/list_batches', methods=['GET'])
    @rbac_required(['admin'])
    def api_list_batches():
        from backend.db_handler import get_db
        batches = []
        with get_db() as conn:
            for row in conn.execute('SELECT BagID, BatchID, OwnerID, Status, CreatedAt FROM SeedBags'):
                batches.append({
                    'bag_id': row[0],
                    'batch_id': row[1],
                    'owner_id': ('Protected (Fernet)' if isinstance(row[2], str) and row[2].startswith('gAAAAAB') else (row[2] or '')),
                    'status': row[3],
                    'created_at': row[4]
                })
        return jsonify({'batches': batches})


    # --- Ownership Transfer API ---
    @app.route('/api/transfer_ownership', methods=['POST'])
    def api_transfer_ownership():
        from backend.db_handler import log_api_metric
        data = request.get_json()
        bag_id = data.get('bag_id')
        from_id = data.get('from_id')
        to_id = data.get('to_id')
        if not bag_id or not from_id or not to_id:
            log_api_metric('TRANSFER_FAIL', from_id, bag_id, context={'to_id': to_id, 'reason': 'missing_fields'})
            return jsonify({'error': 'Missing bag_id, from_id, or to_id'}), 400
        bag = get_seed_bag(bag_id)
        from backend.security_monitor import log_security_alert
        if not bag:
            log_security_alert(f'Transfer failed: Bag not found (BagID {bag_id}) from {from_id} to {to_id}')
            log_api_metric('TRANSFER_FAIL', from_id, bag_id, context={'to_id': to_id, 'reason': 'bag_not_found'})
            return jsonify({'error': 'Bag not found'}), 404
        if bag[2] != from_id:
            log_security_alert(f'Ownership mismatch: attempted transfer of BagID {bag_id} from {from_id} (provided) but current owner is {bag[2]}')
            log_api_metric('TRANSFER_FAIL', from_id, bag_id, context={'to_id': to_id, 'reason': 'ownership_mismatch', 'actual_owner': bag[2]})
            return jsonify({'error': 'Ownership mismatch'}), 403
        ip = request.remote_addr
        user_agent = request.headers.get('User-Agent', '')
        log_transfer_event(from_id, ip, user_agent)
        update_seed_bag_owner(bag_id, to_id)
        timestamp = datetime.datetime.utcnow().isoformat() + 'Z'
        add_transaction(bag_id, from_id, to_id, 'TRANSFER', timestamp)
        add_log('TRANSFER', bag_id, f'{from_id}->{to_id}', timestamp)
        log_security_alert(f'Successful ownership transfer: BagID {bag_id} from {from_id} to {to_id}')
        log_api_metric('TRANSFER_SUCCESS', from_id, bag_id, context={'to_id': to_id})
        return jsonify({'success': True, 'message': 'Ownership transferred.'})

    # --- Simulation SMS/USSD Endpoints ---
    def get_sms_prompt(step):
        prompts = [
            'Send the bag ID to begin:',
            'Enter the distributor phone number:',
            'Transaction verified!'
        ]
        return prompts[min(step, len(prompts)-1)]

    def get_ussd_prompt(step):
        prompts = [
            'Enter the bag ID:',
            'Enter the distributor phone number:',
            'Transaction verified!'
        ]
        return prompts[min(step, len(prompts)-1)]

    @app.route('/api/sim/sms', methods=['POST'])
    def api_sim_sms():
        data = request.get_json()
        session_id = data.get('session_id')
        message = data.get('message', '').strip()
        with sim_sms_lock:
            if not session_id or session_id not in sim_sms_sessions:
                # Start new session
                session_id = str(uuid.uuid4())
                sim_sms_sessions[session_id] = {'step': 0, 'history': [], 'bagId': '', 'distributorId': '', 'farmerId': ''}
            session = sim_sms_sessions[session_id]
            step = session['step']
            session['history'].append({'from': 'user', 'text': message})
            error = None
            # Step logic
            if step == 0:
                if not message:
                    error = 'Please enter a bag ID.'
                else:
                    session['bagId'] = message
                    session['step'] += 1
            elif step == 1:
                if not message.isdigit() or len(message) < 10:
                    error = 'Please enter a valid distributor phone number.'
                else:
                    session['distributorId'] = message
                    session['farmerId'] = message  # Farmer ID is the same as distributor phone
                    session['step'] += 1
            # Compose reply
            prompt = get_sms_prompt(session['step'])
            session['history'].append({'from': 'system', 'text': prompt})
            return jsonify({
                'session_id': session_id,
                'prompt': prompt,
                'step': session['step'],
                'error': error,
                'history': session['history'],
                'bagId': session['bagId'],
                'distributorId': session['distributorId'],
                'farmerId': session['farmerId']
            })

    @app.route('/api/sim/ussd', methods=['POST'])
    def api_sim_ussd():
        data = request.get_json()
        session_id = data.get('session_id')
        input_val = data.get('input', '').strip()
        with sim_ussd_lock:
            if not session_id or session_id not in sim_ussd_sessions:
                # Start new session
                session_id = str(uuid.uuid4())
                sim_ussd_sessions[session_id] = {'step': 0, 'bagId': '', 'distributorId': '', 'farmerId': ''}
            session = sim_ussd_sessions[session_id]
            step = session['step']
            error = None
            # Step logic
            if step == 0:
                if not input_val:
                    error = 'Please enter a bag ID.'
                else:
                    session['bagId'] = input_val
                    session['step'] += 1
            elif step == 1:
                if not input_val.isdigit() or len(input_val) < 10:
                    error = 'Please enter a valid distributor phone number.'
                else:
                    session['distributorId'] = input_val
                    session['farmerId'] = input_val
                    session['step'] += 1
            prompt = get_ussd_prompt(session['step'])
            return jsonify({
                'session_id': session_id,
                'prompt': prompt,
                'step': session['step'],
                'error': error,
                'bagId': session['bagId'],
                'distributorId': session['distributorId'],
                'farmerId': session['farmerId']
            })


