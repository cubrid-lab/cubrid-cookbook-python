# pycubrid Examples

Direct database access using the [pycubrid](https://github.com/cubrid-lab/pycubrid) DB-API 2.0 driver — a pure Python connector for CUBRID with no C dependencies.

## Features

- PEP 249 (DB-API 2.0) compliant — standard Python database interface
- `qmark` parameter style — uses `?` placeholders for safe, parameterized queries
- Full CRUD with `cursor.execute()` and `cursor.executemany()` for batch operations
- Transaction control — `commit()`, `rollback()`, savepoints, and `autocommit` mode
- Large Object support — insert `str`/`bytes` into `CLOB`/`BLOB` columns, read them back with `pycubrid.lob.Lob`
- PEP 249 exception hierarchy — `DatabaseError`, `IntegrityError`, `OperationalError`, etc.

## Prerequisites

- Python 3.11+
- CUBRID running on `localhost:33000` with database `testdb`

The root project Docker Compose provides CUBRID. Start from the repository root:

```bash
make docker-up
```

## Setup

Run from the repository root:

```bash
pip install -r fundamentals/pycubrid/requirements.txt
```

These recipes use the published `pycubrid>=1.9,<2` release line: the
`16_batch_error_handling.py` and `20_timezone_datetime.py` goldens assume the
`errno`-carrying batch errors (#390) and the CAS session kept across
`commit()` (#468/#472) that first shipped in 1.8.0, and
`10_collection_columns.py` binds collections with the typed
`Set`/`Multiset`/`Sequence` parameters that first shipped in 1.9.0 (#567).
Reading collections as `frozenset`/`list` needs only the `decode_collections=True`
connect option (1.2.0+); without it the driver returns raw `bytes`. The smoke workflow
constrains installation to its selected published driver version.

## Examples

| File | Topic | Key Concepts |
|------|-------|--------------|
| `01_connect.py` | Connecting to CUBRID | `pycubrid.connect()`, `cursor.description`, server metadata |
| `02_crud.py` | CRUD operations | INSERT/SELECT/UPDATE/DELETE, `executemany()`, `fetchall()` |
| `03_transactions.py` | Transaction control | `commit()`, `rollback()`, savepoints, `autocommit` |
| `04_prepared.py` | Parameterized queries | `qmark` style, SQL injection safety, batch inserts |
| `05_error_handling.py` | Exception handling | PEP 249 exception hierarchy, error recovery |
| `06_lob.py` | Large objects | CLOB/BLOB, inserting `str`/`bytes`, reading LOB data back with `Lob` |
| `07_merge_upsert.py` | Idempotent sync with MERGE | `MERGE INTO ... USING`, staging tables, deactivate missing rows |
| `08_hierarchy_connect_by.py` | Tree traversal | `CONNECT BY PRIOR`, `START WITH`, `LEVEL`, org charts |
| `09_serial_order_numbers.py` | Business IDs with SERIAL | `CREATE SERIAL`, `NEXT_VALUE`, sequential order numbers; refuses existing `cookbook_order_seq`, `cookbook_serial_orders` or `cookbook_order_lines` and drops only what it created |
| `10_collection_columns.py` | Native collection columns | `SET`, `MULTISET`, `LIST`, typed `Set`/`Multiset`/`Sequence` binding, `decode_collections=True` |
| `11_bulk_etl_pipeline.py` | Chunked ETL pipeline | staging table, `executemany()` chunks, validation, upsert apply |
| `12_pool_retry_worker.py` | Connection pool & retry | minimal pool, exponential backoff, transient error recovery |
| `13_atomic_counters.py` | Atomic counters | `ON DUPLICATE KEY UPDATE` (atomic SQL-side increment; a bare SELECT-then-INSERT/UPDATE is not a concurrency-safe fallback), hot-path metrics, rankings |
| `14_manual_cascade_delete.py` | App-managed cascades | child-first deletes, preview counts, CUBRID no-CASCADE workaround |
| `15_cursor_memory_bound.py` | Bounded fetch with ``fetch_size`` | tracemalloc, fetch_size vs arraysize, peak-memory comparison |
| `16_batch_error_handling.py` | All-or-nothing batch recovery | ``executemany_batch`` error paths, `rollback()` for all-or-nothing semantics |
| `17_window_functions.py` | Analytic (window) functions | `ROW_NUMBER`/`RANK`/`DENSE_RANK`, `LAG`, running `SUM` `OVER (PARTITION BY ... ORDER BY ...)` |
| `18_recursive_cte.py` | Recursive CTEs | `WITH RECURSIVE`, number series, hierarchy path building (contrast with 08 CONNECT BY) |
| `19_pagination.py` | Server-side pagination | `LIMIT`/`OFFSET` vs CUBRID `FOR ORDERBY_NUM() BETWEEN`, `ROWNUM` caveat (docstring note) |
| `20_timezone_datetime.py` | Timezone-aware datetimes | `DATETIMETZ`/`DATETIMELTZ`/`TIMESTAMPTZ` native reads, `SET TIME ZONE`, `TO_CHAR(... TZR)` |
| `21_enum_type.py` | The ENUM column type | declaration-order sorting, `col + 0` ordinal, out-of-set rejection |
| `22_date_formatting.py` | Date formatting & parsing | `TO_CHAR(date/number, fmt)`, `TO_DATE(str, fmt)`, fixed-width padding |

The MERGE lesson (`07_merge_upsert.py`) needs a disposable database where
`cookbook_merge_products` and `cookbook_product_stage` do not already exist.
It refuses an existing name without replacing its table or rows. Cleanup only
drops tables created by that invocation, including after partial setup or a
failed MERGE. A cleanup failure does not hide the original error; after a
successful lesson, a cleanup failure still makes the run fail. Use a fresh
disposable database if either name is occupied; do not delete existing data
to make room for the example. Both snapshot results and normal output stay
the same.

The memory probe in `15_cursor_memory_bound.py` returns peak traced Python
memory and monotonic elapsed seconds for query execution and row fetching.
Connection setup and cleanup are outside the timed scan. Both fetch modes
verify the full row count and release tracing, the cursor and the connection
even on failure. Cleanup attempts continue after an error; a scan error remains
the primary failure, while a cleanup error after a successful scan is reported.
The printed memory-comparison output is unchanged. Offline timing and cleanup
regressions run in `make test`; the golden script still requires live CUBRID.

## Run

```bash
python fundamentals/pycubrid/01_connect.py
python fundamentals/pycubrid/02_crud.py
python fundamentals/pycubrid/03_transactions.py
python fundamentals/pycubrid/04_prepared.py
python fundamentals/pycubrid/05_error_handling.py
python fundamentals/pycubrid/06_lob.py
```

Each script is self-contained — it creates its own tables, runs examples, and cleans up.

### Pool and retry worker

`12_pool_retry_worker.py` is a teaching example for borrowing, returning and replacing
connections. Its size limits the idle cache; concurrent borrowers can open additional
connections, so it provides no total connection limit or checkout timeout.

A failed health probe closes its cursor and replaces a connection after an
`OperationalError` or `InterfaceError`. A nonretryable callback error closes the borrowed
connection and propagates the original error, even if cleanup also fails. The retry
count, exponential backoff and conditional job-claim SQL stay the same.

The resource-ownership regression tests use fake connections and require no database:

```bash
python -m pytest tests/test_pool_retry_recipe.py -q
```

These checks run in `make test`; the recipe's golden still needs live CUBRID validation.

### Atomic counters with two writers

`13_atomic_counters.py` records its events through one cursor. The opt-in tests in
`tests/test_atomic_counters_live.py` run the same upsert from two connections and read the
total from a third. They need a dedicated CUBRID database, create a table with a random name
and drop it, and never touch `cookbook_counters`:

```bash
CUBRID_TEST_URL=cubrid+pycubrid://dba@localhost:33000/testdb \
    python -m pytest fundamentals/pycubrid/tests -v -s
```

On CUBRID 11.4.7 and 11.2.9 with pycubrid 1.18.0, two writers that made 25 increments each
always reached the full total, whether the row existed before or both tried to insert it
first. While one transaction holds its increment uncommitted, the second writer waits, then
adds to the committed value (or to the old value after a rollback). No run hit a deadlock or
a lock timeout; the tests retry those a bounded number of times and print how often. Without
`CUBRID_TEST_URL` the tests skip, and a skipped run is not evidence. They are not part of
`make test`, `make verify` or CI.

## Code Highlights

### Connecting to CUBRID

```python
import pycubrid

conn = pycubrid.connect(
    host="localhost",
    port=33000,
    database="testdb",
    user="dba",
    password="",
)
cursor = conn.cursor()
cursor.execute("SELECT 1 + 1 AS result")
print(cursor.fetchone()[0])  # 2
cursor.close()
conn.close()
```

### CRUD with Parameterized Queries

```python
# INSERT — qmark style (? placeholders)
cursor.execute(
    "INSERT INTO cookbook_crud_users (name, email, age) VALUES (?, ?, ?)",
    ("Alice", "alice@example.com", 30),
)

# Batch INSERT with executemany()
users = [("Bob", "bob@example.com", 25), ("Charlie", "charlie@example.com", 35)]
cursor.executemany(
    "INSERT INTO cookbook_crud_users (name, email, age) VALUES (?, ?, ?)",
    users,
)
conn.commit()

# SELECT with filtering
cursor.execute("SELECT name, age FROM cookbook_crud_users WHERE age >= ?", (30,))
for row in cursor.fetchall():
    print(f"  {row[0]}: age {row[1]}")
```

### Large Objects (CLOB/BLOB)

```python
from pycubrid.lob import Lob

# Store text in a CLOB column and bytes in a BLOB column: bind them directly
cursor.execute(
    "INSERT INTO cookbook_lob_documents (title, content) VALUES (?, ?)",
    ("README", "# README\n\nLarge document content here..."),
)
cursor.execute(
    "INSERT INTO cookbook_lob_files (filename, file_data) VALUES (?, ?)",
    ("image.png", b"\x89PNG\r\n..."),
)
conn.commit()

# A LOB column reads back as a dict; rebuild the Lob handle to read its bytes
cursor.execute("SELECT content FROM cookbook_lob_documents WHERE title = ?", ("README",))
clob = cursor.fetchone()[0]
text = Lob(conn, clob["lob_type"], clob["packed_lob_handle"]).read(clob["lob_length"])
print(text.decode("utf-8"))
```

An empty Python `bytes` value (`b""`) and SQL `NULL` are different things. In
`06_lob.py`, the `empty.bin` row starts as `b""`, but the recipe sends it down
an explicit `VALUES (?, NULL)` branch, so the column stores SQL `NULL`. On
readback that row has no LOB dict to read, so the script prints `(NULL)`. The
recipe does not store a zero-length BLOB.

`conn.create_lob(lob_type)` takes only a type code (`CUBRIDDataType.CLOB` or
`CUBRIDDataType.BLOB` from `pycubrid.constants`) and returns an empty server-side
`Lob` to `write()` to. `execute()` and the default `executemany()` cannot bind
that handle as a `?` parameter (they raise `ProgrammingError: unsupported
parameter type`), so these recipes insert `str`/`bytes` directly. The one
exception, since pycubrid 1.12.0, is `executemany(..., prepared=True)` on the sync
cursor with autocommit off, which binds a `Lob` of the same connection by its
handle.

## Expected Output

Running `01_connect.py`:

```
=== Basic Connection ===
1 + 1 = 2

=== Connection Info ===
CUBRID version: <server version>
Database: testdb
User: DBA@<hostname>

=== Cursor Description ===
Columns:
  id          type_code=8
  name        type_code=1
  val         type_code=12
Row: (1, 'hello', 3.14)

=== Multiple Queries ===
SELECT 1 AS a                            → 1
SELECT 'hello' AS b                      → hello
SELECT CURRENT_DATE AS today             → <today's date>
```

Running `02_crud.py`:

```
✓ Created table 'cookbook_crud_users'
✓ Inserted 5 rows

All users (5 rows):
   ID  Name          Email                      Age
  ---  ----          -----                      ---
    1  Alice         alice@example.com           30
    2  Bob           bob@example.com             25
    ...
```

## API Quick Reference

| Method | Description |
|--------|-------------|
| `pycubrid.connect(host, port, database, user, password)` | Open a connection |
| `conn.cursor()` | Create a cursor |
| `conn.commit()` / `conn.rollback()` | Transaction control |
| `conn.close()` | Close the connection |
| `conn.create_lob(lob_type)` | Create an empty server-side CLOB or BLOB `Lob` (type code only) |
| `conn.autocommit` | Get/set autocommit mode |
| `cursor.execute(sql, params)` | Execute a single query |
| `cursor.executemany(sql, seq_of_params)` | Execute batch query |
| `cursor.fetchone()` | Fetch one row |
| `cursor.fetchmany(size)` | Fetch `size` rows |
| `cursor.fetchall()` | Fetch all remaining rows |
| `cursor.description` | Column metadata (name, type_code, ...) |
| `cursor.rowcount` | Rows affected by last operation |
| `cursor.lastrowid` | Last AUTO_INCREMENT value |

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `pycubrid.exceptions.OperationalError: failed to connect to CUBRID broker` | Ensure CUBRID is running: `make docker-up` from repo root |
| `InterfaceError: Connection closed` | Don't reuse a closed connection — create a new one |
| `IntegrityError: UNIQUE violation` | The row already exists — use UPDATE or ON DUPLICATE KEY UPDATE |
| Parameters not binding | Use `?` placeholders (qmark style), not `%s` or `:name` |

## Learn More

- [pycubrid documentation](https://github.com/cubrid-lab/pycubrid)
- [PEP 249 — DB-API 2.0 Specification](https://peps.python.org/pep-0249/)
- [CUBRID SQL Guide](https://www.cubrid.org/manual/en/11.2/sql/index.html)
