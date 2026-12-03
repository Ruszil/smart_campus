from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Reservation, Equipment
from .notify_broker import publish


@receiver(pre_save, sender=Reservation)
def _capture_old_status(sender, instance, **kwargs):
    """Stash previous status so post_save can tell if it changed."""
    if instance.pk:
        old = Reservation.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
        instance._old_status = old
    else:
        instance._old_status = None


@receiver(post_save, sender=Reservation)
def _notify_status_change(sender, instance, created, **kwargs):
    if created:
        publish(instance.user_id, {
            "event": "reservation.created",
            "reservation_id": instance.id,
            "status": instance.status,
            "message": f"Reservation #{instance.id} submitted — awaiting approval.",
        })
        return

    old = getattr(instance, "_old_status", None)
    if old and old != instance.status:
        publish(instance.user_id, {
            "event": "reservation.updated",
            "reservation_id": instance.id,
            "status": instance.status,
            "message": f"Reservation #{instance.id} was {instance.status}.",
        })


@receiver(post_save, sender=Equipment)
def _notify_low_inventory(sender, instance, created, **kwargs):
    if not created and instance.quantity_available <= 1 and instance.quantity_total > 1:
        # Broadcast to all admins — small user base assumption
        from .models import User
        for admin in User.objects.filter(role__name="admin").only("id"):
            publish(admin.id, {
                "event": "inventory.low",
                "equipment_id": instance.id,
                "message": f"Low stock: {instance.name} ({instance.quantity_available} left).",
            })