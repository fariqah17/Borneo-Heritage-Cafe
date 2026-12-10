"""Teaching-only PIN verification; each stall has an independently changeable PIN.

A local staff PIN is NOT production authentication. No remote admin API is provided.
"""
import hashlib
import hmac
import secrets
import time
from .models import ValidationError

DEFAULT_DEMO_PIN = "1234"  # change before any real operation
SESSION_SECONDS = 30 * 60

def digest_pin(pin, salt):
    """Create a PBKDF2 digest without storing the clear-text PIN in SQLite."""
    return hashlib.pbkdf2_hmac('sha256', str(pin).encode(), bytes.fromhex(salt), 120000).hex()

def make_pin(pin):
    if not (str(pin).isdigit() and 4 <= len(str(pin)) <= 10):
        raise ValidationError('PIN must contain 4 to 10 digits.')
    salt = secrets.token_hex(16)
    return salt, digest_pin(pin, salt)

def pin_matches(pin, record):
    return hmac.compare_digest(digest_pin(pin, record['salt']), record['pin_hash'])

class StaffSessions:
    """Short-lived local staff authorizations limited to one stall or management."""
    def __init__(self):
        self.active = {}

    def grant(self, stall_id):
        token=secrets.token_urlsafe(32)
        self.active[token]=(stall_id,time.monotonic()+SESSION_SECONDS)
        return token

    def require(self,token,stall_id):
        info=self.active.get(token)
        if not info or info[1] < time.monotonic() or (info[0] != 0 and info[0] != int(stall_id)):
            raise ValidationError('Unlock the selected stall or log in as management first.')
        return True

    def scope(self,token):
        info=self.active.get(token)
        return info[0] if info and info[1] >= time.monotonic() else None

    def revoke(self,token):
        self.active.pop(token,None)
