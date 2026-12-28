# FastAPI Recipe: Call the API from n8n

An [n8n](https://n8n.io/) workflow that writes to and reads from CUBRID through the
FastAPI template. It uses built-in nodes only: no community node, no code node and
no second API.

n8n talks to the API, never to the database. The API keeps the SQL, the validation
and the connection.

## What the workflow does

| Step | Request | Expected answer |
| --- | --- | --- |
| Run manually, Settings | none | The values that you can change |
| Check API health | `GET /health` | `{"status": "ok", "database": "connected"}` |
| Create category | `POST /categories` | The new category with its `id` |
| Create item | `POST /items` | The new item with its `id`, `cnt` is `3` |
| Read item back | `GET /items/{id}` | The same item, read from CUBRID |
| List items | `GET /items?skip=0&limit=5` | `statusCode` 200 and at most five items in `body` |
| Create the same item again | `POST /items` | **Fails on purpose:** `statusCode` 409, because item names are unique |
| Delete item, Delete category | `DELETE ...` | `statusCode` 204 for each |

## Files

- `cubrid-items.workflow.json`: the workflow, exported as inactive

## Setup

You need Docker. Start the template first:

```bash
cd templates/api-service-fastapi   # from the repository root
cp .env.example .env
docker compose up --build -d --wait
```

Then start n8n in a second terminal, in the same folder. It joins the template's
Compose network, so it can reach the API as `http://api:8000`:

```bash
docker run --rm --name cubrid-n8n \
  --network api-service-fastapi_default \
  -p 127.0.0.1:5678:5678 \
  -v cubrid_n8n_data:/home/node/.n8n \
  -v "$PWD/recipes/13-n8n-workflow:/recipe:ro" \
  n8nio/n8n:3.7.6
```

n8n keeps its own data (workflows, its local user) in the `cubrid_n8n_data` volume.
It does not use CUBRID for that. If n8n stops with `address '::' is not available`,
your Docker has no IPv6: add `-e N8N_LISTEN_ADDRESS=0.0.0.0` before the image name.

## Run

**In the editor**

1. Open `http://localhost:5678` and create the local n8n user that it asks for.
2. Create a workflow, open its menu and choose **Import from File**.
3. Pick `cubrid-items.workflow.json` and run the workflow.
4. Open a node to see its answer.

**From the command line**

Stop the n8n container first (Ctrl+C). The commands below start another container on
the same `cubrid_n8n_data` volume, and two n8n processes should not share one database
file.

```bash
n8n() {
  docker run --rm --network api-service-fastapi_default \
    -v cubrid_n8n_data:/home/node/.n8n \
    -v "$PWD/recipes/13-n8n-workflow:/recipe:ro" \
    n8nio/n8n:3.7.6 "$@"
}
n8n import:workflow --input=/recipe/cubrid-items.workflow.json
n8n execute --id=cookbookCubridApi
```

The second command prints the answer of every node and ends with exit code 0.

## Run it again

Each run creates one category and one item, and deletes both at the end. So you can
run it as often as you like, and the sample data stays the same. Only the `id`
values grow.

To keep the rows, disable the two delete nodes. The next run then stops at
**Create category** with a 409 until you change the names in **Settings** or delete
the rows.

## When it fails

| What you see | Cause and fix |
| --- | --- |
| Check API health: `getaddrinfo ENOTFOUND api` | The API is stopped, or n8n is not on its network. Check `docker compose ps` and `--network` |
| Check API health: status 503 | The API runs, but CUBRID does not answer. See `docker compose logs cubrid` |
| Create category: `409 Resource conflicts with existing data` | An earlier run stopped before it deleted its rows. Delete them as shown below |

A failed request stops the workflow, so nothing after it runs. The step that fails on
purpose is the exception: its **Never Error** option is on.

To remove rows that a stopped run left, find the category and delete it. Its items go
with it:

```bash
curl -sS "http://localhost:8000/categories?limit=100"
curl -sS -X DELETE http://localhost:8000/categories/ID   # the id of n8n-demo-category
```

## Use another address

Change `baseUrl` in the **Settings** node. Inside a container, `localhost` is the
container itself, not your computer.

| Where n8n runs | `baseUrl` |
| --- | --- |
| In a container on the template's network, as above | `http://api:8000` |
| Directly on your computer | `http://localhost:8000` |
| On another machine | An HTTPS address with sign-in that you put in front of the API |

The template API has no sign-in, and the lab `dba` account has no password. Do not
publish port 8000 or the CUBRID broker (33000) to other machines so that a remote n8n
can reach them. Put a reverse proxy with HTTPS and authentication in front of the API,
allow only the n8n machine, and keep the secret in an n8n credential, not in the
workflow file.

## Clean up

```bash
docker volume rm cubrid_n8n_data   # n8n's own data
docker compose down                # keeps the CUBRID data; add -v to delete it
```

## What was tested

On 2026-12-28 with n8n 3.7.6, CUBRID 11.2, FastAPI 0.169.1, SQLAlchemy 2.1.10,
sqlalchemy-cubrid 1.12.5 and pycubrid 1.18.0, on Linux with the command line above:
several full runs in a row, a run with a leftover category (409) and a run with the
API stopped. Importing and running in the editor was not tested.

n8n is not part of the template's Compose file or of `make verify`. `make test` checks
the workflow file offline (`tests/test_n8n_workflow.py`): its nodes, its links, the
API routes it calls and that it holds no credentials. That is not a live run.

## References

- [HTTP Request node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)
