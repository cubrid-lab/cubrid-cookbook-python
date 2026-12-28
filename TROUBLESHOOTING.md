# First-run problems

Errors that stop a new reader before the first query works, with the cause and
the fix. For SQL that CUBRID itself handles differently, see the
[known issues](KNOWN_ISSUES.md) and the [quirks and pitfalls](pitfalls/README.md).

The commands are for the lab in the repository root, which the
[beginner tutorial](quickstart/first-cubrid/README.md) and
[Getting Started](GETTING_STARTED.md) use. The FastAPI and SQLAlchemy
quickstarts have a lab of their own and no `scripts` folder. For them, run the
`docker compose` commands in the quickstart's folder, with one change: where this
page starts the lab or runs `python scripts/wait_for_cubrid.py`, run this instead:

```bash
docker compose up -d --wait cubrid
```

It starts the database if it is not running, and returns without an error when
the database answers. The quickstart's own page lists more fixes for its lab.

Most problems show up in one of these two checks. Run them from the
repository folder:

```bash
docker compose ps                     # is the lab running, and on which port?
python scripts/wait_for_cubrid.py     # does the database answer?
```

If the readiness check ends with `CUBRID is ready: the in-container csql query passed.`,
the database is fine and the problem is in your Python environment or the
connection settings.

## Docker does not start the lab

**You see** `docker: command not found`, `docker compose version` fails, or a
command stops with `failed to connect to the docker API` (older versions:
`Cannot connect to the Docker daemon`).

**Cause:** Docker or Compose v2 is not installed, or the Docker daemon is not
running.

**Fix:** install [Docker](https://docs.docker.com/get-docker/) with Compose v2
and start it. `docker compose version` must print a version. It does so without a
running daemon too, so also run `docker info`: it must end without an error.

## Port 33000 is already in use

**You see** `Bind for 127.0.0.1:33000 failed: port is already allocated` from
`docker compose up`.

**Cause:** another program holds the port, often a lab from another folder of
this repository.

**Fix:** find it with `docker ps --filter publish=33000`. If it is one of this
repository's labs, run `docker compose stop` in its folder. Otherwise stop the
program you started yourself. Do not delete containers or volumes you did not
create. The failed start leaves a container behind, so run `docker compose down`
in this folder before you try again. That keeps the data; do not add `-v`.

## The database never becomes ready

**You see** `CUBRID readiness failed within ...`, or `docker compose ps` stays
at `health: starting` or shows `unhealthy`.

**Cause:** the first start creates the database, which can take a minute. If it
takes longer, the container log says why.

**Fix:** wait a minute and run `python scripts/wait_for_cubrid.py` again. If it
still fails, read `docker compose logs cubrid`. For `-353` in the log, see
[the next section](#database-does-not-open-after-a-compose-change). `health: starting` for up to
30 seconds after the database answers is normal.

## Database does not open after a Compose change

**You see** `-353 Failed to connect to database server` after you updated the
repository or changed a Compose file.

**Cause:** CUBRID recorded the host name of the old container next to the
database, and the new container has another one. **Your data is still there.**

**Fix:** follow
[A lab created before the October 2026 lab changes](GETTING_STARTED.md#a-lab-created-before-the-october-2026-lab-changes).
For a quickstart's lab, follow the `-353` entry on the quickstart's page instead.
Do not run `make docker-clean` or `docker compose down -v`: both delete the data.

## Apple Silicon

**You see** a warning that the image's platform `linux/amd64` does not match the
host, or a slow first start on an Apple Silicon Mac.

**Cause:** the CUBRID image is published for x86_64 only, so Docker runs it
under emulation.

**Fix:** the warning itself is harmless. Give the first start more time before
you treat it as failed. This repository checks its pages on Linux x86_64 only,
so if the container stops on your Mac,
[report it](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new/choose)
with the output of `docker compose logs cubrid`.

## Python does not find a package

**You see** `ModuleNotFoundError`, or
`sqlalchemy.exc.NoSuchModuleError: Can't load plugin: sqlalchemy.dialects:cubrid.pycubrid`.

**Cause:** the virtual environment is not active in this terminal, or the
example's packages are not installed in it. The second message means that
`sqlalchemy-cubrid` is missing.

**Fix:** activate the environment and install the requirements of the example
you are running, for example:

```bash
source .venv/bin/activate
python -m pip install -r quickstart/first-cubrid/requirements.txt
```

For an example that uses SQLAlchemy, install its own `requirements.txt` or
`pip install 'sqlalchemy-cubrid[pycubrid]'`.

If `pip` stops with `externally-managed-environment`, it is running outside the
virtual environment: create one first, as in
[Before you start](GETTING_STARTED.md#before-you-start).

## Failed to connect to CUBRID broker

**You see** `pycubrid.exceptions.OperationalError: failed to connect to CUBRID broker`.

**Cause:** nothing answers on the host and port in the script. The lab is not
running, not ready yet or published on another port.

**Fix:** start it and wait for it:

```bash
docker compose up -d
python scripts/wait_for_cubrid.py
```

If you started the lab with a version of your own, start it with the same one,
for example `CUBRID_VERSION=11.4 docker compose up -d`. Without the variable,
Compose starts CUBRID 11.2 with its own database. The examples connect to
`localhost:33000`; if you moved the lab with `CUBRID_TEST_PORT`, they do not find it.

## Failed to connect to database server

**You see** `pycubrid.exceptions.DatabaseError: Failed to connect to database server, 'testdb', on the following host(s): ... (errno=-677, ...)`.

**Cause:** the CUBRID broker answers, but the database `testdb` does not. The
broker starts before the database, so this is normal for a short time after the
lab starts or restarts. If it stays, the database did not open, or another CUBRID
server without a `testdb` answers on port 33000.

**Fix:** wait for the readiness check first, then run your script again:

```bash
python scripts/wait_for_cubrid.py
```

If the check fails, see
[The database never becomes ready](#the-database-never-becomes-ready). If it
passes and the error stays, your script probably reaches another server: see
[Port 33000 is already in use](#port-33000-is-already-in-use).

## The login is refused

**You see** `User "..." is invalid. (errno=-165, ...)` or
`Incorrect or missing password. (errno=-171, ...)`.

**Cause:** another CUBRID server answers on port 33000. The examples expect the
lab's settings: database `testdb`, user `dba`, empty password.

**Fix:** stop the other server as in
[Port 33000 is already in use](#port-33000-is-already-in-use) and start the lab.
Never give a shared or remote server the lab's settings.

## Still stuck?

[Ask a question](https://github.com/cubrid-lab/cubrid-cookbook-python/discussions)
with the command you ran, its full output and the output of
`docker compose ps`. Remove passwords and private host names first.
