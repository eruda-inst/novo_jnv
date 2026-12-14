from typing import Annotated, Literal, TypeVar

from fastapi import Query

T = TypeVar("T")

type PageQueryParameter = Annotated[int, Query(ge=1, description="Current page.")]

type LimitQueryParameter = Annotated[
    int, Query(ge=1, description="Total items per page.")
]

type SortOrderQueryParameter = Annotated[
    Literal["asc", "desc"],
    Query(description="Direction used to sort the retrieved items."),
]

type SortByQueryParameter[T] = Annotated[
    T, Query(description="Attribute used to sort the retrieved items.")
]

type OLT_IDQueryParameter = Annotated[int, Query(ge=1, description="ID of the OLT.")]

type SlotQueryParameter = Annotated[int, Query(ge=1, description="Number of the slot.")]

type PONQueryParameter = Annotated[int, Query(ge=1, description="Number of the PON.")]
