import hashlib
import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from blackhole import exceptions, models, money, schemas


class Accounting:
    """Operate on one authorized ledger inside a caller-owned transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str, grants: frozenset[UUID]) -> None:
        if not actor.strip() or len(actor) > 255:
            raise ValueError("Actor must contain 1–255 characters")
        self.session = session
        self.ledger_id = ledger_id
        self.actor = actor
        self.grants = frozenset(grants)

    def _check(self) -> None:
        if self.ledger_id not in self.grants:
            raise exceptions.AccessDenied("Ledger access was not granted")
        if not self.session.in_transaction():
            raise exceptions.AccountingError("Begin a host transaction before using accounting")

    @asynccontextmanager
    async def _operation(self) -> AsyncGenerator[None]:
        self._check()
        try:
            async with self.session.begin_nested():
                yield
                await self.session.flush()
        except IntegrityError as error:
            raise exceptions.InvalidEntry("Accounting database constraint rejected the operation") from error

    async def _ledger(self, *, write: bool = False) -> models.Ledger:
        self._check()
        if write and self.session.get_bind().dialect.name == "sqlite":
            await self.session.execute(
                update(models.Ledger)
                .where(models.Ledger.id == self.ledger_id)
                .values(version=models.Ledger.version + 1)
            )
        result = await self.session.scalars(
            select(models.Ledger)
            .where(models.Ledger.id == self.ledger_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        ledger = result.one_or_none()
        if ledger is None:
            raise exceptions.NotFound("Ledger not found")
        return ledger

    async def create_ledger(self, config: schemas.LedgerConfig) -> schemas.LedgerConfig:
        """Create the ledger identified by this service's trusted grant."""
        self._check()
        if config.id != self.ledger_id:
            raise exceptions.AccessDenied("Configuration does not match the granted ledger")
        async with self._operation():
            self.session.add(models.Ledger(**config.model_dump()))
        return config

    async def _accounts(self) -> tuple[schemas.Account, ...]:
        result = await self.session.scalars(
            select(models.Account)
            .where(models.Account.ledger_id == self.ledger_id)
            .order_by(models.Account.code)
            .execution_options(populate_existing=True)
        )
        return tuple(schemas.Account.model_validate(account) for account in result)

    async def create_account(self, config: schemas.AccountConfig) -> schemas.Account:
        """Add an account; structure and classification are thereafter fixed."""
        async with self._operation():
            await self._ledger(write=True)
            accounts = await self._accounts()
            if any(account.code == config.code or account.id == config.id for account in accounts):
                raise exceptions.InvalidEntry("Account code or ID already exists")
            if config.parent_id is not None:
                parent = next((account for account in accounts if account.id == config.parent_id), None)
                if parent is None or parent.id == config.id:
                    raise exceptions.InvalidEntry("Parent must exist in the same ledger")
                if parent.postable or parent.kind != config.kind or not parent.active:
                    raise exceptions.InvalidEntry("Parent must be active, non-postable, and of the same class")
            account = models.Account(ledger_id=self.ledger_id, active=True, **config.model_dump())
            self.session.add(account)
            await self.session.flush()
            return schemas.Account.model_validate(account)

    async def set_account_active(self, account_id: UUID, *, active: bool) -> None:
        """Enable or disable future postings without altering account history."""
        async with self._operation():
            await self._ledger(write=True)
            result = await self.session.scalars(
                select(models.Account).where(
                    models.Account.ledger_id == self.ledger_id, models.Account.id == account_id
                )
            )
            account = result.one_or_none()
            if account is None:
                raise exceptions.NotFound("Account not found")
            account.active = active

    async def create_period(self, config: schemas.PeriodConfig) -> schemas.Period:
        """Create a non-overlapping inclusive accounting period."""
        async with self._operation():
            await self._ledger(write=True)
            result = await self.session.scalars(
                select(models.Period.id).where(
                    models.Period.ledger_id == self.ledger_id,
                    models.Period.start <= config.end,
                    models.Period.end >= config.start,
                )
            )
            if result.first() is not None:
                raise exceptions.InvalidEntry("Accounting periods cannot overlap")
            period = models.Period(ledger_id=self.ledger_id, **config.model_dump())
            self.session.add(period)
            await self.session.flush()
            return schemas.Period.model_validate(period)

    async def close_period(self, period_id: UUID) -> schemas.Period:
        """Permanently lock a period; no implicit closing journals are created."""
        async with self._operation():
            await self._ledger(write=True)
            result = await self.session.scalars(
                select(models.Period)
                .where(models.Period.ledger_id == self.ledger_id, models.Period.id == period_id)
                .execution_options(populate_existing=True)
            )
            period = result.one_or_none()
            if period is None:
                raise exceptions.NotFound("Period not found")
            if period.closed_at is None:
                period.closed_at = datetime.now(UTC)
                period.closed_by = self.actor
            await self.session.flush()
            return schemas.Period.model_validate(period)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        async with self._operation():
            ledger = await self._ledger(write=True)
            return await self._post(ledger, journal)

    async def _post(
        self, ledger: models.Ledger, journal: schemas.Journal, reverses_id: UUID | None = None
    ) -> schemas.Entry:
        amounts = tuple(money.units(posting.amount, ledger.scale) for posting in journal.postings)
        if any(value == 0 for value in amounts) or sum(amounts) != 0:
            raise exceptions.InvalidEntry("At least two nonzero postings must sum exactly to zero")
        payload = journal.model_dump(mode="json")
        for posting, value in zip(payload["postings"], amounts, strict=True):
            posting["amount"] = value
        payload["actor"] = self.actor
        payload["reverses_id"] = str(reverses_id) if reverses_id else None
        fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        result = await self.session.scalars(
            select(models.Entry).where(models.Entry.ledger_id == self.ledger_id, models.Entry.key == journal.key)
        )
        existing = result.one_or_none()
        if existing is not None:
            if existing.fingerprint != fingerprint:
                raise exceptions.IdempotencyConflict("Idempotency key was used with a different payload or actor")
            return await self._entry(existing.id, ledger.scale)
        accounts = {account.id: account for account in await self._accounts()}
        for posting in journal.postings:
            account = accounts.get(posting.account_id)
            if account is None:
                raise exceptions.InvalidEntry("Posting account must belong to this ledger")
            if not account.active or not account.postable:
                raise exceptions.InvalidEntry("Posting account must be active and postable")
            parent_id = account.parent_id
            while parent_id is not None:
                parent = accounts[parent_id]
                if not parent.active:
                    raise exceptions.InvalidEntry("Posting account has an inactive ancestor")
                parent_id = parent.parent_id
        result = await self.session.scalars(
            select(models.Period)
            .where(
                models.Period.ledger_id == self.ledger_id,
                models.Period.start <= journal.date,
                models.Period.end >= journal.date,
            )
            .execution_options(populate_existing=True)
        )
        period = result.one_or_none()
        if period is None:
            raise exceptions.InvalidEntry("Accounting date is not covered by a period")
        if period.closed_at is not None:
            raise exceptions.PeriodLocked("Accounting period is closed")
        if journal.corrects_id is not None:
            await self._entry(journal.corrects_id, ledger.scale)
        if reverses_id is not None:
            result = await self.session.scalars(
                select(models.Entry.id).where(
                    models.Entry.ledger_id == self.ledger_id, models.Entry.reverses_id == reverses_id
                )
            )
            if result.first() is not None:
                raise exceptions.InvalidEntry("Entry already has a direct reversal")
        entry = models.Entry(
            id=uuid4(),
            ledger_id=self.ledger_id,
            period_id=period.id,
            date=journal.date,
            key=journal.key,
            fingerprint=fingerprint,
            description=journal.description,
            recorded_at=datetime.now(UTC),
            actor=self.actor,
            reference=journal.reference,
            corrects_id=journal.corrects_id,
            reverses_id=reverses_id,
        )
        self.session.add(entry)
        await self.session.flush()
        defaults = {dimension.key: dimension.value for dimension in journal.dimensions}
        for position, (posting, value) in enumerate(zip(journal.postings, amounts, strict=True)):
            dimensions = defaults | {dimension.key: dimension.value for dimension in posting.dimensions}
            self.session.add(
                models.Line(
                    ledger_id=self.ledger_id,
                    entry_id=entry.id,
                    position=position,
                    account_id=posting.account_id,
                    units=value,
                    dimensions=dimensions,
                    reference=posting.reference,
                )
            )
        await self.session.flush()
        return await self._entry(entry.id, ledger.scale)

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Append an exact reversal in an open period, preserving dimensions."""
        async with self._operation():
            ledger = await self._ledger(write=True)
            original = await self._entry(entry_id, ledger.scale)
            journal = schemas.Journal(
                date=date,
                key=key,
                description=description,
                reference=original.reference,
                corrects_id=original.id,
                postings=tuple(
                    posting.model_copy(update={"amount": posting.amount.copy_negate()}) for posting in original.postings
                ),
            )
            return await self._post(ledger, journal, reverses_id=entry_id)

    async def _entries(self, scale: int, entry_id: UUID | None = None) -> tuple[schemas.Entry, ...]:
        query = (
            select(models.Entry, models.Line)
            .join(models.Line, models.Line.entry_id == models.Entry.id)
            .where(models.Entry.ledger_id == self.ledger_id)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id, models.Line.position)
            .execution_options(populate_existing=True)
        )
        if entry_id is not None:
            query = query.where(models.Entry.id == entry_id)
        result = await self.session.execute(query)
        headers: dict[UUID, models.Entry] = {}
        postings: dict[UUID, list[schemas.Posting]] = {}
        for entry, line in result:
            headers[entry.id] = entry
            postings.setdefault(entry.id, []).append(
                schemas.Posting(
                    account_id=line.account_id,
                    amount=money.amount(line.units, scale),
                    dimensions=tuple(
                        schemas.Dimension(key=key, value=value) for key, value in sorted(line.dimensions.items())
                    ),
                    reference=line.reference,
                )
            )
        return tuple(
            schemas.Entry(
                id=entry.id,
                ledger_id=entry.ledger_id,
                date=entry.date,
                key=entry.key,
                description=entry.description,
                recorded_at=entry.recorded_at.replace(tzinfo=UTC)
                if entry.recorded_at.tzinfo is None
                else entry.recorded_at,
                actor=entry.actor,
                reference=entry.reference,
                corrects_id=entry.corrects_id,
                reverses_id=entry.reverses_id,
                postings=tuple(postings[entry.id]),
            )
            for entry in headers.values()
        )

    async def _entry(self, entry_id: UUID, scale: int) -> schemas.Entry:
        entries = await self._entries(scale, entry_id)
        if not entries:
            raise exceptions.NotFound("Journal entry not found")
        return entries[0]

    @staticmethod
    def _matches(posting: schemas.Posting, filters: schemas.ReportFilter, accounts: set[UUID]) -> bool:
        dimensions = {dimension.key: dimension.value for dimension in posting.dimensions}
        return posting.account_id in accounts and all(
            dimensions.get(dimension.key) == dimension.value for dimension in filters.dimensions
        )

    @staticmethod
    def _selected(accounts: tuple[schemas.Account, ...], filters: schemas.ReportFilter) -> set[UUID]:
        if filters.account_id is None:
            return {account.id for account in accounts}
        if not any(account.id == filters.account_id for account in accounts):
            raise exceptions.NotFound("Report account not found")
        selected = {filters.account_id}
        if filters.descendants:
            while True:
                children = {account.id for account in accounts if account.parent_id in selected}
                expanded = selected | children
                if expanded == selected:
                    break
                selected = expanded
        return selected

    async def journal(self, filters: schemas.ReportFilter) -> tuple[schemas.Entry, ...]:
        """Return whole entries with at least one matching line, never partial journals."""
        ledger = await self._ledger()
        selected = self._selected(await self._accounts(), filters)
        entries = await self._entries(ledger.scale)
        return tuple(
            entry
            for entry in entries
            if (filters.start is None or entry.date >= filters.start)
            and entry.date <= filters.end
            and any(self._matches(posting, filters, selected) for posting in entry.postings)
        )

    async def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Return direct account movements; totals never double-count hierarchy rows."""
        ledger = await self._ledger()
        accounts = await self._accounts()
        selected = self._selected(accounts, filters)
        totals = {account.id: [0, 0] for account in accounts if account.id in selected}
        entries = await self._entries(ledger.scale)
        for entry in entries:
            if entry.date > filters.end or (filters.start is not None and entry.date < filters.start):
                continue
            for posting in entry.postings:
                if self._matches(posting, filters, selected):
                    value = money.units(posting.amount, ledger.scale)
                    totals[posting.account_id][0 if value > 0 else 1] += abs(value)
        rows = []
        for account in accounts:
            if account.id not in totals:
                continue
            debit, credit = totals[account.id]
            net = debit - credit
            normal = net if account.kind in {schemas.AccountType.ASSET, schemas.AccountType.EXPENSE} else -net
            rows.append(
                schemas.Balance(
                    account=account,
                    debit=money.amount(debit, ledger.scale),
                    credit=money.amount(credit, ledger.scale),
                    net=money.amount(net, ledger.scale),
                    normal=money.amount(normal, ledger.scale),
                )
            )
        debit = sum(pair[0] for pair in totals.values())
        credit = sum(pair[1] for pair in totals.values())
        return schemas.TrialBalance(
            rows=tuple(rows),
            debit=money.amount(debit, ledger.scale),
            credit=money.amount(credit, ledger.scale),
            difference=money.amount(debit - credit, ledger.scale),
        )

    async def balance(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.Balance:
        """Return an account balance, including descendants by default."""
        ledger = await self._ledger()
        accounts = await self._accounts()
        account = next((account for account in accounts if account.id == account_id), None)
        if account is None:
            raise exceptions.NotFound("Account not found")
        report = await self.trial_balance(filters.model_copy(update={"account_id": account_id}))
        debit = sum(money.units(row.debit, ledger.scale, bounded=False) for row in report.rows)
        credit = sum(money.units(row.credit, ledger.scale, bounded=False) for row in report.rows)
        net = debit - credit
        normal = net if account.kind in {schemas.AccountType.ASSET, schemas.AccountType.EXPENSE} else -net
        return schemas.Balance(
            account=account,
            debit=money.amount(debit, ledger.scale),
            credit=money.amount(credit, ledger.scale),
            net=money.amount(net, ledger.scale),
            normal=money.amount(normal, ledger.scale),
        )

    async def income_statement(self, filters: schemas.ReportFilter) -> schemas.IncomeStatement:
        """Report revenue less expenses over inclusive accounting dates."""
        ledger = await self._ledger()
        trial = await self.trial_balance(filters)
        revenue = -sum(
            money.units(row.net, ledger.scale, bounded=False) for row in trial.rows if row.account.kind == "revenue"
        )
        expenses = sum(
            money.units(row.net, ledger.scale, bounded=False) for row in trial.rows if row.account.kind == "expense"
        )
        return schemas.IncomeStatement(
            revenue=money.amount(revenue, ledger.scale),
            expenses=money.amount(expenses, ledger.scale),
            profit=money.amount(revenue - expenses, ledger.scale),
        )

    async def balance_sheet(self, filters: schemas.ReportFilter, *, fiscal_start: date) -> schemas.BalanceSheet:
        """Include cumulative unclosed earnings in equity, without closing journals."""
        if filters.start is not None:
            raise exceptions.InvalidEntry("Balance sheet is cumulative; omit filter start")
        if fiscal_start > filters.end:
            raise exceptions.InvalidEntry("Fiscal start must not follow report end")
        ledger = await self._ledger()
        trial = await self.trial_balance(filters)
        totals = {kind: 0 for kind in schemas.AccountType}
        for row in trial.rows:
            totals[row.account.kind] += money.units(row.net, ledger.scale, bounded=False)
        current = await self.income_statement(filters.model_copy(update={"start": fiscal_start}))
        profit = money.units(current.profit, ledger.scale, bounded=False)
        earnings = -totals[schemas.AccountType.REVENUE] - totals[schemas.AccountType.EXPENSE]
        assets = totals[schemas.AccountType.ASSET]
        liabilities = -totals[schemas.AccountType.LIABILITY]
        contributed = -totals[schemas.AccountType.EQUITY]
        equity = contributed + earnings
        return schemas.BalanceSheet(
            assets=money.amount(assets, ledger.scale),
            liabilities=money.amount(liabilities, ledger.scale),
            contributed_equity=money.amount(contributed, ledger.scale),
            prior_earnings=money.amount(earnings - profit, ledger.scale),
            current_profit=current.profit,
            equity=money.amount(equity, ledger.scale),
            difference=money.amount(assets - liabilities - equity, ledger.scale),
        )

    async def general_ledger(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.GeneralLedger:
        """Return opening and closing net balances with full matching journals."""
        ledger = await self._ledger()
        selected_filter = filters.model_copy(update={"account_id": account_id})
        accounts = self._selected(await self._accounts(), selected_filter)
        entries = await self._entries(ledger.scale)
        opening = closing = 0
        movements = []
        for entry in entries:
            if entry.date > filters.end:
                continue
            matching = tuple(posting for posting in entry.postings if self._matches(posting, filters, accounts))
            if not matching:
                continue
            value = sum(money.units(posting.amount, ledger.scale) for posting in matching)
            closing += value
            if filters.start is not None and entry.date < filters.start:
                opening += value
            else:
                movements.append(entry)
        return schemas.GeneralLedger(
            account_id=account_id,
            opening=money.amount(opening, ledger.scale),
            entries=tuple(movements),
            closing=money.amount(closing, ledger.scale),
        )

    async def export(self) -> schemas.Export:
        """Return all records in stable order; serialize with model_dump_json()."""
        ledger = await self._ledger()
        result = await self.session.scalars(
            select(models.Period).where(models.Period.ledger_id == self.ledger_id).order_by(models.Period.start)
        )
        periods = tuple(schemas.Period.model_validate(period) for period in result)
        return schemas.Export(
            ledger=schemas.LedgerConfig.model_validate(ledger),
            accounts=await self._accounts(),
            periods=periods,
            entries=await self._entries(ledger.scale),
        )
