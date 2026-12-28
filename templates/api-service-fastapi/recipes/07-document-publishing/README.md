# 07 Document Publishing

Standalone FastAPI recipe extracted from the monolith.

## Run

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Test

```bash
pip install pytest pytest-asyncio httpx
python -m pytest tests/ -v
```

The tests run only against CUBRID. Set `CUBRID_TEST_URL` to a live instance; without
it they are skipped:

```bash
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33000/testdb" python -m pytest tests/ -v
```
