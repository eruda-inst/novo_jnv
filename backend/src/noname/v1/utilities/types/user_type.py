from typing import Literal

type SortUsersBy = Literal[
    "id", "full_name", "email", "is_active", "created_at", "updated_at"
]
