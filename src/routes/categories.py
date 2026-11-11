from typing import Annotated
from fastapi import Form, HTTPException
from longlink import Context, APIRouter
from sqlmodel import col, select
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.categories import Category
from src.schemas.categories import CategoryRead, CategoryCreate

router = APIRouter(prefix="/api/categories")


@router.get("", response_model=list[CategoryRead])
async def categories_get_endpoint(ctx: Context) -> Sequence[Category]:
    """List the company's available cash classifications."""

    result = await ctx.database.exec(
        select(Category).order_by(col(Category.name), col(Category.id))
    )
    categories = result.all()
    return categories


@router.post("", response_model=CategoryRead, status_code=201)
async def category_post_endpoint(
    data: Annotated[CategoryCreate, Form()], ctx: Context
) -> Category:
    """Create a label without confusing it with the implicit Uncategorized group."""

    if data.name.casefold() == "uncategorized":
        raise HTTPException(
            status_code=422, detail="Uncategorized is reserved for unlabeled movements"
        )
    category = Category(name=data.name)
    ctx.database.add(category)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        raise HTTPException(
            status_code=409, detail="Category name already exists"
        ) from None
    return category
