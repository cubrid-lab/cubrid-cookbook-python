# 03 Inventory Ledger

Warehouse, stock adjustments, transfer ledger with optimistic locking.

Run: `python run.py`

## Test

```bash
pip install -r requirements.txt pytest httpx
python3 -m pytest tests/ -v
```

The tests run only against CUBRID. Set `CUBRID_TEST_URL` to a live instance; without
it they are skipped:

```bash
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33000/testdb" python3 -m pytest tests/ -v
```
