from typing import Annotated
from fastapi import Query, Response
from longlink import Context, APIRouter
from src.services import reports
from src.schemas.reports import CashReport, CashReportFilters

router = APIRouter(prefix="/api/reports")


@router.get("/cash", response_model=CashReport)
async def cash_report_get_endpoint(
    filters: Annotated[CashReportFilters, Query()], ctx: Context
) -> CashReport:
    """Summarize actual external cash by category, period, and account."""

    return await reports.cash_report(ctx.database, filters)


@router.get("/cash.csv", response_model=None)
async def cash_report_csv_endpoint(
    filters: Annotated[CashReportFilters, Query()], ctx: Context
) -> Response:
    """Download the same categorized summary without interpreting user labels."""

    report = await reports.cash_report(ctx.database, filters)
    return Response(
        content=reports.cash_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="cash-summary.csv"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
