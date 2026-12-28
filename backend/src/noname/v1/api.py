from fastapi import APIRouter

from noname.v1 import routers

api_v1_router = APIRouter(prefix="/api/v1")


api_v1_router.include_router(router=routers.authentication_router)
api_v1_router.include_router(router=routers.user_router)
api_v1_router.include_router(router=routers.permission_router)
api_v1_router.include_router(router=routers.role_router)
api_v1_router.include_router(router=routers.olt_router)
api_v1_router.include_router(router=routers.datacom_router)
api_v1_router.include_router(router=routers.fiberhome_router)
api_v1_router.include_router(router=routers.vsol_router)
api_v1_router.include_router(router=routers.dashboard_router)
