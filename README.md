# CareerPath AI

A Django full-stack web application for student career profile management.
Students register, log in, create their academic and career profile, upload a profile image,
and view, update or delete their profile. Administrators manage all student records through
Django Administration.

## Tech stack
- Frontend: HTML5, CSS3, JavaScript
- Backend: Python, Django
- Database: SQLite (Django ORM)
- Authentication: Django built-in auth
- Administration: Django Admin
- Templates: Django Template Language
- Image handling: Pillow (required by Django's `ImageField`)

## Setup (Windows / macOS / Linux)

```bash
# 1. (Recommended) create a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 2. Install dependencies (Django + Pillow)
pip install -r requirements.txt

# 3. Create / update the database tables
python manage.py migrate

# 4. Create an admin account (skip if you already have one)
python manage.py createsuperuser

# 5. Start the server
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the website and http://127.0.0.1:8000/admin/ for Django Admin.

### Upgrading an existing copy of the project (keeps your data)
1. **Back up first:** copy `db.sqlite3` somewhere safe.
2. Copy the files from this package over your project folder. The package contains **no**
   `db.sqlite3`, so your database is never overwritten.
3. `pip install -r requirements.txt` (installs Pillow), then `python manage.py migrate`.
   The only schema change is **one new optional column** (`profile_image`); existing rows are kept
   and simply have no image (the default avatar is shown).

## Run the automated tests
```bash
python manage.py test
```
This runs the original tests plus the Lab 7 / Lab 8 tests in `students/test_labs.py`.
Tests upload to a temporary folder, so your `media/` folder is not touched.

## URL map
| URL | Purpose | Access |
|-----|---------|--------|
| `/` | Landing page | Public |
| `/signup/` | Register | Public |
| `/login/` | Login | Public |
| `/logout/` | Logout (POST) | Logged in |
| `/dashboard/` | Student dashboard (shows profile image) | Logged in |
| `/profile/create/` | Create profile | Logged in |
| `/profile/` | View profile | Logged in |
| `/profile/edit/` | Update profile | Logged in |
| `/profile/delete/` | Delete profile | Logged in |
| `/profile/image/` | **Lab 7** - upload / replace / remove own profile image | Logged in (own profile only) |
| `/staff/students/` | **Lab 8** - paginated, read-only list of all students | Staff with "view student profile" permission |
| `/admin/` | Admin: manage all student records (CRUD) | Staff |
| `/media/...` | Uploaded images (served by Django while `DEBUG = True`) | - |

---

## Lab 7 - Profile image upload and validation

**What it does**
- New optional field `StudentProfile.profile_image` (`ImageField`).
- Students upload / replace / remove **their own** image at `/profile/image/`
  (dashboard -> "Change photo", or profile page -> "Change profile image").
- The image is shown on the dashboard and profile page; a default avatar
  (`static/img/default-avatar.svg`) is shown when there is no image.
- Validation (`students/validators.py`, attached to the model field so Django Admin enforces it too):
  - extension must be `.jpg`, `.jpeg` or `.png`
  - size must be at most **2 MB** (change `MAX_IMAGE_SIZE` in `validators.py`)
  - the file content must really be a JPEG or PNG (a `.gif` or text file renamed to `.png` is rejected)
  - clear error messages are shown; JavaScript also pre-checks the file in the browser (the server always re-checks).
- `MEDIA_URL = "media/"`, `MEDIA_ROOT = BASE_DIR / "media"`; `config/urls.py` serves media when `DEBUG = True`.
- Files are stored as `media/profile_images/user_<id>/<random>.png|jpg` (random names, no clashes, user file names are never trusted).
- Old image files are deleted when an image is replaced, removed, or its profile is deleted.
- **Privacy:** the page takes no id in its URL - the profile is always `request.user`'s own, so a student
  cannot view or change another student's image through the app.

**How to test it (about 3 minutes)**
1. Log in as a student and create a profile -> dashboard shows the **default avatar**.
2. Click **Change photo** -> choose a `.png` / `.jpg` under 2 MB -> **Upload Image**. The image now
   appears on the dashboard and profile page. Look inside `media/profile_images/` to see the stored file.
3. Try a `.gif` -> "Only JPG, JPEG and PNG images are allowed."
4. Try an image larger than 2 MB -> "Image is too large (x.x MB). The maximum allowed size is 2 MB."
5. Rename a text file to `fake.png` and upload it -> "This file is not a valid image or is corrupted."
6. Click **Remove Image** -> the default avatar returns and the file is deleted from `media/`.
7. Log in as a second student -> they only ever see and change their own image.
8. In `/admin/` open a Student Profile -> the **Profile Image** section shows the image and enforces the same rules.

## Lab 8 - Pagination

**What it does**
- `/staff/students/` lists all student records **10 per page** using Django's built-in
  `django.core.paginator.Paginator` (see `student_records` in `students/views.py`).
- Shows Previous / Next, numbered page links (with `...` for long lists), "Page X of Y" and
  "Showing 11-20 of 29 student records".
- Invalid page numbers are handled with `Paginator.get_page()`: `?page=abc` or an empty value -> page 1,
  `?page=999` or `?page=0` -> last page (a notice explains the change). No records -> a friendly empty state.
- **Security:** anonymous visitors are sent to the login page; logged-in students get **403 Access Denied**;
  only staff users who hold Django's `view_studentprofile` permission (all superusers) can open it.
  The list is read-only - each row has a **Manage** link to Django Admin, where all create / edit / delete
  operations remain. A "Student Records" menu item is shown only to staff.

**How to test it (about 3 minutes)**
1. Create demo data: `python manage.py seed_demo_students` (adds 25 demo students; use `--count 40` for more).
   Demo accounts have no usable password. Real data is never touched.
2. Log in as a **superuser** -> click **Student Records** in the navbar (or open `/staff/students/`).
3. Check: 10 rows per page, "Page 1 of N", Previous disabled on page 1, Next disabled on the last page,
   numbered links work.
4. Try `/staff/students/?page=abc`, `?page=999` and `?page=0` -> no error page.
5. Log out, open `/staff/students/` -> redirected to login. Log in as a normal student -> **403 Access Denied**.
6. Click **Manage** on a row -> opens that record in Django Admin.
7. Remove the demo data when finished: `python manage.py seed_demo_students --remove`.

---

## Project structure
```
careerpath_ai/
├── manage.py
├── requirements.txt
├── config/                      # settings.py (MEDIA_*), urls.py (media serving)
├── students/
│   ├── models.py                # StudentProfile (+ profile_image)
│   ├── validators.py            # Lab 7 image validators
│   ├── forms.py                 # SignUpForm, StudentProfileForm, ProfileImageForm
│   ├── views.py                 # existing views + profile_image_update + student_records
│   ├── urls.py  admin.py
│   ├── tests.py                 # original tests
│   ├── test_labs.py             # Lab 7 / Lab 8 tests
│   ├── management/commands/seed_demo_students.py
│   └── migrations/              # 0001_initial, 0002_studentprofile_profile_image
├── templates/                   # base.html, 403.html, registration/, students/
├── static/                      # css/style.css, js/main.js, img/default-avatar.svg
└── media/                       # created automatically when the first image is uploaded
```

## Notes
- Each student has exactly one profile (`OneToOneField` to Django's `User`).
- `DEBUG = True` and the bundled `SECRET_KEY` are for development only.
- Media files are served by Django only in development. With `DEBUG = False` use your web server for
  `/media/` (and consider access-controlled downloads if images must be private).
- The compatibility percentages on the homepage are sample display values, not real predictions.

## Development Update

- Added profile image upload and validation.
- Added student records pagination.
- Improved student profile management.
- Added Git feature branch workflow.