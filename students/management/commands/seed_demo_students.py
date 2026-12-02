"""Create (or remove) demo students so pagination can be demonstrated.

    python manage.py seed_demo_students            # add 25 demo students
    python manage.py seed_demo_students --count 40
    python manage.py seed_demo_students --remove   # delete only the demo students

Only accounts whose username starts with "demo_student_" are ever created or
removed. Real student data is never touched. Demo accounts have no usable
password, so nobody can log in as them.
"""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from students.models import StudentProfile

PREFIX = "demo_student_"
CAREERS = [c[0] for c in StudentProfile.CAREER_CHOICES]
YEARS = [y[0] for y in StudentProfile.YEAR_CHOICES]


class Command(BaseCommand):
    help = "Create or remove demo students (for the Lab 8 pagination demo)."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=25)
        parser.add_argument(
            "--remove", action="store_true", help="Delete the demo students."
        )

    def handle(self, *args, **options):
        if options["remove"]:
            users = User.objects.filter(username__startswith=PREFIX)
            count = users.count()
            for user in users:  # per-object delete so image files are cleaned up
                user.delete()
            self.stdout.write(self.style.SUCCESS(f"Removed {count} demo student(s)."))
            return

        created = 0
        for i in range(1, options["count"] + 1):
            username = f"{PREFIX}{i:02d}"
            if User.objects.filter(username=username).exists():
                continue
            user = User.objects.create_user(username)
            user.set_unusable_password()
            user.save()
            StudentProfile.objects.create(
                user=user,
                full_name=f"Demo Student {i:02d}",
                college="Demo Institute of Technology",
                department="Data Science",
                year_of_study=YEARS[i % len(YEARS)],
                cgpa=f"{6 + (i % 40) / 10:.2f}",
                skills="Python, SQL",
                interests="Machine Learning",
                career_goal=CAREERS[i % len(CAREERS)],
            )
            created += 1
        self.stdout.write(
            self.style.SUCCESS(f"Created {created} demo student(s). Total demo: "
                               f"{User.objects.filter(username__startswith=PREFIX).count()}.")
        )
