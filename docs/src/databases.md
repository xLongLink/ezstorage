# Databases

## SQLite

Call `sqlite.configure(engine)` before you connect. This tells SQLite to check that linked records exist.

### Synchronous SQLite

```python
from ezstorages import sqlite
from sqlmodel import create_engine

engine = create_engine("sqlite:///./books.db")
sqlite.configure(engine)
```

### Asynchronous SQLite

```sh
pip install "ezstorages[aiosqlite]"
```

```python
from ezstorages import sqlite
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine("sqlite+aiosqlite:///./books.db")
sqlite.configure(engine)
```

## PostgreSQL

### Synchronous PostgreSQL

```sh
pip install "ezstorages[psycopg]"
```

```python
from sqlmodel import create_engine

engine = create_engine("postgresql+psycopg://...")
```

### Asynchronous PostgreSQL

```sh
pip install "ezstorages[asyncpg]"
```

```python
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine("postgresql+asyncpg://...")
```
