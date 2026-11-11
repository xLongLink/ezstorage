from pydantic import Field, BaseModel, ConfigDict, field_validator


class CategoryCreate(BaseModel):
    """Validate a reusable cash classification name."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # Category details
    name: str = Field(min_length=1, max_length=100)


class CategoryRead(BaseModel):
    """Expose named cash classifications."""

    model_config = ConfigDict(from_attributes=True)

    # Category details
    id: int
    name: str


class CategoryAssign(BaseModel):
    """Set a transaction's category, or clear it to Uncategorized."""

    model_config = ConfigDict(extra="forbid")

    # Category details
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("category_id", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        """Accept an empty optional selector as Uncategorized."""

        return None if isinstance(value, str) and not value.strip() else value
