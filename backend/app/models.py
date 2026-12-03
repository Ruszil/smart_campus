from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator


class Role(models.Model):
    """3NF: role lookup table so role changes don't ripple to users."""
    name = models.CharField(max_length=30, unique=True)   # student, faculty, admin

    def __str__(self):
        return self.name


class User(AbstractUser):
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="users")
    department = models.CharField(max_length=120, blank=True)

    class Meta:
        indexes = [models.Index(fields=["role"])]


class Facility(models.Model):
    TYPE_CHOICES = [("room", "Room"), ("lab", "Laboratory")]

    name = models.CharField(max_length=150, unique=True)
    facility_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    location = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [models.Index(fields=["facility_type", "is_active"])]


class Equipment(models.Model):
    name = models.CharField(max_length=150)
    serial_no = models.CharField(max_length=60, unique=True)
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name="equipment")
    quantity_total = models.PositiveIntegerField(default=1)
    quantity_available = models.PositiveIntegerField(default=1)
    condition = models.CharField(max_length=30, default="good")

    class Meta:
        indexes = [models.Index(fields=["facility"])]


class Reservation(models.Model):
    STATUS = [("pending", "Pending"), ("approved", "Approved"),
              ("rejected", "Rejected"), ("completed", "Completed")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reservations")
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, related_name="reservations")
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                    blank=True, related_name="reviewed_reservations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["facility", "start_time", "end_time"]),
            models.Index(fields=["user", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(end_time__gt=models.F("start_time")),
                name="reservation_end_after_start",
            ),
        ]

    def overlaps(self, start, end):
        """Core overlap predicate: two ranges overlap iff a.start < b.end AND a.end > b.start."""
        return (self.start_time < end) and (self.end_time > start)


class MaintenanceRequest(models.Model):
    STATUS = [("open", "Open"), ("in_progress", "In Progress"), ("resolved", "Resolved")]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="maintenance_reports")
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name="maintenance")
    description = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["status", "facility"])]