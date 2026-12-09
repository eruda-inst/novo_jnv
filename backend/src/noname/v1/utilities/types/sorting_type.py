from typing import Literal

SortUsersBy = Literal[
    "id", "full_name", "email", "is_active", "created_at", "updated_at"
]


SortPermissionsBy = Literal[
    "id", "name", "code", "is_active", "created_at", "updated_at"
]
