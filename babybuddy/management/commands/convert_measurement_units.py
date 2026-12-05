"""Preview or apply canonical-unit conversion after the schema migration."""

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from core.measurement_conversion import convert_database
from core.measurement_units import DEFAULTS, UNITS


class Command(BaseCommand):
    help = "Preview legacy measurement conversion to cm, kg and K; --apply writes a backup first."

    def add_arguments(self, parser):
        parser.add_argument("--database", default="default")
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--backup")
        for quantity in DEFAULTS:
            parser.add_argument(
                f"--{quantity}-source",
                choices=list(UNITS[quantity]),
                default=DEFAULTS[quantity],
            )

    def handle(self, *args, **options):
        try:
            counts = convert_database(
                apps,
                database=options["database"],
                sources={key: options[f"{key}_source"] for key in DEFAULTS},
                apply=options["apply"],
                backup=options["backup"],
            )
        except (ValueError, KeyError, OSError) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            "Applied" if options["apply"] else "Preview only; no values changed"
        )
        for name, count in counts.items():
            self.stdout.write(f"{name}: {count}")
