"""Compatibility for imports whose columns predate breast-side tracking."""


class BreastSideImportMixin:
    def before_import_row(self, row, **kwargs):
        if "amount" in row and "left_amount" not in row and "right_amount" not in row:
            row["left_amount"] = row["right_amount"] = None
        if "method" in row and "last_breast" not in row:
            row["last_breast"] = None
        return super().before_import_row(row, **kwargs)
