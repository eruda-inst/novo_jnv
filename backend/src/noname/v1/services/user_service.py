import asyncio

from pydantic import PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import cruds, schemas


async def create_user(
    db: AsyncSession, current_user_id: PositiveInt, data: schemas.UserInSchema
) -> schemas.UserOutSchema:
    created_user = await cruds.create_user(db=db, data=data)
    role = await cruds.get_role_by(db=db, code="dashboards_analista")
    asyncio.create_task(
        cruds.add_roles_to_user_by(
            db=db,
            current_user_id=current_user_id,
            user_id=created_user.id,  # type: ignore
            roles=[role.id],  # type: ignore
        )
    )
    return schemas.UserOutSchema.model_validate(created_user)
