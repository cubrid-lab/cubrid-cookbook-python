# FastAPI Saga (Compensating Transactions)

Standalone FastAPI recipe implementing a Saga with compensating transactions for order execution.

## Files

- `main.py` - FastAPI app
- `database.py` - SQLAlchemy engine/session/base
- `models.py` - order, inventory, payment, and saga step models
- `schemas.py` - request/response models
- `routes.py` - all endpoints and saga flow
- `tests/test_main.py` - recipe test suite
- `tests/conftest.py` - test database fixture (live CUBRID or in-memory SQLite)

## Install

```bash
cd templates/api-service-fastapi/recipes/09-saga   # from the repository root
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

Default database URL:

`cubrid+pycubrid://dba@localhost:33000/testdb`

On startup the app creates any missing saga table (`cookbook_saga_orders`,
`cookbook_saga_inventory_items`, `cookbook_payment_accounts`,
`cookbook_saga_steps`), so the first `POST /inventory-items` works on a fresh
lab. Existing tables and their rows are left as they are.

## Endpoints

- `POST /inventory-items`
- `POST /payment-accounts`
- `POST /orders`
- `POST /orders/{order_key}/execute`
- `GET /orders/{order_key}`
- `GET /orders/{order_key}/steps`
- `POST /orders/{order_key}/recover`

## curl examples

Create inventory:

```bash
curl -X POST "http://127.0.0.1:8000/inventory-items" \
  -H "Content-Type: application/json" \
  -d '{"sku":"SKU-1","available_qty":10}'
```

Create payment account:

```bash
curl -X POST "http://127.0.0.1:8000/payment-accounts" \
  -H "Content-Type: application/json" \
  -d '{"client_id":"C1","available_cents":5000}'
```

Create order:

```bash
curl -X POST "http://127.0.0.1:8000/orders" \
  -H "Content-Type: application/json" \
  -d '{"order_key":"O-1","client_id":"C1","sku":"SKU-1","quantity":3,"total_cents":1200}'
```

Execute saga:

```bash
curl -X POST "http://127.0.0.1:8000/orders/O-1/execute"
```

Get order:

```bash
curl -X GET "http://127.0.0.1:8000/orders/O-1"
```

Get step history:

```bash
curl -X GET "http://127.0.0.1:8000/orders/O-1/steps"
```

Recover an order stuck in `processing`:

```bash
curl -X POST "http://127.0.0.1:8000/orders/O-1/recover" \
  -H "Content-Type: application/json" \
  -d '{"timeout_seconds":300}'
```

## Recovering a stuck order

`POST /orders/{order_key}/execute` commits each step's effect (the stock
reservation, the payment hold) in the same transaction that marks the step
`done`. If the process dies part way, the order stays `processing`.

`POST /orders/{order_key}/recover` puts such an order back to `pending`, but only
after it has been `processing` for longer than `timeout_seconds` (default 300); a
younger order returns 409. The reset is a conditional UPDATE on the order's
version and state. The age is measured from the order's last update, and the step
commits do not touch the order, so a run that is still active after
`timeout_seconds` can be reset. Pick a timeout well above the longest run.

Calling `execute` again then resumes the saga: steps already marked `done` are
skipped, not repeated. So each step takes effect exactly once, provided that the
first run has ended. If a later step fails, the skipped steps are compensated like
any other completed step.

### If the first run may still be active

`recover` looks only at the age of the order. It cannot see whether the first run
has crashed or is only slow. If it resets an order whose run is still active, the
next `execute` starts a second run of the same order. Then both runs can reserve
the stock and hold the money, or both can undo the same step: in a test, an order
for 1200 cents held 2400.

A long timeout makes this less likely, but does not rule it out. The caller also
chooses `timeout_seconds`, and the endpoint has no sign-in. To be safe, do one of
these:

- **Call `recover` only when you know that the run has ended,** for example after
  the application process that ran it has stopped. Do not let clients call it.
- **Let a run stop when it has lost the order.** Add this check to `routes.py`:

  ```python
  def _require_run(db: Session, order_id, run_version: int) -> None:
      owned = db.execute(
          update(Order)
          .where(Order.id == order_id, Order.version == run_version, Order.state == "processing")
          .values(state="processing")
      )
      if owned.rowcount != 1:
          db.rollback()
          raise HTTPException(status_code=409, detail="another run took over this order")
  ```

  In `execute_order`, set `run_version = order.version + 1` before the claim. Call
  `_require_run(db, order.id, run_version)` first in the `else:` branch of
  `reserve_inventory`, first in the `else:` branch of `charge_payment`, and before
  the updates of `confirm_shipment`. The check locks the order until the step is
  committed, so `recover` waits for the step, and a run that was replaced stops with
  409 and changes nothing more. The recipe does not contain this check.

## Adapt it to your own schema

### Data model

| Table | One row per | What the recipe relies on |
|---|---|---|
| `cookbook_saga_orders` | order | unique `order_key`; `state` and `version` decide who may run the order |
| `cookbook_saga_inventory_items` | product | unique `sku`; `available_qty` and `reserved_qty` move together |
| `cookbook_payment_accounts` | customer | unique `client_id`; `available_cents` and `held_cents` move together |
| `cookbook_saga_steps` | step of an order | unique (`order_id`, `step_name`), foreign key to the order; `status` is the saga's memory |

You probably have the first three in some form. `cookbook_saga_steps` belongs to
the recipe: keep it as it is, next to your order table.

Apart from an integer `id`, the recipe reads or writes these columns. Add the ones
that your tables do not have; some timestamps can go instead, see the next section:

