"""Automated tests for Lab 7 (profile image) and Lab 8 (pagination).

Kept in a separate file so the original tests.py is untouched.
Uploaded files go to a temporary MEDIA_ROOT that is deleted afterwards.
"""
import os
import shutil
import tempfile
from io import BytesIO, StringIO

from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import StudentProfile

PASSWORD = "StrongPass#2026"
TEMP_MEDIA = tempfile.mkdtemp(prefix="careerpath_test_media_")


def make_image(fmt="PNG", name="photo.png", size=(60, 60), noise=False):
    buf = BytesIO()
    if noise:  # incompressible data -> large PNG file
        img = Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3))
    else:
        img = Image.new("RGB", size, (79, 70, 229))
    img.save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue())


def make_profile(user, **extra):
    data = dict(
        full_name=f"Student {user.username}",
        college="Test College",
        year_of_study="2",
        cgpa="8.00",
        skills="Python",
        interests="ML",
        career_goal="Data Scientist",
    )
    data.update(extra)
    return StudentProfile.objects.create(user=user, **data)


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ProfileImageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user("asha", password=PASSWORD)
        self.profile = make_profile(self.user)
        self.client.login(username="asha", password=PASSWORD)
        self.url = reverse("profile_image")

    def upload(self, f):
        return self.client.post(self.url, {"profile_image": f})

    def test_anonymous_redirected_to_login(self):
        self.client.logout()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_user_without_profile_is_sent_to_create_profile(self):
        User.objects.create_user("newbie", password=PASSWORD)
        self.client.login(username="newbie", password=PASSWORD)
        self.assertRedirects(self.client.get(self.url), reverse("profile_create"))

    def test_page_loads_and_has_multipart_form(self):
        r = self.client.get(self.url)
        self.assertContains(r, 'enctype="multipart/form-data"')
        self.assertContains(r, "JPG, JPEG, PNG")

    def test_upload_png_and_jpg_and_jpeg(self):
        for fmt, name in [("PNG", "a.png"), ("JPEG", "b.jpg"), ("JPEG", "c.jpeg"), ("PNG", "D.PNG")]:
            r = self.upload(make_image(fmt, name))
            self.assertRedirects(r, reverse("profile_detail"))
            self.profile.refresh_from_db()
            self.assertTrue(self.profile.profile_image.name.startswith(f"profile_images/user_{self.user.pk}/"))
            self.assertTrue(os.path.exists(self.profile.profile_image.path))

    def test_stored_name_is_random_not_user_supplied(self):
        self.upload(make_image("PNG", "../../evil name.png"))
        self.profile.refresh_from_db()
        self.assertNotIn("evil", self.profile.profile_image.name)
        self.assertNotIn("..", self.profile.profile_image.name)

    def test_rejects_gif_extension(self):
        r = self.upload(make_image("GIF", "x.gif"))
        self.assertContains(r, "Only JPG, JPEG and PNG images are allowed")
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image)

    def test_rejects_gif_renamed_to_png(self):
        r = self.upload(make_image("GIF", "x.png"))
        self.assertContains(r, "not a JPEG or PNG image")
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image)

    def test_rejects_text_file_renamed_to_png(self):
        r = self.upload(SimpleUploadedFile("fake.png", b"this is not an image"))
        self.assertContains(r, "not a valid image or is corrupted")
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image)

    def test_rejects_file_over_2mb(self):
        big = make_image("PNG", "big.png", size=(1000, 1000), noise=True)
        self.assertGreater(big.size, 2 * 1024 * 1024)
        r = self.upload(big)
        self.assertContains(r, "too large")
        self.assertContains(r, "maximum allowed size is 2 MB")
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image)

    def test_accepts_file_just_under_2mb(self):
        img = make_image("PNG", "ok.png", size=(800, 800), noise=True)  # ~1.8 MB
        self.assertLess(img.size, 2 * 1024 * 1024)
        self.assertGreater(img.size, 1024 * 1024)
        self.assertRedirects(self.upload(img), reverse("profile_detail"))

    def test_submit_without_file_shows_message(self):
        r = self.client.post(self.url, {})
        self.assertContains(r, "Please choose an image file to upload")
        # also when an image already exists
        self.upload(make_image())
        r = self.client.post(self.url, {})
        self.assertContains(r, "Please choose an image file to upload")

    def test_default_image_when_none_uploaded(self):
        self.assertIn("img/default-avatar.svg", self.profile.profile_image_url)
        self.assertContains(self.client.get(reverse("dashboard")), "default-avatar.svg")
        self.assertContains(self.client.get(reverse("profile_detail")), "default-avatar.svg")
        self.assertContains(self.client.get(self.url), "No image uploaded yet")

    def test_uploaded_image_shown_on_dashboard_and_profile(self):
        self.upload(make_image())
        self.profile.refresh_from_db()
        url = self.profile.profile_image.url
        self.assertTrue(url.startswith("/media/profile_images/"))
        self.assertContains(self.client.get(reverse("dashboard")), url)
        self.assertContains(self.client.get(reverse("profile_detail")), url)

    def test_replacing_image_deletes_old_file(self):
        self.upload(make_image("PNG", "one.png"))
        self.profile.refresh_from_db()
        old_path = self.profile.profile_image.path
        self.upload(make_image("JPEG", "two.jpg"))
        self.profile.refresh_from_db()
        self.assertNotEqual(old_path, self.profile.profile_image.path)
        self.assertFalse(os.path.exists(old_path))
        self.assertTrue(os.path.exists(self.profile.profile_image.path))

    def test_remove_image(self):
        self.upload(make_image())
        self.profile.refresh_from_db()
        path = self.profile.profile_image.path
        r = self.client.post(self.url, {"remove": "1"})
        self.assertRedirects(r, self.url)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image)
        self.assertFalse(os.path.exists(path))
        self.assertIn("default-avatar.svg", self.profile.profile_image_url)

    def test_deleting_profile_deletes_image_file(self):
        self.upload(make_image())
        self.profile.refresh_from_db()
        path = self.profile.profile_image.path
        self.client.post(reverse("profile_delete"))
        self.assertFalse(os.path.exists(path))

    def test_existing_profile_edit_keeps_image(self):
        self.upload(make_image())
        self.profile.refresh_from_db()
        name = self.profile.profile_image.name
        data = {
            "full_name": "Asha R", "email": "", "phone": "", "college": "X College",
            "department": "Data Science", "year_of_study": "3", "cgpa": "9.00",
            "skills": "Python", "interests": "ML", "projects": "", "career_goal": "ML Engineer",
        }
        self.assertRedirects(self.client.post(reverse("profile_update"), data), reverse("profile_detail"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.profile_image.name, name)
        self.assertEqual(self.profile.career_goal, "ML Engineer")

    def test_student_cannot_touch_another_students_image(self):
        # Student A has an image.
        self.upload(make_image("PNG", "a.png"))
        self.profile.refresh_from_db()
        a_name = self.profile.profile_image.name
        # Student B logs in.
        b = User.objects.create_user("bob", password=PASSWORD)
        b_profile = make_profile(b)
        self.client.logout()
        self.client.login(username="bob", password=PASSWORD)
        # The route takes no id, so B only ever sees/changes B's own image.
        r = self.client.get(self.url)
        self.assertNotContains(r, a_name)
        self.upload(make_image("PNG", "b.png"))
        self.client.post(self.url, {"remove": "1"})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.profile_image.name, a_name)
        self.assertTrue(os.path.exists(self.profile.profile_image.path))
        b_profile.refresh_from_db()
        self.assertFalse(b_profile.profile_image)
        # Guessing an id in the URL does not exist.
        self.assertEqual(self.client.get(f"/profile/image/{self.profile.pk}/").status_code, 404)

    def test_admin_enforces_same_validation_and_shows_image(self):
        User.objects.create_superuser("root", "r@r.com", "AdminPass#2026")
        self.client.logout()
        self.client.login(username="root", password="AdminPass#2026")
        change = f"/admin/students/studentprofile/{self.profile.pk}/change/"
        r = self.client.get(change)
        self.assertContains(r, "Current image")
        self.assertContains(self.client.get("/admin/students/studentprofile/add/"), "Profile Image")


