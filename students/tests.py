from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import StudentProfile

PROFILE_DATA = {
    "full_name": "Asha Rao",
    "email": "asha@example.com",
    "phone": "9876543210",
    "college": "ABC Institute",
    "department": "Data Science",
    "year_of_study": "3",
    "cgpa": "8.45",
    "skills": "Python, SQL, Pandas",
    "interests": "Machine Learning, NLP",
    "projects": "Churn prediction model",
    "career_goal": "Data Scientist",
}


class CareerPathTests(TestCase):
    def test_home_page(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Discover the Career That Fits You.".replace(".", ""), status_code=200)
        self.assertContains(r, "87% compatibility")
        self.assertContains(r, "Explore Features")

    def test_signup_creates_user_and_logs_in(self):
        r = self.client.post(
            reverse("signup"),
            {"username": "asha", "password1": "StrongPass#2026", "password2": "StrongPass#2026"},
        )
        self.assertRedirects(r, reverse("profile_create"))
        self.assertTrue(User.objects.filter(username="asha").exists())

    def test_signup_rejects_duplicate_username(self):
        User.objects.create_user("asha", password="x12345678!")
        r = self.client.post(
            reverse("signup"),
            {"username": "Asha", "password1": "StrongPass#2026", "password2": "StrongPass#2026"},
        )
        self.assertContains(r, "already taken")
        self.assertEqual(User.objects.count(), 1)

    def test_signup_password_mismatch_and_required(self):
        r = self.client.post(
            reverse("signup"),
            {"username": "bob", "password1": "StrongPass#2026", "password2": "Different#2026"},
        )
        self.assertFalse(User.objects.filter(username="bob").exists())
        r = self.client.post(reverse("signup"), {})
        self.assertContains(r, "This field is required")

    def test_login_logout(self):
        User.objects.create_user("asha", password="StrongPass#2026")
        r = self.client.post(reverse("login"), {"username": "asha", "password": "StrongPass#2026"})
        self.assertRedirects(r, reverse("dashboard"))
        r = self.client.post(reverse("logout"))
        self.assertRedirects(r, reverse("home"))

    def test_login_wrong_password(self):
        User.objects.create_user("asha", password="StrongPass#2026")
        r = self.client.post(reverse("login"), {"username": "asha", "password": "nope"})
        self.assertContains(r, "Invalid username or password")

    def test_protected_pages_redirect_anonymous(self):
        for name in ["dashboard", "profile_create", "profile_detail", "profile_update", "profile_delete"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/login/", r.url)

    def test_profile_crud(self):
        User.objects.create_user("asha", password="StrongPass#2026")
        self.client.login(username="asha", password="StrongPass#2026")

        # Create
        r = self.client.post(reverse("profile_create"), PROFILE_DATA)
        self.assertRedirects(r, reverse("profile_detail"))
        self.assertEqual(StudentProfile.objects.count(), 1)

        # Read
        r = self.client.get(reverse("profile_detail"))
        self.assertContains(r, "Asha Rao")
        self.assertContains(r, "Python")
        self.assertContains(self.client.get(reverse("dashboard")), "Data Scientist")

        # Second create redirects to update (one profile per user)
        r = self.client.get(reverse("profile_create"))
        self.assertRedirects(r, reverse("profile_update"))

        # Update
        updated = dict(PROFILE_DATA, cgpa="9.10", career_goal="ML Engineer")
        r = self.client.post(reverse("profile_update"), updated)
        self.assertRedirects(r, reverse("profile_detail"))
        p = StudentProfile.objects.get()
        self.assertEqual(str(p.cgpa), "9.10")
        self.assertEqual(p.career_goal, "ML Engineer")

        # Delete
        r = self.client.post(reverse("profile_delete"))
        self.assertRedirects(r, reverse("dashboard"))
        self.assertEqual(StudentProfile.objects.count(), 0)

    def test_cgpa_validation(self):
        User.objects.create_user("asha", password="StrongPass#2026")
        self.client.login(username="asha", password="StrongPass#2026")
        r = self.client.post(reverse("profile_create"), dict(PROFILE_DATA, cgpa="11"))
        self.assertEqual(StudentProfile.objects.count(), 0)
        self.assertEqual(r.status_code, 200)

    def test_users_cannot_see_each_others_profiles(self):
        a = User.objects.create_user("a", password="StrongPass#2026")
        User.objects.create_user("b", password="StrongPass#2026")
        StudentProfile.objects.create(user=a, **{k: v for k, v in PROFILE_DATA.items()})
        self.client.login(username="b", password="StrongPass#2026")
        self.assertEqual(self.client.get(reverse("profile_detail")).status_code, 404)

    def test_admin_manages_students(self):
        User.objects.create_superuser("admin", "a@a.com", "AdminPass#2026")
        u = User.objects.create_user("asha", password="StrongPass#2026")
        StudentProfile.objects.create(user=u, **PROFILE_DATA)
        self.client.login(username="admin", password="AdminPass#2026")
        r = self.client.get("/admin/students/studentprofile/")
        self.assertContains(r, "Asha Rao")
