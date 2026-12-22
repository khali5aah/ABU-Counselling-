import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque

_lock = threading.Lock()
_client_salt = secrets.token_bytes(32)
_starts_by_number = defaultdict(deque)
_starts_by_client = defaultdict(deque)
_attempts_by_challenge = {}
_last_pruned_at = 0


def _client_key(remote_addr):
    return hmac.new(
        _client_salt,
        (remote_addr or "unknown").encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def admit_start(phone_number, remote_addr, now=None):
    global _last_pruned_at
    now = time.monotonic() if now is None else now
    client_key = _client_key(remote_addr)
    with _lock:
        if now - _last_pruned_at >= 3600:
            for counts in (_starts_by_number, _starts_by_client):
                expired = [
                    key
                    for key, window in counts.items()
                    if not window or now - window[-1] >= 3600
                ]
                for key in expired:
                    counts.pop(key, None)
            _last_pruned_at = now
        for counts, key, limit in (
            (_starts_by_number, phone_number, 3),
            (_starts_by_client, client_key, 30),
        ):
            window = counts[key]
            while window and now - window[0] >= 3600:
                window.popleft()
            if not window:
                counts.pop(key, None)
                window = counts[key]
            if len(window) >= limit:
                return False
        _starts_by_number[phone_number].append(now)
        _starts_by_client[client_key].append(now)
        return True


def record_wrong_attempt(challenge_id, now=None):
    now = time.monotonic() if now is None else now
    with _lock:
        attempts, updated_at = _attempts_by_challenge.get(challenge_id, (0, now))
        if now - updated_at >= 600:
            attempts = 0
        attempts += 1
        if attempts == 1:
            stale = [
                key
                for key, (_, updated) in _attempts_by_challenge.items()
                if now - updated >= 600
            ]
            for key in stale:
                _attempts_by_challenge.pop(key, None)
        _attempts_by_challenge[challenge_id] = (attempts, now)
        return attempts >= 5


def is_blocked(challenge_id, now=None):
    now = time.monotonic() if now is None else now
    with _lock:
        attempts, updated_at = _attempts_by_challenge.get(challenge_id, (0, now))
        if now - updated_at >= 600:
            _attempts_by_challenge.pop(challenge_id, None)
            return False
        return attempts >= 5


def clear_attempts(challenge_id):
    with _lock:
        _attempts_by_challenge.pop(challenge_id, None)


def reset_rate_limits():
    global _last_pruned_at
    with _lock:
        _starts_by_number.clear()
        _starts_by_client.clear()
        _attempts_by_challenge.clear()
        _last_pruned_at = 0
