from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

class Command(BaseCommand):
    help = "Create synthetic Campus Hub demo accounts; does not create campus content."

    @transaction.atomic
    def handle(self, *args, **options):
        fixed = [
            ("admin", "Demo Campus Admin", "ADMIN", "Administration"),
            ("viceadmin", "Demo Vice Admin", "VICE_ADMIN", "Technology Team"),
            ("deptstaff", "Demo Department Staff", "DEPARTMENT_STAFF", "Campus Office"),
            ("guard", "Demo Campus Guard", "GUARD", "Campus Security"),
        ]
        programs = ["Engineering", "Business", "Information Technology", "Arts and Sciences"]
        records = fixed + [(f"student{i:02d}", f"Demo Student {i:02d}", "STUDENT" if i <= 18 else "STAKEHOLDER", programs[(i-1) % len(programs)]) for i in range(1, 21)]
        created_count = 0
        for username, display, role, program in records:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "display_name": display,
                    "role": role,
                    "program": program,
                    "campus_id": f"DEMO-{username.upper()}",
                },
            )
            if created:
                user.set_password("campus-demo")
                user.save(update_fields=["password"])
                created_count += 1
        self.stdout.write(self.style.SUCCESS(
            f"Ready: {len(records)} synthetic account names; created {created_count} new accounts. "
            "Existing accounts were preserved. Departments/content remain empty; new accounts use campus-demo."
        ))
