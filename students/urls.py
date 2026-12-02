from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path(
        "login/",
        auth_views.LoginView.as_view(redirect_authenticated_user=True),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/create/", views.profile_create, name="profile_create"),
    path("profile/", views.profile_detail, name="profile_detail"),
    path("profile/edit/", views.profile_update, name="profile_update"),
    path("profile/delete/", views.profile_delete, name="profile_delete"),
    path("profile/image/", views.profile_image_update, name="profile_image"),
    path("staff/students/", views.student_records, name="student_records"),
]
