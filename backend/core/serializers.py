from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Affirmation, Entry, Goal, User


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)

    def validate_email(self, value):
        return value.lower()


class LoginSerializer(EmailSerializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class VerifySerializer(LoginSerializer):
    code = serializers.RegexField(r'^\d{6}$', error_messages={'invalid': 'Enter the 6-digit code.'})


class NewPasswordMixin:
    """Checks the chosen password against the rules in settings."""

    def validate(self, data):
        try:
            validate_password(data['password'], User(username=data['email'], email=data['email']))
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages})
        return data


class SignUpSerializer(NewPasswordMixin, LoginSerializer):
    pass


class ResetPasswordSerializer(NewPasswordMixin, VerifySerializer):
    pass


class EntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Entry
        fields = ['id', 'date', 'value', 'note']


class GoalSerializer(serializers.ModelSerializer):
    entries = EntrySerializer(many=True, read_only=True)
    current_value = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            'id', 'title', 'unit', 'kind', 'start_value', 'target_value', 'target_date',
            'created_at', 'current_value', 'progress', 'entries',
        ]

    def validate(self, data):
        def final(name, default=None):
            return data.get(name, getattr(self.instance, name, default))

        if final('start_value', 0) == final('target_value'):
            raise serializers.ValidationError({'target_value': ['Target must differ from the start.']})
        return data

    def _current(self, goal):
        entries = goal.entries.all()  # prefetched, oldest first
        if goal.kind == Goal.Kind.TOTAL:
            return goal.start_value + sum(entry.value for entry in entries)
        return entries[len(entries) - 1].value if entries else goal.start_value

    def get_current_value(self, goal) -> float:
        return float(self._current(goal))

    def get_progress(self, goal) -> int:
        """Percent of the way from start to target, 0-100. Works for falling targets too."""
        done = (self._current(goal) - goal.start_value) / (goal.target_value - goal.start_value)
        return int(max(0, min(1, done)) * 100)


class AffirmationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Affirmation
        fields = ['date', 'text']
