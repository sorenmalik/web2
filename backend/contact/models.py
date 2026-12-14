from django.core.validators import RegexValidator
from django.db import models

single_line = RegexValidator(
    r"[\r\n]", message="Enter a single line.", inverse_match=True
)


class Message(models.Model):
    name = models.CharField(max_length=100, validators=[single_line])
    email = models.EmailField()
    subject = models.CharField(max_length=160, validators=[single_line])
    message = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    is_read = models.BooleanField(default=False)
    notified_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.subject


class SubmissionWindow(models.Model):
    """One rate counter per client per window, shared by all web workers."""

    digest = models.CharField(max_length=64, primary_key=True)
    expires_at = models.DateTimeField(db_index=True)
    count = models.PositiveSmallIntegerField(default=0)
