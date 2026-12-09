from typing import Literal

type SortUsersBy = Literal[
    "id", "full_name", "email", "is_active", "created_at", "updated_at"
]

type SortPermissionsBy = Literal[
    "id", "name", "code", "is_active", "created_at", "updated_at"
]

type SortRolesBy = Literal[
    "id", "code", "name", "is_active", "created_at", "updated_at"
]
