# 11 Inventory Reservation with Expiry

Standalone Flask recipe for inventory reservation with optimistic concurrency and TTL-based expiry.

Run: `python run.py`
Test: `python3 -m pytest tests/ -v`

## Endpoints

- `POST /items` create inventory item
- `GET /items/<sku>` get inventory with available quantity
- `POST /reservations` reserve quantity until `expires_at`
- `GET /reservations/<reservation_key>` get reservation state
- `POST /reservations/<reservation_key>/confirm` convert reserved -> committed
- `POST /reservations/<reservation_key>/cancel` release reserved quantity
- `POST /sweeps/expire` expire stale reservations with per-row savepoints

## Notes

- Reservation uses conditional `UPDATE ... WHERE version = ?` and stock check.
- Quantity updates use SQL expressions (`reserved_qty +/- quantity`, `committed_qty + quantity`).
- Expiry sweep isolates row failures with `db.session.begin_nested()`.

## Adapt it to your own schema

### Data model

| Table | One row per | What the recipe relies on |
|---|---|---|
| `cookbook_inventory_items` | product | unique `sku`; what is free is `on_hand_qty - reserved_qty - committed_qty` |
| `cookbook_stock_reservations` | reservation | unique `reservation_key`, foreign key to the product; `state`, `expires_at` and `version` decide what may still happen |
| `cookbook_expiry_sweeps` | run of the expiry | only a log of the runs |

You probably have the first one. The other two belong to the recipe: keep them as
they are, next to your product table.

### Map your columns

Change `models.py`; `app.py` only uses the Python names. A column can have another
name in the database:

```python
class InventoryItem(db.Model):
    __tablename__ = "stock"
    id = db.Column("stock_no", db.Integer, primary_key=True)
    sku = db.Column("product_code", db.String(64), nullable=False, unique=True)
    on_hand_qty = db.Column("on_hand", db.Integer, nullable=False)
    # keep the other columns: name, reserved_qty, committed_qty, version, created_at, updated_at
```

Point the foreign key of `StockReservation.item_id` at the new name too, here
`"stock.stock_no"`.

- Your table needs `reserved_qty`, `committed_qty` and `version`. Add them as
  `NOT NULL` with 0, 0 and 1 for the rows you have. With a `NULL` quantity no
  reservation succeeds, and a `NULL` version no longer shows that another request
  changed the row.
- The model also reads `name`, `created_at` and `updated_at`. If your table does not
  have them, every request that reads a product fails with 500. Delete the
  `created_at` and `updated_at` lines from the `InventoryItem` model; `app.py` does
  not use them. Without a `name`, also delete it from the model, `_item_view()` and
  `create_item()`.
- `on_hand_qty` never changes in this recipe. When goods leave the warehouse,
  lower `on_hand_qty` and `committed_qty` together, in one `UPDATE` that also
  raises `version`.
- `expires_at` is UTC without a time zone. If your table stores local time, change
  `naive_utc_now()` in `app.py` and `models.py`, or every reservation expires too
  early or too late.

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
from sqlalchemy.engine import make_url

metadata = models.db.metadata
dialect = make_url("cubrid+pycubrid://").get_dialect()()

for table in metadata.sorted_tables:
    for statement in (CreateTable(table), *map(CreateIndex, table.indexes)):
        print(str(statement.compile(dialect=dialect)).strip() + ";")
PY
```

If **another account owns the tables**, give the application's account `SELECT`,
`INSERT` and `UPDATE` on each one and, on CUBRID 11.2 or later, a synonym in its
own schema, for example
`CREATE SYNONYM shop_app.cookbook_inventory_items FOR dba.cookbook_inventory_items;`. Then remove `db.create_all()` and its
`with` line from `create_app()`.
It does not see tables through a synonym, so it would try to create them and
the application would stop with "already exists".

With your own products in place, leave out `POST /items`: it only inserts a sample
row.

### Check the flow

`python run.py` listens on port 5000. Create a product with 5 pieces:

```bash
api() { curl -s -X "$1" "http://127.0.0.1:5000$2" -H 'Content-Type: application/json' ${3:+-d "$3"}; }
api POST /items '{"sku":"SKU-1","name":"Ticket","on_hand_qty":5}'
```

**A reservation that is confirmed:**

```bash
api POST /reservations '{"reservation_key":"R-1","sku":"SKU-1","client_id":"C1","quantity":2,"ttl_seconds":600}'
api POST /reservations/R-1/confirm
```

`R-1` is `active` and then `confirmed`: 2 pieces are committed and 3 are free.

**A reservation that expires:** `R-2` takes the last 3 pieces for one second.

```bash
api POST /reservations '{"reservation_key":"R-2","sku":"SKU-1","client_id":"C2","quantity":3,"ttl_seconds":1}'
api POST /reservations '{"reservation_key":"R-3","sku":"SKU-1","client_id":"C3","quantity":1,"ttl_seconds":600}'
sleep 2
api POST /reservations/R-2/confirm
api GET /items/SKU-1
api POST /sweeps/expire
api GET /items/SKU-1
```

| Request | Result |
|---|---|
| `POST /reservations` for `R-3` | 422, `insufficient stock` |
| `POST /reservations/R-2/confirm` | 422, `reservation expired` |
| `GET /items/SKU-1` | `available_qty` 0: an expired reservation still holds its stock |
| `POST /sweeps/expire` | `expired_count` 1 |
| `GET /items/SKU-1` | `available_qty` 3 |

`R-3` can be created now, and `POST /reservations/R-3/cancel` gives its piece back at
once.

### Who guarantees what

- **The database:** one reservation per `reservation_key` (unique index), and that
  a reservation and the stock it takes are stored together (one transaction).
- **The recipe's conditional updates:** no more than the free stock is reserved,
  and a reservation is confirmed, cancelled or expired only once.
- **You:** nothing calls `/sweeps/expire` by itself. Run it on a schedule; until
  then expired stock stays blocked. The endpoints have no sign-in.
- A 409 `concurrent update conflict` means that another request changed the product
  in that moment. The caller can send the same request again.

## Test

```bash
pip install -r requirements.txt pytest
python -m pytest tests/ -v
```

Tests use a temporary SQLite database by default. Set `CUBRID_TEST_URL` to run
them against a live CUBRID instance. The suite drops this recipe's tables before
and after every test, so `CUBRID_TEST_URL` must name a separate, disposable
database, never the shared lab database where `run.py` wrote its rows. The
example below uses a throwaway container on port 33005:

```bash
docker run -d --name cubrid-recipe-test -p 127.0.0.1:33005:33000 -e CUBRID_DB=testdb cubrid/cubrid:11.2
# wait until the container accepts connections, then:
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33005/testdb" python -m pytest tests/ -v
docker rm -f cubrid-recipe-test
```
