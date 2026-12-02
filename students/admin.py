from django.contrib import admin
from django.utils.html import format_html

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "user",
        "college",
        "year_of_study",
        "cgpa",
        "career_goal",
        "created_at",
    )
    list_filter = ("year_of_study", "career_goal", "department")
    search_fields = ("full_name", "user__username", "college", "skills", "email")
    readonly_fields = ("created_at", "updated_at", "image_preview")
    list_per_page = 20
    fieldsets = (
        ("Account", {"fields": ("user",)}),
        ("Personal", {"fields": ("full_name", "email", "phone")}),
        (
            "Academic",
            {"fields": ("college", "department", "year_of_study", "cgpa")},
        ),
        (
            "Career",
            {"fields": ("skills", "interests", "projects", "career_goal")},
        ),
        ("Profile Image", {"fields": ("profile_image", "image_preview")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Current image")
    def image_preview(self, obj):
        return format_html(
            '<img src="{}" alt="Profile image" '
            'style="width:90px;height:90px;border-radius:50%;object-fit:cover">',
            obj.profile_image_url,
        )
