"""Accounts: sign up, verify email, sign in, reset password, sign out.

Responses never reveal whether an email address has an account.
"""

from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.utils.crypto import salted_hmac
from knox.models import AuthToken
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle

from .email_codes import send_already_registered, send_code, use_code
from .models import EmailCode, User
from .serializers import (
    EmailSerializer, LoginSerializer, ResetPasswordSerializer, SignUpSerializer, VerifySerializer,
)

Purpose = EmailCode.Purpose


class AddressThrottle(AnonRateThrottle):
    scope = 'auth'


class AccountThrottle(SimpleRateThrottle):
    """Limits tries against one account, however many addresses they come from."""

    scope = 'account'

    def get_cache_key(self, request, view):
        email = request.data.get('email') if hasattr(request.data, 'get') else None
        if not isinstance(email, str):
            return None
        ident = salted_hmac('account-throttle', email.strip().lower()).hexdigest()
        return self.cache_format % {
            'scope': f'{self.scope}-{view.__class__.__name__}', 'ident': ident,
        }


def public_post(view):
    for decorate in (
        throttle_classes([AddressThrottle, AccountThrottle]),
        permission_classes([AllowAny]),
        api_view(['POST']),
    ):
        view = decorate(view)
    return view


def validated(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def token_response(user):
    return Response({'token': AuthToken.objects.create(user)[1]})


def code_sent():
    return Response({'detail': 'Check your email for a code.'}, status=status.HTTP_202_ACCEPTED)


def wrong_code():
    return ValidationError({'code': ['That code is wrong or has expired.']})


@public_post
def sign_up(request):
    data = validated(SignUpSerializer, request)
    password = make_password(data['password'])
    try:
        with transaction.atomic():
            user, created = User.objects.get_or_create(
                username=data['email'], defaults={'email': data['email'], 'password': password}
            )
    except IntegrityError:
        return code_sent()
    if user.email_verified:
        send_already_registered(user)
        return code_sent()
    if not created:
        # Never verified, so nobody owns it yet. Verifying needs this password as well
        # as the code, so a stranger who signed up with this email first gains nothing.
        user.password = password
        user.save(update_fields=['password'])
    send_code(user, Purpose.VERIFY)
    return code_sent()


@public_post
def verify_email(request):
    data = validated(VerifySerializer, request)
    user = authenticate(request, username=data['email'], password=data['password'])
    if user is None or not use_code(user, Purpose.VERIFY, data['code']):
        raise wrong_code()
    user.email_verified = True
    user.save(update_fields=['email_verified'])
    return token_response(user)


@public_post
def login(request):
    data = validated(LoginSerializer, request)
    user = authenticate(request, username=data['email'], password=data['password'])
    if user is None:
        raise ValidationError({'detail': 'Email or password is incorrect.'})
    if not user.email_verified:
        send_code(user, Purpose.VERIFY)
        return Response(
            {'detail': 'Verify your email to continue.', 'reason': 'email_unverified'},
            status=status.HTTP_403_FORBIDDEN,
        )
    return token_response(user)


@public_post
def forgot_password(request):
    data = validated(EmailSerializer, request)
    user = User.objects.filter(username=data['email'], is_active=True).first()
    if user:
        send_code(user, Purpose.RESET)
    return code_sent()


@public_post
def reset_password(request):
    """Sets a new password and signs out every device."""
    data = validated(ResetPasswordSerializer, request)
    user = User.objects.filter(username=data['email'], is_active=True).first()
    if user is None or not use_code(user, Purpose.RESET, data['code']):
        raise wrong_code()
    with transaction.atomic():
        user.set_password(data['password'])
        user.email_verified = True  # the code proved they own the address
        user.save(update_fields=['password', 'email_verified'])
        user.auth_token_set.all().delete()
    return token_response(user)


@api_view(['POST'])
def logout(request):
    """Signs out this device only."""
    request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
