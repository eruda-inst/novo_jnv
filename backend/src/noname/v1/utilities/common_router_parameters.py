from typing import Annotated, Literal, TypeVar

from fastapi import Query

T = TypeVar("T")

PageQueryParameter = Annotated[
    int, Query(ge=1, description="Current page.", examples=[1])
]

LimitQueryParameter = Annotated[
    int, Query(ge=1, description="Total items per page.", examples=[10])
]

SortOrderQueryParameter = Annotated[
    Literal["asc", "desc"],
    Query(description="Direction used to sort the retrieved items."),
]

SortByQueryParameter = Annotated[
    T, Query(description="Attribute used to sort the retrieved items.")
]