class StudentRecordsPaginationTests(TestCase):
    URL = "/staff/students/"

    def make_students(self, n):
        for i in range(1, n + 1):
            u = User.objects.create_user(f"s{i:02d}", password=PASSWORD)
            make_profile(u, full_name=f"Student {i:02d}")

    def staff(self, perms=True):
        u = User.objects.create_user("staffer", password=PASSWORD, is_staff=True)
        if perms:
            u.user_permissions.add(Permission.objects.get(codename="view_studentprofile"))
        self.client.login(username="staffer", password=PASSWORD)
        return u

    def test_anonymous_redirected_to_login(self):
        self.make_students(3)
        r = self.client.get(self.URL)
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_regular_student_gets_403_and_no_records(self):
        self.make_students(3)
        self.client.login(username="s01", password=PASSWORD)
        r = self.client.get(self.URL)
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "Access Denied", status_code=403)
        self.assertNotContains(r, "Student 02", status_code=403)

    def test_staff_without_view_permission_gets_403(self):
        self.make_students(3)
        self.staff(perms=False)
        self.assertEqual(self.client.get(self.URL).status_code, 403)

    def test_non_staff_does_not_see_nav_link(self):
        self.make_students(1)
        self.client.login(username="s01", password=PASSWORD)
        self.assertNotContains(self.client.get(reverse("dashboard")), "Student Records")

    def test_ten_per_page_and_three_pages_for_25(self):
        self.make_students(25)
        self.staff()
        r = self.client.get(self.URL)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.context["page_obj"]), 10)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 3)
        self.assertContains(r, "Page 1 of 3")
        self.assertContains(r, "Showing 1&ndash;10 of 25 student records")
        self.assertContains(self.client.get(self.URL + "?page=2"), "Page 2 of 3")
        r3 = self.client.get(self.URL + "?page=3")
        self.assertEqual(len(r3.context["page_obj"]), 5)
        self.assertContains(r3, "Showing 21&ndash;25 of 25")

    def test_previous_next_and_page_numbers(self):
        self.make_students(25)
        self.staff()
        r1 = self.client.get(self.URL)
        self.assertContains(r1, 'href="?page=2" rel="next"')
        self.assertNotContains(r1, 'rel="prev"')
        self.assertContains(r1, 'href="?page=3"')  # numbered link
        r2 = self.client.get(self.URL + "?page=2")
        self.assertContains(r2, 'rel="prev"')
        self.assertContains(r2, 'rel="next"')
        r3 = self.client.get(self.URL + "?page=3")
        self.assertNotContains(r3, 'rel="next"')
        self.assertContains(r3, 'href="?page=2" rel="prev"')

    def test_rows_do_not_repeat_across_pages(self):
        self.make_students(25)
        self.staff()
        seen = []
        for p in (1, 2, 3):
            seen += [x.pk for x in self.client.get(f"{self.URL}?page={p}").context["page_obj"]]
        self.assertEqual(len(seen), 25)
        self.assertEqual(len(set(seen)), 25)

    def test_invalid_page_numbers_are_handled(self):
        self.make_students(25)
        self.staff()
        for bad, expected in [("abc", 1), ("999", 3), ("0", 3), ("-5", 3), ("1.5", 1), ("", 1), ("%20", 1)]:
            r = self.client.get(self.URL, {"page": bad})
            self.assertEqual(r.status_code, 200, bad)
            self.assertEqual(r.context["page_obj"].number, expected, bad)
        self.assertContains(self.client.get(self.URL + "?page=abc"), "does not exist")
        self.assertNotContains(self.client.get(self.URL + "?page="), "does not exist")

    def test_empty_records(self):
        self.staff()
        r = self.client.get(self.URL)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "No student records yet")
        self.assertNotContains(r, "Page 1 of")
        self.assertEqual(self.client.get(self.URL + "?page=9").status_code, 200)

    def test_exactly_10_and_11_records(self):
        self.make_students(10)
        self.staff()
        r = self.client.get(self.URL)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 1)
        self.assertNotContains(r, "pagination")
        StudentProfile.objects.filter(user__username="s10")  # exists
        u = User.objects.create_user("s11", password=PASSWORD)
        make_profile(u)
        self.assertEqual(self.client.get(self.URL).context["page_obj"].paginator.num_pages, 2)

    def test_many_pages_use_ellipsis(self):
        self.make_students(120)  # 12 pages
        self.staff()
        r = self.client.get(self.URL + "?page=6")
        self.assertContains(r, "&hellip;")
        self.assertContains(r, "Page 6 of 12")

    def test_list_is_read_only(self):
        self.make_students(2)
        self.staff()
        r = self.client.post(self.URL, {"x": "y"})
        self.assertEqual(StudentProfile.objects.count(), 2)
        self.assertEqual(r.status_code, 200)  # POST ignored, nothing changed

    def test_manage_links_point_to_admin(self):
        self.make_students(2)
        self.staff()
        pk = StudentProfile.objects.first().pk
        self.assertContains(self.client.get(self.URL), f"/admin/students/studentprofile/{pk}/change/")

    def test_seed_command_creates_and_removes_only_demo_users(self):
        from django.core.management import call_command
        real = User.objects.create_user("real_student", password=PASSWORD)
        make_profile(real)
        call_command("seed_demo_students", count=12, stdout=StringIO())
        self.assertEqual(User.objects.filter(username__startswith="demo_student_").count(), 12)
        self.assertFalse(User.objects.get(username="demo_student_01").has_usable_password())
        call_command("seed_demo_students", "--remove", stdout=StringIO())
        self.assertEqual(User.objects.filter(username__startswith="demo_student_").count(), 0)
        self.assertTrue(User.objects.filter(username="real_student").exists())
        self.assertTrue(StudentProfile.objects.filter(user=real).exists())
