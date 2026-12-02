from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile

from .models import StudentProfile


class SignUpForm(UserCreationForm):
    """Username + password + confirm password with duplicate checks."""

    class Meta:
        model = User
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = ""
        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Confirm password"
        for name, field in self.fields.items():
            field.widget.attrs.update({"class": "form-control"})
        self.fields["username"].widget.attrs["placeholder"] = "Choose a username"
        self.fields["password1"].widget.attrs["placeholder"] = "Create a password"
        self.fields["password2"].widget.attrs["placeholder"] = "Re-enter password"

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "This username is already taken. Please choose another."
            )
        return username


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "full_name",
            "email",
            "phone",
            "college",
            "department",
            "year_of_study",
            "cgpa",
            "skills",
            "interests",
            "projects",
            "career_goal",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Your full name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "10-digit mobile number"}),
            "college": forms.TextInput(attrs={"placeholder": "College / University"}),
            "cgpa": forms.NumberInput(attrs={"step": "0.01", "min": "0", "max": "10"}),
            "skills": forms.TextInput(
                attrs={"placeholder": "Python, SQL, Pandas, Power BI"}
            ),
            "interests": forms.TextInput(
                attrs={"placeholder": "Machine Learning, NLP, Analytics"}
            ),
            "projects": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Describe your key projects"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (existing + " form-control").strip()

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if phone and (not phone.isdigit() or not 10 <= len(phone) <= 15):
            raise forms.ValidationError("Enter a valid phone number (digits only).")
        return phone

    def clean_cgpa(self):
        cgpa = self.cleaned_data["cgpa"]
        if cgpa < 0 or cgpa > 10:
            raise forms.ValidationError("CGPA must be between 0 and 10.")
        return cgpa


class ProfileImageForm(forms.ModelForm):
    """Upload / replace the profile image (Lab 7).

    Format, size and content checks live in students/validators.py and are
    attached to the model field, so Django Admin enforces them as well.
    """

    class Meta:
        model = StudentProfile
        fields = ["profile_image"]
        widgets = {
            "profile_image": forms.FileInput(
                attrs={
                    "accept": ".jpg,.jpeg,.png,image/jpeg,image/png",
                    "class": "form-control",
                    "id": "id_profile_image",
                }
            )
        }
        error_messages = {
            "profile_image": {
                "invalid_image": "This file is not a valid image or is corrupted.",
            }
        }

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")
        # With an existing image Django returns it when nothing is uploaded,
        # so insist on a freshly chosen file here.
        if not isinstance(image, UploadedFile):
            raise forms.ValidationError("Please choose an image file to upload.")
        return image
