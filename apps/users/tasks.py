from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def send_otp_email(self, email: str, otp: str):
    """
    Send OTP verification email via Mailtrap.
    Retries up to 3 times on failure.
    """
    try:
        send_mail(
            subject="Your Ocean Across Verification Code",
            message=(
                f"Hi,\n\n"
                f"Your verification code is: {otp}\n\n"
                f"This code expires in 5 minutes.\n"
                f"Do not share this code with anyone.\n\n"
                f"— Ocean Across Team"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception as exc:
        raise self.retry(exc=exc)
