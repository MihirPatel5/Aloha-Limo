from django.db import models
from core.models import User

class Driver(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile')
    license_number = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.user.email