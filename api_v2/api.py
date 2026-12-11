from ninja import NinjaAPI
from ninja.security import django_auth

from .upcoming import router as upcoming_router
from .workspace import router as workspace_router
from .health import router as health_router
from .dashboard import router as dashboard_router
from .activity_charts import router as charts_router

api = NinjaAPI(
    title="Baby Buddy API v2",
    version="2.0.0",
    urls_namespace="api-v2",
    auth=django_auth,
)
api.add_router("", health_router)
api.add_router("", dashboard_router)
api.add_router("", charts_router)

api.add_router("", workspace_router)

api.add_router("", upcoming_router)

from .treatment_management import router as treatment_management_router

api.add_router("", treatment_management_router)

from .countdowns import router as countdown_router

api.add_router("", countdown_router)

from .note_attachments import router as note_attachments_router

api.add_router("", note_attachments_router)

from .reports import router as reports_router

api.add_router("", reports_router)

from .custom_activities import router as custom_activities_router

api.add_router("", custom_activities_router)

from .activity_summary import router as activity_summary_router

api.add_router("", activity_summary_router)

from .baths import router as baths_router

api.add_router("", baths_router)

from .pdf_reports import router as pdf_reports_router

api.add_router("", pdf_reports_router)

from .milestones import router as milestones_router

api.add_router("", milestones_router)

from .latest_activity_cards import router as latest_activity_cards_router

api.add_router("", latest_activity_cards_router)

from .feeding_summary import router as feeding_summary_router

api.add_router("", feeding_summary_router)

from .connected_apps import router as connected_apps_router

api.add_router("", connected_apps_router)

from .app_pairing import router as app_pairing_router

api.add_router("", app_pairing_router)

from .audit import router as audit_router

api.add_router("", audit_router)

from .care_events import router as care_events_router

api.add_router("", care_events_router)

from .care_insights import router as care_insights_router

api.add_router("", care_insights_router)

from .diaper_inventory import router as diaper_inventory_router

api.add_router("", diaper_inventory_router)

from .app_releases import router as app_releases_router

api.add_router("", app_releases_router)

from .offline import router as offline_router

api.add_router("", offline_router)

from .mcp import router as mcp_router

api.add_router("", mcp_router)

from babybuddy.mcp_oauth import MissingCredential, challenge

api.add_exception_handler(MissingCredential, challenge)
