from typing import Annotated
from pydantic import Field, StringConstraints

MAX_UNITS = 9_000_000_000_000_000_000

type Text = Annotated[str, StringConstraints(min_length=1, max_length=255)]
type AccountCode = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=255)]
type Money = Annotated[int, Field(strict=True, ge=-MAX_UNITS, le=MAX_UNITS)]
