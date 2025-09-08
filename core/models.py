from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings


class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ("customer", "Customer"),
        ("driver", "Driver"),
    )
    email = models.EmailField(unique=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES)

    def __str__(self):
        return self.email

class SocialAccount(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name="core_social_accounts")
    provider = models.CharField(max_length=30)
    uid = models.CharField(max_length=191, unique=True)
    extra_data = models.JSONField(default=dict)

    class Meta:
        unique_together = ('provider', 'uid')

    def __str__(self):
        return f"{self.provider} - {self.uid}"
