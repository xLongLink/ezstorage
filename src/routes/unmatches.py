from longlink import Context, APIRouter
from sqlmodel import col, select
from collections.abc import Sequence
from src.models.unmatches import Unmatch
from src.schemas.unmatches import UnmatchRead

router = APIRouter(prefix="/api/unmatches")


@router.get("", response_model=list[UnmatchRead])
async def unmatches_get_endpoint(ctx: Context) -> Sequence[Unmatch]:
    """List retained allocation corrections, including payments rematched elsewhere."""

    result = await ctx.database.exec(
        select(Unmatch).order_by(col(Unmatch.created_at).desc(), col(Unmatch.id).desc())
    )
    corrections = result.all()
    return corrections
