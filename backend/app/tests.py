from django.test import TestCase
from django.urls import reverse

from .models import Facility, Role, User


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


class FacilityManagementTests(TestCase):
    def setUp(self):
        admin_role, _ = Role.objects.get_or_create(name="admin")
        self.admin = User.objects.create_user(
            username="facility_admin",
            password="Campus-Admin-2026!",
            role=admin_role,
        )
        self.client.force_login(self.admin)

    def test_admin_created_facility_is_available_to_students(self):
        response = self.client.post(reverse("api_create_facility"), {
            "name": "Innovation Lab",
            "facility_type": "lab",
            "capacity": 24,
            "location": "North Wing",
        })

        self.assertEqual(response.status_code, 201)
        facility = Facility.objects.get(name="Innovation Lab")

        student_role, _ = Role.objects.get_or_create(name="student")
        student = User.objects.create_user(
            username="facility_student",
            password="Campus-Student-2026!",
            role=student_role,
        )
        self.client.force_login(student)
        response = self.client.get(reverse("reserve"))

        self.assertContains(response, f'value="{facility.id}"')
        self.assertContains(response, "Innovation Lab")

    def test_student_cannot_create_facilities(self):
        student_role, _ = Role.objects.get_or_create(name="student")
        student = User.objects.create_user(
            username="not_an_admin",
            password="Campus-Student-2026!",
            role=student_role,
        )
        self.client.force_login(student)

        response = self.client.post(reverse("api_create_facility"), {
            "name": "Unauthorized Room",
            "facility_type": "room",
            "capacity": 10,
            "location": "South Wing",
        })

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Facility.objects.filter(name="Unauthorized Room").exists())