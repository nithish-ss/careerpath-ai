import os
import uuid

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.templatetags.static import static

from .validators import (
    validate_image_content,
    validate_image_extension,
    validate_image_size,
)

DEFAULT_AVATAR = "img/default-avatar.svg"


def profile_image_upload_path(instance, filename):
    """Store as profile_images/user_<id>/<random>.<ext> (no name clashes)."""
    ext = os.path.splitext(filename)[1].lower()
    return f"profile_images/user_{instance.user_id}/{uuid.uuid4().hex}{ext}"


class StudentProfile(models.Model):
    """Academic and career profile; one per registered user."""

    YEAR_CHOICES = [
        ("1", "First Year"),
        ("2", "Second Year"),
        ("3", "Third Year"),
        ("4", "Final Year"),
        ("PG", "Postgraduate"),
    ]

    CAREER_CHOICES = [
        ("Data Scientist", "Data Scientist"),
        ("Data Analyst", "Data Analyst"),
        ("ML Engineer", "ML Engineer"),
        ("AI Researcher", "AI Researcher"),
        ("Business Analyst", "Business Analyst"),
        ("Software Developer", "Software Developer"),
        ("Data Engineer", "Data Engineer"),
        ("Other", "Other"),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile"
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=15, blank=True)
    college = models.CharField(max_length=150)
    department = models.CharField(max_length=100, default="Data Science")
    year_of_study = models.CharField(max_length=2, choices=YEAR_CHOICES)
    cgpa = models.DecimalField(
        "CGPA",
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    skills = models.CharField(
        max_length=300, help_text="Comma separated, e.g. Python, SQL, Pandas"
    )
    interests = models.CharField(
        max_length=300, help_text="Comma separated, e.g. Machine Learning, NLP"
    )
    projects = models.TextField(blank=True)
    career_goal = models.CharField(max_length=50, choices=CAREER_CHOICES)
    profile_image = models.ImageField(
        upload_to=profile_image_upload_path,
        blank=True,
        validators=[
            validate_image_extension,
            validate_image_size,
            validate_image_content,
        ],
        help_text="JPG, JPEG or PNG, maximum 2 MB.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"

    def __str__(self):
        return f"{self.full_name} ({self.user.username})"

    @property
    def skill_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    @property
    def interest_list(self):
        return [s.strip() for s in self.interests.split(",") if s.strip()]

    @property
    def profile_image_url(self):
        """URL of the uploaded image, or the default avatar if none."""
        if self.profile_image:
            try:
                return self.profile_image.url
            except ValueError:
                pass
        return static(DEFAULT_AVATAR)

    def save(self, *args, **kwargs):
        # Remove the previous image file from disk when it is replaced/cleared.
        old_name = None
        if self.pk:
            old_name = (
                StudentProfile.objects.filter(pk=self.pk)
                .values_list("profile_image", flat=True)
                .first()
            )
        super().save(*args, **kwargs)
        if old_name and old_name != self.profile_image.name:
            self.profile_image.storage.delete(old_name)


@receiver(post_delete, sender=StudentProfile)
def delete_image_file_with_profile(sender, instance, **kwargs):
    """Delete the image file from disk when the profile row is deleted."""
    if instance.profile_image:
        instance.profile_image.storage.delete(instance.profile_image.name)
