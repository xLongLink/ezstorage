import io
import csv
from decimal import Decimal
from fastapi import HTTPException
from sqlmodel import col, select
from src.models.accounts import Account
from src.schemas.reports import (
    CashReport,
    CashReportEntry,
    CashReportFilters,
    CashReportCategory,
)
from src.models.categories import Category
from src.models.transactions import Transaction
from sqlmodel.ext.asyncio.session import AsyncSession


async def cash_report(database: AsyncSession, filters: CashReportFilters) -> CashReport:
    """Calculate category totals and detail rows from the same filtered snapshot."""

    if (
        filters.from_date is not None
        and filters.to_date is not None
        and filters.from_date > filters.to_date
    ):
        raise HTTPException(
            status_code=422, detail="From date must not be after to date"
        )
    account = None
    if filters.account_id is not None:
        account = await database.get(Account, filters.account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
    query = (
        select(Transaction, Account.name, Category.name)
        .select_from(Transaction)
        .join(Account, col(Transaction.account_id) == col(Account.id))
        .outerjoin(Category, col(Transaction.category_id) == col(Category.id))
        .where(col(Transaction.voided_at).is_(None))
    )
    if filters.from_date is not None:
        query = query.where(Transaction.date >= filters.from_date)
    if filters.to_date is not None:
        query = query.where(Transaction.date <= filters.to_date)
    if filters.account_id is not None:
        query = query.where(Transaction.account_id == filters.account_id)
    result = await database.exec(
        query.order_by(col(Transaction.date).desc(), col(Transaction.id).desc())
    )
    rows = result.all()
    entries = []
    groups: dict[int | None, CashReportCategory] = {}
    for transaction, account_name, category_name in rows:
        category_name = category_name if category_name is not None else "Uncategorized"
        entry = CashReportEntry.model_validate(
            {
                "id": transaction.id,
                "date": transaction.date,
                "account": account_name,
                "category": category_name,
                "direction": transaction.direction,
                "account_id": transaction.account_id,
                "category_id": transaction.category_id,
                "description": transaction.description,
                "amount_cents": transaction.amount_cents,
            }
        )
        entries.append(entry)
        group = groups.get(transaction.category_id)
        if group is None:
            group = CashReportCategory(
                category_id=transaction.category_id, category=category_name
            )
            groups[transaction.category_id] = group
        if transaction.direction == "in":
            group.total_in_cents += transaction.amount_cents
        else:
            group.total_out_cents += transaction.amount_cents
        group.net_cents = group.total_in_cents - group.total_out_cents
    total_in = sum(group.total_in_cents for group in groups.values())
    total_out = sum(group.total_out_cents for group in groups.values())
    return CashReport(
        account=account.name if account is not None else None,
        to_date=filters.to_date,
        from_date=filters.from_date,
        account_id=filters.account_id,
        entries=entries,
        net_cents=total_in - total_out,
        categories=sorted(
            groups.values(),
            key=lambda group: (group.category.casefold(), group.category_id or 0),
        ),
        total_in_cents=total_in,
        total_out_cents=total_out,
    )


def csv_text(value: str) -> str:
    """Keep user-controlled labels from becoming spreadsheet formulas."""

    return (
        "'" + value
        if value.startswith(("\t", "\r", "\n"))
        or value.lstrip().startswith(("=", "+", "-", "@"))
        else value
    )


def cash_csv(report: CashReport) -> str:
    """Export the displayed category summary with its filters and exact totals."""

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Row type",
            "From date",
            "To date",
            "Account",
            "Category",
            "Money in",
            "Money out",
            "Net cash movement",
        ]
    )
    context = [
        str(report.from_date or ""),
        str(report.to_date or ""),
        csv_text(report.account or "All accounts"),
    ]
    for group in report.categories:
        writer.writerow(
            [
                "Category",
                *context,
                csv_text(group.category),
                f"{Decimal(group.total_in_cents) / 100:.2f}",
                f"{Decimal(group.total_out_cents) / 100:.2f}",
                f"{Decimal(group.net_cents) / 100:.2f}",
            ]
        )
    writer.writerow(
        [
            "Total",
            *context,
            "",
            f"{Decimal(report.total_in_cents) / 100:.2f}",
            f"{Decimal(report.total_out_cents) / 100:.2f}",
            f"{Decimal(report.net_cents) / 100:.2f}",
        ]
    )
    return output.getvalue()
