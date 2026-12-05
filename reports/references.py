"""Bundled WHO reference data; no network access is required at runtime."""

import csv
from pathlib import Path


def bundled_reference(kind, sex):
    filename = {"boy": "boys", "girl": "girls"}[sex]
    with (Path(__file__).parent / "data" / f"{kind}_{filename}.csv").open() as source:
        return [
            {
                "age": int(row["Age"]),
                **{key: float(row[key]) for key in ("P3", "P15", "P50", "P85", "P97")},
            }
            for row in csv.DictReader(source)
        ]


def head_reference(sex):
    return bundled_reference("head_circumference", sex)
