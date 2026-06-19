from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    SignupSerializer,
    VerifyEmailSerializer,
    LoginSerializer,
    UserProfileSerializer,
)
from .otp import generate_otp, verify_otp
from .tasks import send_otp_email


class SignupView(APIView):
    """
    POST /auth/signup
    Creates unverified user and sends OTP to email.
    Does NOT accept username.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        # Block username from being passed in
        if "username" in request.data:
            return Response(
                {"detail": "username field is not accepted.", "code": "invalid_field"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate OTP and send via Celery
        otp = generate_otp(user.email)
        send_otp_email.delay(user.email, otp)

        return Response(
            {
                "detail": "Account created. A 6-digit OTP has been sent to your email.",
                "email": user.email,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyEmailView(APIView):
    """
    POST /auth/verify-email
    Validates OTP, marks email as verified.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        # Confirm user exists
        try:
            user = User.objects.select_related("profile").get(email=email)
        except User.DoesNotExist:
            return Response(
                {"detail": "No account found with this email.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.profile.is_email_verified:
            return Response(
                {"detail": "Email is already verified.", "code": "already_verified"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        success, error_code = verify_otp(email, otp)

        if not success:
            messages = {
                "otp_expired": "OTP has expired. Please request a new one.",
                "otp_invalid": "Invalid OTP. Please try again.",
                "otp_max_attempts": "Too many failed attempts. Please request a new OTP.",
            }
            return Response(
                {"detail": messages.get(error_code, "OTP verification failed."), "code": error_code},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.profile.is_email_verified = True
        user.profile.save(update_fields=["is_email_verified"])

        return Response(
            {"detail": "Email verified successfully. You can now log in."},
            status=status.HTTP_200_OK,
        )


class ResendOTPView(APIView):
    """
    POST /auth/resend-otp
    Resends OTP for unverified accounts.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "").lower().strip()
        if not email:
            return Response(
                {"detail": "email is required.", "code": "required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.select_related("profile").get(email=email)
        except User.DoesNotExist:
            return Response(
                {"detail": "No account found with this email.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.profile.is_email_verified:
            return Response(
                {"detail": "Email is already verified.", "code": "already_verified"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp = generate_otp(user.email)
        send_otp_email.delay(user.email, otp)

        return Response(
            {"detail": "A new OTP has been sent to your email."},
            status=status.HTTP_200_OK,
        )


class LoginView(APIView):
    """
    POST /auth/login
    Returns JWT access + refresh tokens.
    Unverified users are blocked here.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "access_token": str(refresh.access_token),
                "refresh_token": str(refresh),
                "role": user.profile.role,
            },
            status=status.HTTP_200_OK,
        )


class RefreshTokenView(APIView):
    """
    POST /auth/refresh
    Rotates refresh token and returns new access token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get("refresh_token")
        if not refresh_token:
            return Response(
                {"detail": "refresh_token is required.", "code": "required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)
            return Response(
                {
                    "access_token": str(refresh.access_token),
                    "refresh_token": str(refresh),
                },
                status=status.HTTP_200_OK,
            )
        except Exception:
            return Response(
                {"detail": "Invalid or expired refresh token.", "code": "token_invalid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class MeView(APIView):
    """
    GET /auth/me
    Returns authenticated user's profile.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user.profile)
        return Response(serializer.data)
