from .authentication_router import authentication_router
from .dashboard_router import dashboard_router
from .datacom_router import datacom_router
from .fiberhome_router import fiberhome_router
from .olt_router import olt_router
from .permission_router import permission_router
from .role_router import role_router
from .user_router import user_router
from .vsol_router import vsol_router

__all__ = [
    "authentication_router",
    "dashboard_router",
    "datacom_router",
    "fiberhome_router",
    "olt_router",
    "permission_router",
    "role_router",
    "user_router",
    "vsol_router",
]
