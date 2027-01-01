from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import F, Q


class User(AbstractUser):
    """App account. People sign in by email, which which is also stored as the username."""

    email_verified = models.BooleanField(default=False)


class EmailCode(models.Model):
    """A short-lived code sent by email. Only a keyed hash of the code is stored."""

    class Purpose(models.TextChoices):
        VERIFY = 'verify', 'Verify email'
        RESET = 'reset', 'Reset password'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_codes')
    purpose = models.CharField(max_length=10, choices=Purpose)
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Goal(models.Model):
    class Kind(models.TextChoices):
        LATEST = 'latest', 'Latest value counts'  # e.g. body weight
        TOTAL = 'total', 'Entries add up'  # e.g. kilometres run

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=120)
    unit = models.CharField(max_length=20, blank=True)
    kind = models.CharField(max_length=10, choices=Kind, default=Kind.LATEST)
    start_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    target_value = models.DecimalField(max_digits=12, decimal_places=2)
    target_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.CheckConstraint(
                condition=~Q(start_value=F('target_value')), name='goal_target_differs_from_start'
            ),
        ]

    def __str__(self):
        return self.title


class Entry(models.Model):
    """One day's logged value for a goal."""

    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name='entries')
    date = models.DateField()
    value = models.DecimalField(max_digits=12, decimal_places=2)
    note = models.CharField(max_length=280, blank=True)

    class Meta:
        ordering = ['date']
        verbose_name_plural = 'entries'
        constraints = [
            models.UniqueConstraint(fields=['goal', 'date'], name='one_entry_per_goal_per_day'),
        ]

    def __str__(self):
        return f'{self.goal}: {self.value} on {self.date}'


class Affirmation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='affirmations')
    date = models.DateField()
    text = models.CharField(max_length=280)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['user', 'date'], name='one_affirmation_per_user_per_day'),
        ]

    def __str__(self):
        return f'{self.date}: {self.text}'
