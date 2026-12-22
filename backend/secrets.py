

# WARNING: In production, load this from environment or a secure vault!
SECRET_KEY = "supersecretkey123"  # Change this in production


# Encryption utilities
from cryptography.fernet import Fernet

# Use a fixed key for Fernet encryption (generated securely)
FERNET_KEY = b'V2sE39b-N0hnvgQgA0i62s8xXW3UmGE0HRWuAnlrfEs='
fernet = Fernet(FERNET_KEY)

def encrypt_value(value):
	if value is None:
		return None
	return fernet.encrypt(value.encode()).decode()

def decrypt_value(token):
	if token is None:
		return None
	return fernet.decrypt(token.encode()).decode()
