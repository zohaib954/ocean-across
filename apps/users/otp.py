import random
import string
from django.core.cache import cache
from django.conf import settings


OTP_TTL = getattr(settings, "OTP_TTL_SECONDS", 300)       # 5 min
MAX_ATTEMPTS = getattr(settings, "OTP_MAX_ATTEMPTS", 3)


def _otp_key(email: str) -> str:
    return f"otp:{email}"


def _attempts_key(email: str) -> str:
    return f"otp_attempts:{email}"


def generate_otp(email: str) -> str:
    """
    Generate a 6-digit OTP, store it in Redis with TTL.
    Resets attempt counter on fresh generation.
    """
    otp = "".join(random.choices(string.digits, k=6))
    cache.set(_otp_key(email), otp, timeout=OTP_TTL)
    cache.set(_attempts_key(email), 0, timeout=OTP_TTL)
    return otp


def verify_otp(email: str, otp: str) -> tuple[bool, str]:
    """
    Verify OTP for an email.
    Returns (success: bool, error_code: str)
    error_code is empty string on success.
    """
    attempts_key = _attempts_key(email)
    otp_key = _otp_key(email)

    stored_otp = cache.get(otp_key)
    if stored_otp is None:
        return False, "otp_expired"

    attempts = cache.get(attempts_key, 0)
    if attempts >= MAX_ATTEMPTS:
        cache.delete(otp_key)
        cache.delete(attempts_key)
        return False, "otp_max_attempts"

    if stored_otp != otp:
        cache.incr(attempts_key)
        remaining = MAX_ATTEMPTS - (attempts + 1)
        if remaining <= 0:
            cache.delete(otp_key)
            cache.delete(attempts_key)
            return False, "otp_max_attempts"
        return False, "otp_invalid"

    # Success — clean up
    cache.delete(otp_key)
    cache.delete(attempts_key)
    return True, ""


def delete_otp(email: str):
    cache.delete(_otp_key(email))
    cache.delete(_attempts_key(email))
