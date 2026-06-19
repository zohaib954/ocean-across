from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status

from apps.users.models import UserProfile
from apps.users.otp import generate_otp, verify_otp
from tests.factories import make_seeker, make_facilitator, auth_client


class SignupTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/auth/signup"

    @patch("apps.users.views.send_otp_email.delay")
    def test_signup_seeker_success(self, mock_email):
        res = self.client.post(self.url, {
            "email": "seeker@test.com",
            "password": "Test1234!",
            "role": "Seeker",
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("email", res.data)
        self.assertTrue(User.objects.filter(email="seeker@test.com").exists())
        self.assertTrue(mock_email.called)

    @patch("apps.users.views.send_otp_email.delay")
    def test_signup_facilitator_success(self, mock_email):
        res = self.client.post(self.url, {
            "email": "facilitator@test.com",
            "password": "Test1234!",
            "role": "Facilitator",
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        profile = UserProfile.objects.get(user__email="facilitator@test.com")
        self.assertEqual(profile.role, "Facilitator")

    def test_signup_rejects_username_field(self):
        res = self.client.post(self.url, {
            "email": "x@test.com",
            "password": "Test1234!",
            "role": "Seeker",
            "username": "hacker",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "invalid_field")

    def test_signup_duplicate_email(self):
        make_seeker(email="dup@test.com")
        res = self.client.post(self.url, {
            "email": "dup@test.com",
            "password": "Test1234!",
            "role": "Seeker",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_invalid_role(self):
        res = self.client.post(self.url, {
            "email": "bad@test.com",
            "password": "Test1234!",
            "role": "Admin",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_weak_password(self):
        res = self.client.post(self.url, {
            "email": "weak@test.com",
            "password": "123",
            "role": "Seeker",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_missing_fields(self):
        res = self.client.post(self.url, {"email": "missing@test.com"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("apps.users.views.send_otp_email.delay")
    def test_user_not_verified_after_signup(self, mock_email):
        self.client.post(self.url, {
            "email": "unverified@test.com",
            "password": "Test1234!",
            "role": "Seeker",
        })
        profile = UserProfile.objects.get(user__email="unverified@test.com")
        self.assertFalse(profile.is_email_verified)


class OTPTests(TestCase):
    """Unit tests for OTP service layer."""

    def setUp(self):
        self.email = "otp_user@test.com"

    def test_generate_and_verify_otp_success(self):
        otp = generate_otp(self.email)
        self.assertEqual(len(otp), 6)
        success, error = verify_otp(self.email, otp)
        self.assertTrue(success)
        self.assertEqual(error, "")

    def test_wrong_otp_returns_invalid(self):
        generate_otp(self.email)
        success, error = verify_otp(self.email, "000000")
        self.assertFalse(success)
        self.assertEqual(error, "otp_invalid")

    def test_max_attempts_locks_otp(self):
        """After MAX_ATTEMPTS wrong tries the OTP is locked/deleted."""
        generate_otp(self.email)
        results = []
        for _ in range(3):
            results.append(verify_otp(self.email, "000000"))
        # The third attempt should trigger max_attempts
        last_error = results[-1][1]
        self.assertIn(last_error, ["otp_max_attempts", "otp_invalid"])
        # After 3 attempts OTP should be gone (expired or locked)
        success, error = verify_otp(self.email, "000000")
        self.assertFalse(success)
        self.assertIn(error, ["otp_expired", "otp_max_attempts"])

    def test_expired_otp_returns_expired(self):
        # Verify without generating — simulates expired/missing OTP
        success, error = verify_otp("nokey@test.com", "123456")
        self.assertFalse(success)
        self.assertEqual(error, "otp_expired")

    def test_otp_deleted_after_success(self):
        otp = generate_otp(self.email)
        verify_otp(self.email, otp)
        # Second attempt should fail — OTP deleted on success
        success, error = verify_otp(self.email, otp)
        self.assertFalse(success)
        self.assertEqual(error, "otp_expired")


class VerifyEmailTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/auth/verify-email"

    @patch("apps.users.views.send_otp_email.delay")
    def test_verify_email_success(self, mock_email):
        user = make_seeker(email="verify@test.com", verified=False)
        otp = generate_otp(user.email)
        res = self.client.post(self.url, {"email": user.email, "otp": otp})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.is_email_verified)

    def test_verify_wrong_otp(self):
        user = make_seeker(email="wrongotp@test.com", verified=False)
        generate_otp(user.email)
        res = self.client.post(self.url, {"email": user.email, "otp": "000000"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "otp_invalid")

    def test_verify_already_verified(self):
        user = make_seeker(email="already@test.com", verified=True)
        otp = generate_otp(user.email)
        res = self.client.post(self.url, {"email": user.email, "otp": otp})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "already_verified")

    def test_verify_nonexistent_email(self):
        res = self.client.post(self.url, {"email": "ghost@test.com", "otp": "123456"})
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class LoginTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/auth/login"

    def test_login_success(self):
        make_seeker(email="login@test.com", verified=True)
        res = self.client.post(self.url, {
            "email": "login@test.com",
            "password": "Test1234!",
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", res.data)
        self.assertIn("refresh_token", res.data)
        self.assertIn("role", res.data)

    def test_login_unverified_blocked(self):
        make_seeker(email="unverified@test.com", verified=False)
        res = self.client.post(self.url, {
            "email": "unverified@test.com",
            "password": "Test1234!",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        # Error code may be nested in list or direct dict
        data = res.data
        if isinstance(data, list):
            self.assertIn("email_not_verified", str(data))
        else:
            self.assertIn("email_not_verified", str(data))

    def test_login_wrong_password(self):
        make_seeker(email="wrongpw@test.com", verified=True)
        res = self.client.post(self.url, {
            "email": "wrongpw@test.com",
            "password": "WrongPass!",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("invalid_credentials", str(res.data))

    def test_login_nonexistent_user(self):
        res = self.client.post(self.url, {
            "email": "ghost@test.com",
            "password": "Test1234!",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_correct_role(self):
        make_facilitator(email="fac@test.com", verified=True)
        res = self.client.post(self.url, {
            "email": "fac@test.com",
            "password": "Test1234!",
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["role"], "Facilitator")


class RefreshTokenTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/auth/refresh"

    def test_refresh_token_success(self):
        make_seeker(email="refresh@test.com", verified=True)
        login_res = self.client.post("/auth/login", {
            "email": "refresh@test.com",
            "password": "Test1234!",
        })
        refresh_token = login_res.data["refresh_token"]
        res = self.client.post(self.url, {"refresh_token": refresh_token})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", res.data)

    def test_refresh_invalid_token(self):
        res = self.client.post(self.url, {"refresh_token": "invalid.token.here"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_missing_token(self):
        res = self.client.post(self.url, {})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class MeViewTests(TestCase):

    def setUp(self):
        self.url = "/auth/me"

    def test_me_returns_profile(self):
        user = make_seeker(email="me@test.com")
        client = auth_client(user)
        res = client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], "me@test.com")
        self.assertEqual(res.data["role"], "Seeker")

    def test_me_requires_auth(self):
        client = APIClient()
        res = client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
