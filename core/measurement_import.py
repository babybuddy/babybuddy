"""Preserve scale provenance when importing old or explicitly scaled CSV rows."""

from .measurement_units import CANONICAL, convert


class MeasurementImportResource:
    measurement_field = ""
    quantity = ""

    def before_import_row(self, row, **kwargs):
        field = self.measurement_field
        if field in row:
            unit = row.get("unit") or ""
            if unit:
                value = convert(
                    float(row[field]), unit, CANONICAL[self.quantity], self.quantity
                )
                if value < 0 or (self.quantity != "temperature" and value == 0):
                    raise ValueError("Invalid measurement.")
                row[field] = value
                unit = CANONICAL[self.quantity]
            row["unit"] = unit
        return super().before_import_row(row, **kwargs)
