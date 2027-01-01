# Verification guide

> Moved from the root [AGENTS.md](../../../AGENTS.md) to keep that file short. Scope: a separate CUBRID server for checks.
> The root file still applies. Where a rule below says "this file", it means AGENTS.md and its guides.

## A separate server for checking

Use this for another CUBRID version or a clean database, so that the person's database is not touched. Never open existing data with another CUBRID version. `make try` works only on port 33000, so this uses `make docker-up`.

Choose a random number for this check and write it instead of `NNNN` in every command below, so that two checks at the same time never share a server. Docker Compose rejects the name if you leave `NNNN` in it. If port 33114 is taken, use another free port everywhere.

Then check that the name is free. Both commands must print nothing; otherwise choose another number.

```bash
docker ps -aq --filter label=com.docker.compose.project=cubrid-cookbook-python-verify-NNNN
docker volume ls -q --filter label=com.docker.compose.project=cubrid-cookbook-python-verify-NNNN
```

Start it, and repeat the settings on every command:

```bash
make docker-up COMPOSE_PROJECT_NAME=cubrid-cookbook-python-verify-NNNN CUBRID_TEST_PORT=33114 CUBRID_VERSION=11.4
make csql COMPOSE_PROJECT_NAME=cubrid-cookbook-python-verify-NNNN CUBRID_TEST_PORT=33114 CUBRID_VERSION=11.4 SQL="SELECT VERSION()"
```

Many recipes always connect to `localhost:33000`, which is the person's database, and some drop tables. Before you run one, read its connection settings and change a temporary copy to `127.0.0.1:33114`. If you cannot do that, do not run it, and report "not verified".

When all checks are done, remove the server that you started, and only that one. This deletes its data:

```bash
docker compose -p cubrid-cookbook-python-verify-NNNN down -v
```
