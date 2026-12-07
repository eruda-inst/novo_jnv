from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import database

DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]
