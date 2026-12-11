from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Facility, User


class StudentSignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            if name in {"password1", "password2"}:
                field.widget.attrs["autocomplete"] = "new-password"


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = ("name", "facility_type", "capacity", "location")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            )