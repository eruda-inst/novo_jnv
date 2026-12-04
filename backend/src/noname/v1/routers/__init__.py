from .authentication_router import authentication_router
from .datacom_router import command_router
from .olt_router import olt_router
from .permission_router import permission_router
from .role_router import role_router
from .user_router import user_router

__all__ = [
    "authentication_router",
    "command_router",
    "olt_router",
    "permission_router",
    "role_router",
    "user_router",
]
