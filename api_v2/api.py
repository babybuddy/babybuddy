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

from .countdowns import router as countdown_router

api.add_router("", countdown_router)

from .note_attachments import router as note_attachments_router

api.add_router("", note_attachments_router)
