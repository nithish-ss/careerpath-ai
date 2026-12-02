from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProfileImageForm, SignUpForm, StudentProfileForm
from .models import StudentProfile


def home(request):
    return render(request, "students/home.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request, "Account created! Complete your career profile to get started."
            )
            return redirect("profile_create")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def dashboard(request):
    profile = StudentProfile.objects.filter(user=request.user).first()
    return render(request, "students/dashboard.html", {"profile": profile})


@login_required
def profile_create(request):
    # One profile per student: send them to edit if it already exists.
    if StudentProfile.objects.filter(user=request.user).exists():
        messages.info(request, "You already have a profile. You can update it here.")
        return redirect("profile_update")
    if request.method == "POST":
        form = StudentProfileForm(request.POST)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = request.user
            profile.save()
            messages.success(request, "Your profile has been created successfully.")
            return redirect("profile_detail")
    else:
        form = StudentProfileForm(
            initial={"full_name": request.user.get_full_name() or ""}
        )
    return render(
        request,
        "students/profile_form.html",
        {"form": form, "title": "Create Your Profile", "button": "Save Profile"},
    )


@login_required
def profile_detail(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    return render(request, "students/profile_detail.html", {"profile": profile})


@login_required
def profile_update(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    if request.method == "POST":
        form = StudentProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("profile_detail")
    else:
        form = StudentProfileForm(instance=profile)
    return render(
        request,
        "students/profile_form.html",
        {"form": form, "title": "Update Your Profile", "button": "Update Profile"},
    )


@login_required
def profile_delete(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    if request.method == "POST":
        profile.delete()
        messages.success(request, "Your profile has been deleted.")
        return redirect("dashboard")
    return render(request, "students/profile_confirm_delete.html", {"profile": profile})


@login_required
def profile_image_update(request):
    """upload, replace or remove the logged-in student's own image.

    There is no id in the URL: the profile is always looked up from
    request.user, so a student can never reach another student's image.
    """
    profile = StudentProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(
            request, "Create your profile first, then you can add a profile image."
        )
        return redirect("profile_create")

    if request.method == "POST":
        if "remove" in request.POST:
            if profile.profile_image:
                profile.profile_image.delete(save=True)
                messages.success(request, "Your profile image has been removed.")
            return redirect("profile_image")
        form = ProfileImageForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile image has been updated.")
            return redirect("profile_detail")
    else:
        form = ProfileImageForm(instance=profile)
    return render(
        request, "students/profile_image_form.html", {"form": form, "profile": profile}
    )


# ---------------------------------------------------------------------------
# Lab 8: paginated student records (staff only)
# ---------------------------------------------------------------------------
STUDENTS_PER_PAGE = 10


def staff_required(view_func):
    """Anonymous -> login page. Logged-in non-staff -> 403.

    Staff must also hold Django's own "view student profile" permission, so
    access follows exactly the same rules as Django Admin.
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (
            request.user.is_staff
            and request.user.has_perm("students.view_studentprofile")
        ):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


@staff_required
def student_records(request):
    """Read-only list of all students, 10 per page, for staff only.

    Create / edit / delete of records stays in Django Admin (link per row).
    """
    queryset = (
        StudentProfile.objects.select_related("user").order_by("-created_at", "-id")
    )
    paginator = Paginator(queryset, STUDENTS_PER_PAGE)

    requested = request.GET.get("page")
    # get_page() never raises: non-numbers -> page 1, too large -> last page,
    # and an empty table still gives one (empty) first page.
    page_obj = paginator.get_page(requested)
    page_range = paginator.get_elided_page_range(
        page_obj.number, on_each_side=2, on_ends=1
    )
    page_adjusted = bool(requested) and str(page_obj.number) != requested.strip()

    return render(
        request,
        "students/student_records.html",
        {
            "page_obj": page_obj,
            "page_range": page_range,
            "ellipsis": paginator.ELLIPSIS,
            "total": paginator.count,
            "page_adjusted": page_adjusted,
            "requested_page": requested,
            "per_page": STUDENTS_PER_PAGE,
        },
    )