| Table | Columns |
|---|---|
| orders | `order_key`, `client_id`, `sku`, `quantity`, `total_cents`, `state`, `failure_reason` (may be `NULL`), `version`, `created_at`, `updated_at` |
| products | `sku`, `available_qty`, `reserved_qty`, `version`, `created_at`, `updated_at` |
| accounts | `client_id`, `available_cents`, `held_cents`, `version`, `created_at`, `updated_at` |

### Map your columns

Change `models.py`; `routes.py` only uses the Python names. A column can have
another name in the database:

```python
class InventoryItem(Base):
    __tablename__ = "stock"
    id = Column("stock_no", Integer, primary_key=True)
    sku = Column("product_code", String(64), nullable=False, unique=True)
    available_qty = Column("on_hand", Integer, nullable=False)
    # keep the other columns: reserved_qty, version, created_at, updated_at
```

If your products or accounts have no `created_at` or `updated_at`, delete those
lines from the model. Without `created_at` on orders, delete it from the model and
from `OrderOut` in `schemas.py`. All other columns must stay.

Four things need care:

- **`version`** must exist on orders, products and accounts, start at 1 and never
  be `NULL`: a `NULL` stays `NULL` when it is raised, so the check would no longer
  notice that another request changed the row.
- **`orders.updated_at`** must stay, be `NOT NULL` and hold UTC. `recover` measures
  the age of a run from it, and resets the order without an age check when it is
  `NULL`. It must change when `execute` claims the order; the model does that with
  `onupdate`.
- **Every other writer** of the stock and balance columns must also raise
  `version`, or change the amount with a condition of its own. The recipe cannot
  see a change that does neither.
- **Units:** amounts are whole numbers (pieces, cents). Convert `NUMERIC` prices
  before you store them here, or change the column types and `schemas.py`.

### Connect and provision

Set `DATABASE_URL` to the application's account:

```bash
export DATABASE_URL='cubrid+pycubrid://shop_app:choose-a-password@localhost:33000/testdb'
```

At startup the app creates only tables that are missing. To create them yourself
beforehand, print the statements, review them and run them as that account:

```bash
python - > schema.sql <<'PY'
from sqlalchemy.schema import CreateIndex, CreateTable
import models
from database import Base, engine

metadata, dialect = Base.metadata, engine.dialect

for table in metadata.sorted_tables:
    for statement in (CreateTable(table), *map(CreateIndex, table.indexes)):
        print(str(statement.compile(dialect=dialect)).strip() + ";")
PY
```

If **another account owns the tables**, give the application's account `SELECT`,
`INSERT` and `UPDATE` on each one and, on CUBRID 11.2 or later, a synonym in its
own schema, for example
`CREATE SYNONYM shop_app.cookbook_saga_orders FOR dba.cookbook_saga_orders;`. Then remove the `create_all` line from `main.py`.
It does not see tables through a synonym, so it would try to create them and
the application would stop with "already exists".

With your own products and accounts in place, leave out `POST /inventory-items`
and `POST /payment-accounts` from the examples above: they only insert sample
rows.

### Check the flow

Start with one product (`SKU-1`, 10 pieces) and one account (`C1`, 5000 cents), as
in the first two examples above.

**An order that works.** Create `O-1` (3 pieces, 1200 cents) and execute it:

| Request | Result |
|---|---|
| `POST /orders` | 201, `"state":"pending"` |
| `POST /orders/O-1/execute` | 200, `"state":"completed"` |

Stock is now 7 available and 3 reserved; the account has 3800 available and 1200
held.

**An order that is undone.** `O-2` asks for more money than the account has:

```bash
curl -X POST "http://127.0.0.1:8000/orders" \
  -H "Content-Type: application/json" \
  -d '{"order_key":"O-2","client_id":"C1","sku":"SKU-1","quantity":2,"total_cents":9000}'
curl -X POST "http://127.0.0.1:8000/orders/O-2/execute"
curl "http://127.0.0.1:8000/orders/O-2/steps"
```

| Request | Result |
|---|---|
| `POST /orders` | 201, `"state":"pending"` |
| `POST /orders/O-2/execute` | 422, `insufficient funds or version conflict` |
| `GET /orders/O-2/steps` | `reserve_inventory` is `compensated`, `charge_payment` is `failed`, `confirm_shipment` is `pending` |

The first step had already reserved 2 pieces. The compensation gave them back, so
stock and account show the same numbers as after `O-1`. Executing `O-2` again
returns the `compensated` order and changes nothing.

### Who guarantees what

- **The database:** one order per `order_key` and one row per step (unique
  indexes), and that a step's effect and its `done` mark are stored together (one
  transaction).
- **The recipe's conditional updates:** stock and balance do not go below zero,
  and two `execute` calls do not run one order at the same time, **unless `recover`
  is called while a run is still active**. Then stock and money can be taken or
  given back twice; see
  [If the first run may still be active](#if-the-first-run-may-still-be-active).
- **You:** the pause between steps is visible. After a crash the stock stays
  reserved until somebody calls `recover` and then `execute`; nothing here calls
  them for you. Make sure that the crashed run has ended before you call
  `recover`. A payment provider or a carrier outside this database needs its own
  idempotency key and its own compensation.
- A `version conflict` ends an order as `compensated` although stock or money may
  be enough, because another order changed the row in that moment. Create a new
  order for a retry.

## Test

```bash
python -m pytest tests/ -v
```

Tests use an in-memory SQLite database by default. Set `CUBRID_TEST_URL` to run
them against a live CUBRID instance. The suite drops and recreates the saga
tables, so `CUBRID_TEST_URL` must name a separate, disposable database, never the
shared lab database the app wrote to (here a throwaway container on port 33005):

```bash
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33005/testdb" python -m pytest tests/ -v
```
