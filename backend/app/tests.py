from django.test import TestCase
from django.urls import reverse

from .models import User


class RegistrationTests(TestCase):
    def test_registration_creates_and_signs_in_student(self):
        response = self.client.post(reverse("register"), {
            "username": "new_student",
            "email": "student@example.com",
            "password1": "Campus-Login-2026!",
            "password2": "Campus-Login-2026!",
        })

        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="new_student")
        self.assertEqual(user.role.name, "student")
        self.assertTrue(user.check_password("Campus-Login-2026!"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_invalid_registration_does_not_create_user(self):
        response = self.client.post(reverse("register"), {
            "username": "new_student",
            "password1": "short",
            "password2": "different",
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="new_student").exists())