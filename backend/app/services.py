from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Reservation


def create_reservation(user, facility, start, end, notes=""):
    if end <= start:
        raise ValidationError("End time must be after start time.")

    with transaction.atomic():
        # Row-level lock the facility so two concurrent inserts can't slip through
        facility.__class__.objects.select_for_update().get(pk=facility.pk)

        conflict = Reservation.objects.filter(
            facility=facility,
            status__in=["pending", "approved"],
            start_time__lt=end,
            end_time__gt=start,
        ).exists()

        if conflict:
            raise ValidationError("This time slot overlaps an existing booking.")

        return Reservation.objects.create(
            user=user, facility=facility,
            start_time=start, end_time=end, notes=notes,
        )