from datetime import datetime
import re

from django.core.exceptions import ValidationError
from django.db import models
from model_utils import Choices
from model_utils.models import StatusModel
from versatileimagefield.fields import VersatileImageField, PPOIField

from rides.fields import SafeVersatileImageField


# Car Type Model
class CarType(StatusModel):
    name = models.CharField(max_length=100)
    seating_capacity = models.IntegerField()
    luggage_capacity = models.IntegerField()
    min_hire_hours = models.DecimalField(max_digits=4, decimal_places=2, default=2)
    STATUS = Choices('active', 'inactive')
    status = models.CharField(max_length=10, choices=STATUS, default='active')
    image = SafeVersatileImageField(upload_to='car_types',
                                ppoi_field='image_ppoi',
                                blank=True, null=True)
    image_ppoi = PPOIField()

    class Meta:
        verbose_name = 'Car Type'
        verbose_name_plural = 'Car Types'

    def __str__(self):
        return self.name


# Zip Code where service is available
class ZipCode(StatusModel):
    zip_code = models.CharField(max_length=5)
    STATUS = Choices('active', 'inactive')

    class Meta:
        verbose_name = 'Zip Code'
        verbose_name_plural = 'Zip Codes'

    def __str__(self):
        return self.zip_code


# Airport with its location
class Airport(StatusModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=3, unique=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    address = models.CharField(max_length=200)
    zip_code = models.CharField(max_length=5)
    STATUS = Choices('active', 'inactive')

    class Meta:
        verbose_name = 'Airport'
        verbose_name_plural = 'Airports'

    # make sure code is uppercase
    def save(self, *args, **kwargs):
        # check if zip code is valid
        if self.zip_code and not ZipCode.objects.filter(zip_code=self.zip_code).exists():
            raise ValueError(f"Zip code {self.zip_code} is not valid")

        # Convert code to uppercase before saving
        if self.code:
            self.code = self.code.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code


class AirportPickupPoint(StatusModel):
    name = models.CharField(max_length=25, unique=True)
    inside = models.BooleanField(default=True)
    instructions = models.TextField()
    STATUS = Choices('active', 'inactive')

    class Meta:
        verbose_name = 'Airport Pickup Point'
        verbose_name_plural = 'Airport Pickup Points'

    def __str__(self):
        return self.name


# Airport Pickup Options
class AirportPickupOption(StatusModel):
    airport = models.ForeignKey(Airport, related_name='pickup_options', on_delete=models.CASCADE)
    pickup_point = models.ForeignKey(AirportPickupPoint, related_name='pickup_options', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    special_notes = models.TextField(blank=True)
    STATUS = Choices('active', 'inactive')

    class Meta:
        unique_together = ("airport", "pickup_point")
        verbose_name = 'Airport Pickup Option'
        verbose_name_plural = 'Airport Pickup Options'

    def __str__(self):
        return f"{self.airport.code} - {self.pickup_point.name}"


class Setting(models.Model):
    class Type(models.TextChoices):
        STRING = 'str'
        INTEGER = 'integer'
        BOOLEAN = 'boolean'
        DECIMAL = 'decimal'
        DATETIME = 'datetime'

    key = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    value = models.TextField()
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.STRING)
    group = models.CharField(max_length=20, blank=True, null=True)

    def save(self, *args, **kwargs):
        # check if the key is in UPPERCASE_SNAKE_CASE (CONSTANT_CASE)
        is_constant_case = re.match(r"^[A-Z_]+$", self.key) is not None
        if not is_constant_case:
            raise ValidationError(
                f"Setting key '{self.key}' is not in CONSTANT_CASE"
            )

        # validate value
        try:
            self.convert_value()
        except Exception as e:
            raise ValidationError(f"Setting value '{self.value}' is not valid: {e}")

        super().save(*args, **kwargs)

    def convert_value(self):
        if self.type == self.Type.STRING:
            return self.value
        elif self.type == self.Type.INTEGER:
            return int(self.value)
        elif self.type == self.Type.BOOLEAN:
            return bool(self.value)
        elif self.type == self.Type.DECIMAL:
            return float(self.value)
        elif self.type == self.Type.DATETIME:
            return datetime.fromisoformat(self.value)
        else:
            raise TypeError(f'Invalid type: {self.type}')

    def __str__(self):
        return f"{self.key} ({self.type})"


class CarTypePricing(models.Model):
    car_type = models.ForeignKey(CarType, on_delete=models.CASCADE, related_name='pricing')
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    miles_rate = models.DecimalField(max_digits=10, decimal_places=2)
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Car Type Pricing'
        verbose_name_plural = 'Car Type Pricing'


class ChildSeat(models.Model):
    class SeatType(models.TextChoices):
        FORWARD_FACING = "forward_facing"
        REAR_FACING = "rear_facing"
        BOOSTER = "booster"

    name = models.CharField(max_length=255, choices=SeatType.choices, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Child Seat'
        verbose_name_plural = 'Child Seats'
