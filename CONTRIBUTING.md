# Contributing

Use Python 3.12 or newer and uv. Install the locked development environment:

```sh
uv sync --locked
```

## Checks

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest -m 'not postgres and not differential'
uv run pytest -m differential
uv run pytest -m postgres
uv build
```

Differential tests require Beancount 3.2.0 from the lockfile and hledger 1.42.1.
Install the upstream hledger release for your platform and put it on PATH, or
set `HLEDGER` to its executable. Missing or mismatched engines fail the tests.

PostgreSQL tests start `postgres:17.7-alpine` with Testcontainers when Docker
is available. Alternatively, set `DATABASE_URL` to an asynchronous SQLAlchemy
PostgreSQL URL for a disposable database. The test user needs permission to
create schemas. Each test owns a separate schema and removes only that schema.
Never point these tests at an application database.

## Code layout

- `src/blackhole/engine.py`: supported API and operation boundaries.
- `src/blackhole/database.py`: scoped authorization, locking, and record loading.
- `src/blackhole/services/`: catalog rules and journal posting.
- `src/blackhole/reporting.py`: database-independent report calculations.
- `src/blackhole/models.py`: accounting tables and host metadata registration.
- `src/blackhole/schemas.py`: typed public inputs and results.
- `src/blackhole/money.py`: exact monetary conversion and explicit rounding.
- `tests/unit/`: numeric boundaries.
- `tests/integration/`: persistence, atomicity, PostgreSQL concurrency, and host migrations.
- `tests/differential/`: comparisons against independent engines.
- `tests/property_based/`: generated transaction sequences and accounting identities.
- `tests/scenarios/`: canonical inputs and their Blackhole adapter.
- `tests/reference_engines/`: independent arithmetic and external adapters.

Keep accounting rules in services, SQL operations in persistence code, and
report arithmetic independent of the database. Add comments for invariants
and non-obvious backend behavior, not line-by-line narration.

## Accounting changes

Document new semantics before adding functionality. Extend canonical scenarios
from independently calculated inputs, not Blackhole output. Run relevant
reference, property, and PostgreSQL tests before claiming correctness.
Record unsupported comparisons and any intentional difference.

Migrations belong to consuming projects. A schema change needs upgrade guidance
and host-generated migration tests, not a library-owned Alembic revision.

Public methods on `Accounting`, schemas, monetary functions, exception types,
and `models.Base.metadata` / `models.register()` form the supported interface.
Persistence classes and service/reporting internals are not extension APIs.
Use semantic versioning and document breaking changes in the changelog.
