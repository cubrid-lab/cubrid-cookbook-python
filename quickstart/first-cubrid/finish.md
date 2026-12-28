# Lesson 5: Finish safely

Remove the tutorial's table, recover from an interrupted or repeated run, and
stop the lab without deleting more than you mean to. This is lesson 5 of
[your first CUBRID database from Python](README.md).

> Korean: [안전하게 마치기](../../docs/ko/first-cubrid-finish.md)

## Before you start

- You can run this lesson at any time after [lesson 3](save-a-row.md), also
  when a lesson stopped half way;
- you are in the `cubrid-cookbook-python` folder with the virtual environment
  active. In a new terminal, run `cd cubrid-cookbook-python` and
  `source .venv/bin/activate` again.

## Optional practice

This short practice is optional. It needs the two rows from [lesson 3](save-a-row.md);
if the table is missing, run lesson 3 first. The code commits nothing, so the
cleanup below still removes the table.

Run this from `cubrid-cookbook-python` with the virtual environment active:

```bash
python - <<'PY'
import pycubrid

settings = {"host": "localhost", "port": 33000, "database": "testdb", "user": "dba", "password": ""}

first = pycubrid.connect(**settings)
try:
    cursor = first.cursor()
    cursor.execute(
        "SELECT comment FROM db_class WHERE class_name = ? AND owner_name = CURRENT_USER",
        ("cookbook_first_cubrid_notes",),
    )
    row = cursor.fetchone()
    if row is None:
        raise SystemExit("cookbook_first_cubrid_notes is missing: run lesson 3 first. Nothing was changed.")
    if row[0] != "created by the cubrid-cookbook first-cubrid tutorial":
        raise SystemExit(
            "cookbook_first_cubrid_notes was not created by this tutorial. Nothing was changed. "
            "Use a separate, disposable database for the tutorial."
        )
    cursor.execute(
        "SELECT note FROM cookbook_first_cubrid_notes WHERE note = ?",
        ("My first row",),
    )
    print("Parameterized read:", cursor.fetchall())
    cursor.execute(
        "INSERT INTO cookbook_first_cubrid_notes (note) VALUES (?)",
        ("Practice row",),
    )
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("Before rollback, this connection sees rows:", cursor.fetchone()[0])
    first.rollback()
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("After rollback, this connection sees rows:", cursor.fetchone()[0])
finally:
    first.close()

second = pycubrid.connect(**settings)
try:
    cursor = second.cursor()
    cursor.execute("SELECT COUNT(*) FROM cookbook_first_cubrid_notes")
    print("Second connection sees rows:", cursor.fetchone()[0])
finally:
    second.close()
PY
```

**Checkpoint.** Expected output:

```text
Parameterized read: [('My first row',)]
Before rollback, this connection sees rows: 3
After rollback, this connection sees rows: 2
Second connection sees rows: 2
```

The `?` placeholder keeps `My first row` a value, not SQL. `rollback()` discards
the uncommitted practice row: the count drops from 3 to 2 on the same connection,
and the second connection confirms only the two committed rows remain. For the same steps as full lessons, see
[lesson 3](save-a-row.md) and [lesson 4](rollback.md).

The practice checks the comment of your own table first (`owner_name = CURRENT_USER`:
on CUBRID 11.4 a DBA also sees other users' tables of the same name), the same
guard `03_rollback.py` and `04_cleanup.py` use, so it is safe to run after an
interrupted lesson. If the table is missing, nothing is read or written and you see:

```text
cookbook_first_cubrid_notes is missing: run lesson 3 first. Nothing was changed.
```

If a table with that name exists but this tutorial did not create it, running
lesson 3 again cannot help, because lesson 3 refuses to touch that table too.
Nothing is read or written and you see:

```text
cookbook_first_cubrid_notes was not created by this tutorial. Nothing was changed. Use a separate, disposable database for the tutorial.
```

Optional feedback: if this practice or a lesson was unclear, use the
[Improvement Idea form](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new?template=improvement_idea.yml);
no survey, telemetry or screenshot is required.

## Clean up the tutorial's table

[`04_cleanup.py`](04_cleanup.py) drops `cookbook_first_cubrid_notes` only if
this tutorial created it, so it is safe to run at any time, as often as you
like.

```bash
python quickstart/first-cubrid/04_cleanup.py
```

**Checkpoint.** Expected output:

```text
Dropped cookbook_first_cubrid_notes.
```

Run it again and it prints `Nothing to clean up: cookbook_first_cubrid_notes does not exist.`
If a table of that name exists but this tutorial did not create it, the script
prints `cookbook_first_cubrid_notes was not created by this tutorial; it was left unchanged.`
and drops nothing.

## Run the tutorial again

After the cleanup, start again at [lesson 2](first-query.md). The database
keeps running between runs.

## If a lesson was interrupted

If you pressed Ctrl-C, or the terminal closed:

- Interrupted before its commit, a lesson saved nothing; run it again.
- If lesson 3 prints `cookbook_first_cubrid_notes is left over from an earlier run.`, run
  `04_cleanup.py`, then lesson 3 again.
- If it prints `A table named cookbook_first_cubrid_notes already exists and was not
  created by this tutorial.`, that table belongs to someone else; the tutorial
  changes nothing and will not drop it. Use a separate, disposable database for
  the tutorial.
- If the database itself stopped, run `docker compose up -d` and
  `python scripts/wait_for_cubrid.py` again. If it does not come back, see
  [first-run problems](../../TROUBLESHOOTING.md).

## Stop the lab

Choose how much to remove; run these from `cubrid-cookbook-python`:

| Command | The container | Your data |
|---------|---------------|-----------|
| `docker compose stop` | stopped; `docker compose start` resumes it | kept |
| `docker compose down` | removed | kept in the lab's Docker volumes; the next `docker compose up -d` brings it back |
| `docker compose down -v` | removed | **deleted**, including `testdb` itself |

`docker compose down -v` deletes only this lab's volumes, the ones
`docker-compose.yml` names. It does not touch other containers or volumes. To
leave the Python environment, run `deactivate`.

If you started this lab with a version of your own, for example
`CUBRID_VERSION=11.4 docker compose up -d`, use the same command to start it
again. Without the variable, Compose starts CUBRID 11.2 with its own database.

## What next?

- **More SQL with pycubrid**: the [pycubrid fundamentals](../../fundamentals/pycubrid/README.md)
  go on to CRUD, prepared statements, errors, LOBs and more, on the same lab.
- **Python objects instead of SQL text**: the [SQLAlchemy quickstart](../5min-sqlalchemy/README.md).
- **A small web API**: the [FastAPI quickstart](../5min-fastapi/README.md).

For how connections, the broker and transactions work in more depth, see the
[pycubrid documentation](https://github.com/cubrid-lab/pycubrid#readme).
