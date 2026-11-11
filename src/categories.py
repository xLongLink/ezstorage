from fastapi import HTTPException
from src.models.categories import Category
from sqlmodel.ext.asyncio.session import AsyncSession


async def validate_category(database: AsyncSession, category_id: int | None) -> None:
    """Require a company category unless the cash movement is uncategorized."""

    if category_id is None:
        return
    category = await database.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
