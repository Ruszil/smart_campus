from django.contrib import admin
from .models import Role, User, Facility, Equipment, Reservation, MaintenanceRequest

for m in (Role, User, Facility, Equipment, Reservation, MaintenanceRequest):
    admin.site.register(m)