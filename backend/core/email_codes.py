"""One-time email codes for verifying an address and resetting a password."""

import logging
import secrets
import threading
from datetime import timedelta

from django.core.mail import send_mail
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import EmailCode

logger = logging.getLogger(__name__)

LIFETIME = timedelta(minutes=15)
MAX_ATTEMPTS = 5
MAX_PER_HOUR = 5  # codes sent to one account

SUBJECTS = {
    EmailCode.Purpose.VERIFY: 'Your KaupPilot verification code',
    EmailCode.Purpose.RESET: 'Your KaupPilot password reset code',
}


def _hash(user, purpose, code):
    return salted_hmac(f'email-code:{purpose}:{user.pk}', code, algorithm='sha256').hexdigest()


def _send(subject, body, recipient):
    try:
        send_mail(subject, body, None, [recipient])
    except Exception:
        logger.exception('Could not send the email "%s"', subject)


def send_in_background(subject, body, recipient):
    """Send without waiting, so response time doesn't reveal who has an account."""
    threading.Thread(target=_send, args=(subject, body, recipient)).start()


def send_code(user, purpose):
    now = timezone.now()
    user.email_codes.filter(created_at__lt=now - timedelta(days=1)).delete()
    recent = user.email_codes.filter(purpose=purpose, created_at__gt=now - timedelta(hours=1))
    if recent.count() >= MAX_PER_HOUR:
        return
    code = f'{secrets.randbelow(10**6):06d}'
    EmailCode.objects.create(user=user, purpose=purpose, code_hash=_hash(user, purpose, code))
    send_in_background(
        SUBJECTS[purpose],
        f'Your code is {code}\n\n'
        'It works for 15 minutes. KaupPilot will never ask you to share it.\n'
        "If you didn't ask for this, you can ignore this email.",
        user.email,
    )


def send_already_registered(user):
    send_in_background(
        'You already have a KaupPilot account',
        'Someone tried to create a KaupPilot account with this email address, but you '
        'already have one.\n\nIf that was you, sign in instead, or choose "Forgot password" '
        'if you need a new one. If it wasn\'t you, you can ignore this email.',
        user.email,
    )


def use_code(user, purpose, code):
    """True once for the newest code, if it is right, recent and not over-guessed."""
    newest = user.email_codes.filter(purpose=purpose).order_by('-created_at', '-id').first()
    if newest is None or newest.created_at < timezone.now() - LIFETIME:
        return False
    # Count the attempt first, in one database step, so parallel guesses can't slip through.
    usable = EmailCode.objects.filter(pk=newest.pk, used=False, attempts__lt=MAX_ATTEMPTS)
    if not usable.update(attempts=F('attempts') + 1):
        return False
    if not constant_time_compare(newest.code_hash, _hash(user, purpose, code)):
        return False
    return bool(EmailCode.objects.filter(pk=newest.pk, used=False).update(used=True))
