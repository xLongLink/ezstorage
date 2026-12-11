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
uv run pytest
uv build
```

Database tests require `DATABASE_URL`, an asynchronous SQLAlchemy PostgreSQL
URL for a disposable database. The test user needs permission to create schemas.
Each test owns a separate schema and removes only that schema.
CI provides a PostgreSQL service; local tests do not provision containers.
Never point these tests at an application database.

## Code layout

- `src/ezstorage/engine.py`: supported API, ledger scoping, transactions, posting, and record loading.
- `src/ezstorage/models.py`: accounting tables and host metadata registration.
- `src/ezstorage/schemas.py`: typed public inputs and results.
- `src/ezstorage/money.py`: exact monetary conversion.
- `tests/unit/`: numeric boundaries.
- `tests/integration/`: persistence, atomicity, PostgreSQL concurrency, and host migrations.
- `tests/property_based/`: generated transaction sequences and accounting identities.
- `docs/`: VitePress documentation source and website configuration.

Keep session and outer transaction ownership in the host. Aggregate reports in
PostgreSQL integer units; convert to Decimal only after aggregation.
`Accounting` owns operation savepoints. Add comments for invariants
and non-obvious backend behavior, not line-by-line narration.

## Accounting changes

Document new semantics before adding functionality. Derive expected results
independently, not from ezstorage output. Run relevant integration, property,
PostgreSQL, and migration smoke tests before claiming correctness.

PostgreSQL is the only supported database. Hosts own authentication and ledger
authorization. Keep ledger-scoped queries and composite foreign keys intact.

Migrations belong to consuming projects. Tests cover generating the initial
accounting schema alongside host tables. Legacy-schema upgrades are not provided.

Public methods on `Accounting`, schemas, monetary functions, exception types,
and `models.Base.metadata` form the supported interface.
Persistence classes and service internals are not extension APIs.
Use semantic versioning and document breaking changes in the changelog.

## Documentation

Use Node.js 22.12+ and npm:

```sh
cd docs
npm ci
npm run dev
```

Open the local URL printed by VitePress. Run `npm run build` before publishing.
Changes to `docs/` on `main` deploy automatically to
[GitHub Pages](https://xlonglink.github.io/ezstorage/).
