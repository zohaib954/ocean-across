from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_enrollment_followup_email(self, enrollment_id: str):
    """
    Sent 1 hour after enrollment confirmation.
    """
    try:
        from .models import Enrollment
        enrollment = Enrollment.objects.select_related(
            "seeker", "event"
        ).get(id=enrollment_id, status="enrolled")

        send_mail(
            subject=f"You're enrolled in: {enrollment.event.title}",
            message=(
                f"Hi {enrollment.seeker.first_name or enrollment.seeker.email},\n\n"
                f"This is a confirmation that you're enrolled in:\n\n"
                f"  Event   : {enrollment.event.title}\n"
                f"  Location: {enrollment.event.location}\n"
                f"  Starts  : {enrollment.event.starts_at.strftime('%Y-%m-%d %H:%M UTC')}\n"
                f"  Ends    : {enrollment.event.ends_at.strftime('%Y-%m-%d %H:%M UTC')}\n\n"
                f"We look forward to seeing you there!\n\n"
                f"— Ocean Across Team"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[enrollment.seeker.email],
            fail_silently=False,
        )
    except Enrollment.DoesNotExist:
        # Enrollment was canceled before email sent — skip silently
        return
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_event_reminder_email(self, enrollment_id: str):
    """
    Sent 1 hour before event starts.
    """
    try:
        from .models import Enrollment
        enrollment = Enrollment.objects.select_related(
            "seeker", "event"
        ).get(id=enrollment_id, status="enrolled")

        # Safety check — don't send if event already started
        if enrollment.event.starts_at <= timezone.now():
            return

        send_mail(
            subject=f"Reminder: {enrollment.event.title} starts in 1 hour!",
            message=(
                f"Hi {enrollment.seeker.first_name or enrollment.seeker.email},\n\n"
                f"Your event is starting soon!\n\n"
                f"  Event   : {enrollment.event.title}\n"
                f"  Location: {enrollment.event.location}\n"
                f"  Starts  : {enrollment.event.starts_at.strftime('%Y-%m-%d %H:%M UTC')}\n\n"
                f"See you there!\n\n"
                f"— Ocean Across Team"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[enrollment.seeker.email],
            fail_silently=False,
        )
    except Enrollment.DoesNotExist:
        return
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task
def schedule_event_reminders():
    """
    Celery Beat periodic task — runs every 5 minutes.
    Finds events starting in ~1 hour and sends reminders
    to all enrolled seekers who haven't been reminded yet.
    Uses a Redis flag to avoid duplicate sends.
    """
    from django.core.cache import cache
    from .models import Enrollment
    from datetime import timedelta

    now = timezone.now()
    window_start = now + timedelta(minutes=55)
    window_end = now + timedelta(minutes=65)

    enrollments = Enrollment.objects.select_related(
        "seeker", "event"
    ).filter(
        status="enrolled",
        event__starts_at__gte=window_start,
        event__starts_at__lte=window_end,
    )

    for enrollment in enrollments:
        cache_key = f"reminder_sent:{enrollment.id}"
        if cache.get(cache_key):
            continue  # Already sent

        send_event_reminder_email.delay(str(enrollment.id))
        # Mark as sent for 2 hours to prevent duplicate
        cache.set(cache_key, True, timeout=7200)
