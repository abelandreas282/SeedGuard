
import hmac
import hashlib
import time
from backend.secrets import SECRET_KEY

def verify_otp(bag_id, otp, window_seconds=300, allowed_drift=1):
	"""
	Verifies OTP for bag_id. Allows for time drift (previous, current, next window).
	Returns True if valid, False otherwise.
	"""
	now = int(time.time() // window_seconds)
	for drift in range(-allowed_drift, allowed_drift+1):
		ts = now + drift
		msg = f"{bag_id}:{ts}".encode()
		expected_otp = hmac.new(SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()[:6].upper()
		if hmac.compare_digest(expected_otp, otp.upper()):
			return True
	return False
# Removed: OTP verifier is no longer used in the system.
