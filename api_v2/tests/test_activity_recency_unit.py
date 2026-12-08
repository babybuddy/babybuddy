from datetime import datetime, timezone
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from dashboard.activity_recency import latest_activities
from core import models


class ActivityRecencyTests(SimpleTestCase):
    def test_permissions_skip_queries(self):
        user = Mock()
        user.has_perm.return_value = False
        with patch.object(models.Feeding.objects, "filter") as query:
            self.assertEqual(latest_activities(user, datetime.now(timezone.utc)), [])
            query.assert_not_called()

    def test_groups_by_child_without_history_limit_and_excludes_future(self):
        now = datetime(2026, 11, 30, tzinfo=timezone.utc)
        for model, kind, field in (
            (models.Feeding, "feedings", "start"),
            (models.Sleep, "sleep", "start"),
            (models.DiaperChange, "changes", "time"),
        ):
            for child_id in (None, 2):
                with self.subTest(kind=kind, child_id=child_id):
                    user = Mock()
                    user.has_perm.side_effect = (
                        lambda permission: permission
                        == f"core.view_{model._meta.model_name}"
                    )
                    query = Mock()
                    query.filter.return_value = query
                    query.order_by.return_value.values.return_value.annotate.return_value = [
                        {"child_id": 2, "at": now}
                    ]
                    with patch.object(
                        model.objects, "filter", return_value=query
                    ) as manager:
                        self.assertEqual(
                            latest_activities(user, now, child_id),
                            [{"child_id": 2, "kind": kind, "at": now.isoformat()}],
                        )
                    manager.assert_called_once_with(**{f"{field}__lte": now})
                    query.order_by.assert_called_once_with()
                    query.order_by.return_value.values.assert_called_once_with(
                        "child_id"
                    )
                    aggregate = query.order_by.return_value.values.return_value.annotate.call_args.kwargs[
                        "at"
                    ]
                    self.assertEqual(aggregate.source_expressions[0].name, field)
                    if child_id is not None:
                        query.filter.assert_called_once_with(child_id=child_id)
                    else:
                        query.filter.assert_not_called()
