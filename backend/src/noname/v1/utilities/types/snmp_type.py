from typing import Literal

type SNMPVersion = Literal["1", "2c"]

type SNMPValue = int | str | bytes | None
