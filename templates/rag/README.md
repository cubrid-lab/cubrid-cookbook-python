# Local RAG example: CUBRID, Qdrant and Ollama

This is a **runnable, local-only demonstration**, not a deployment or compliance
reference for a government information system. It uses three **fictional**
public-service documents; no government records or personal data are included.

Unlike [the RAG metadata recipe](../ai-agent/03_rag_metadata.py), which simulates
vector references and LLM output, this example calls a real local embedding
model, writes vectors to Qdrant, retrieves matching chunks from **CUBRID**, and
asks a local LLM to answer with numbered citations.

## Architecture

1. `ingest.py` reads `data/sample_documents.json` and splits each document.
2. The local Ollama embedding model creates a vector for each chunk.
3. CUBRID stores the canonical document text, chunk text and source reference.
4. Qdrant stores only embeddings and stable CUBRID identifiers.
5. `POST /ask` embeds the question, searches Qdrant, resolves the identifiers
   through parameterized CUBRID queries, and prompts Ollama with the retrieved
   source text. The response includes explicit source references.

The Qdrant collection and CUBRID tables use distinct `cookbook_rag_demo_*`
names, so they do not overwrite the existing `ai-agent` template's data.

## Requirements

- Python 3.11+ and Docker Compose; enough memory/disk for local Ollama models.
- Docker images: CUBRID 11.4, Qdrant 1.15.5 and Ollama 0.12.3.
- No OpenAI API key, cloud AI service, LangChain or external embedding API.
- Internet access **once** to download container images, Python dependencies
  and the two Ollama model weights. Subsequent runs can be offline when cached.

## Run

This stack publishes its CUBRID on `127.0.0.1:33000`, the same port as the
repository root lab, so the two cannot run at once. If the root lab is running,
stop it first from the repository root with `make docker-down` (the data is
kept). Restart it later with the same command you started it with, including
any `CUBRID_VERSION` (for example `CUBRID_VERSION=11.4 make docker-up`): plain
`make docker-up` starts the default 11.2 image, which does not open an 11.4
lab's data.

From the repository root:

```bash
cd templates/rag
docker compose up -d --wait
docker compose exec ollama ollama pull nomic-embed-text
docker compose exec ollama ollama pull qwen2.5:0.5b
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ingest.py
uvicorn app:app --host 127.0.0.1 --port 8000
```

`--wait` returns once CUBRID answers its health check. The first start creates
the `testdb` database and can take a few minutes; later starts are faster.
On Windows, activate the virtual environment with the command for your shell.
In a second terminal, send a question:

```bash
curl -sS http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How can an Example City resident request a document?"}'
```

The API returns an `answer` and `sources` (title, fictional `sample://`
reference, CUBRID chunk identifier and citation number). The LLM's wording may
vary. `GET /health` reports process health only; it does not check DB, Qdrant
or Ollama readiness.

`docker compose down` stops containers but retains data; `docker compose
down -v` **deletes all example database, vectors and model volumes**.

## Use your own document table

`ingest.py` can read an existing table or view with one document per row. It
needs four columns: an ID, a title, the text and a source reference that the
answers cite. The pipeline still writes only its own `cookbook_rag_demo_*`
tables.

Index only documents that **everyone who can reach the API may read**. The
example has no user accounts and no document permissions; see
[Security and production gaps](#security-and-production-gaps).

The table must be in the **same database** as the pipeline's own tables, because
`ingest.py` uses one server and database for both. These variables select it, and
the account that creates and writes the `cookbook_rag_demo_*` tables:

| Variable | Default (the example's own container) |
|---|---|
| `CUBRID_HOST`, `CUBRID_PORT` | `127.0.0.1`, `33000` |
| `CUBRID_DATABASE` | `testdb` |
| `CUBRID_USER`, `CUBRID_PASSWORD` | `dba`, empty |

For any other database, set all five, and do not use `dba`: an account made with
`CREATE USER` can create the pipeline's tables as its own. The pipeline stores a
copy of the document text there. Start `uvicorn` with the same five values.

Try the mapping on a disposable database first. As `dba`:

```sql
CREATE TABLE handbook_pages (
    page_no INT PRIMARY KEY,
    heading VARCHAR(200),
    body STRING,
    page_url VARCHAR(300)
);
INSERT INTO handbook_pages VALUES
    (1, 'Opening hours', 'The help desk is open from 09:00 to 17:00 on weekdays.', 'handbook/hours'),
    (2, 'Lost badge', 'Report a lost badge to the front desk on the same day.', 'handbook/badge');
CREATE USER rag_reader PASSWORD 'choose-a-password';
GRANT SELECT ON handbook_pages TO rag_reader;
```

Name the table, its columns and the reader account, then ingest:

```bash
export RAG_SOURCE_TABLE=dba.handbook_pages
export RAG_ID_COLUMN=page_no
export RAG_TITLE_COLUMN=heading
export RAG_TEXT_COLUMN=body
export RAG_SOURCE_COLUMN=page_url
export RAG_SOURCE_USER=rag_reader
export RAG_SOURCE_PASSWORD=choose-a-password
export RAG_CORPUS_NOTE='The passages come from the staff handbook.'
python ingest.py
```

Start `uvicorn` with the same `RAG_CORPUS_NOTE`; it replaces the sentence that
tells the model that the documents are fictional.

- **IDs:** the table name, in upper or lower case, and the ID column identify a
  document. If a row's title, text or source changes, the next `ingest.py` replaces
  that document. If you change `RAG_SOURCE_TABLE` to another name, also to
  `handbook_pages` without the owner, every document is added again: start over
  first.
- **Text in a `CLOB`, or in several columns:** map a view, for example
  `CREATE VIEW handbook_docs AS SELECT page_no, heading, CLOB_TO_CHAR(body_clob) AS body, page_url FROM ...`,
  and grant `SELECT` on the view.
- **Values:** every column needs a value; an empty title, text or source stops the
  ingest. A title can have up to 200 characters and a source reference up to 300.
  On CUBRID 11 a longer one stops the ingest too, and the documents before it are
  already stored. Shorten long values in a view, for example with
  `SUBSTR(heading, 1, 200) AS heading`.
- **Refresh:** run `ingest.py` again after a change. It reads the whole table each
  time and does not remove documents whose rows are gone.
- **Start over:** the sample documents and yours share the same index. To remove
  everything that the pipeline wrote and leave your table alone, drop its two
  tables as the `CUBRID_USER` account, and the vector collection, then ingest again:

  ```sql
  DROP TABLE cookbook_rag_demo_chunks;
  DROP TABLE cookbook_rag_demo_documents;
  ```

  ```bash
  curl -X DELETE http://127.0.0.1:6333/collections/cookbook_rag_demo_vectors
  ```

## Validation

Run offline, deterministic tests (no Docker, DB or models). pytest is a test
tool, not a runtime dependency, so install it into the same virtual environment
first. From `templates/rag`:

```bash
pip install pytest
python -m pytest tests/test_offline.py -q
```

`tests/test_live_source.py` checks the CUBRID side of the table mapping: it reads
documents through a `SELECT`-only account, stores them, and compares the cited
chunk with an independent query. Fixed stand-ins replace Qdrant and Ollama. It
needs a disposable database without this example's tables, is skipped without
one, and is not part of CI:

```bash
CUBRID_TEST_URL="cubrid+pycubrid://dba@localhost:33005/testdb" python -m pytest tests/test_live_source.py -q
```

For the full end-to-end example, execute the Run commands and inspect a real
answer and its CUBRID-backed citations. This example does **not** claim CI
verification against both CUBRID 11.2/11.4; the compose stack pins 11.4 and the
AI services are not started in the repository's normal CI.

Re-running `ingest.py` replaces only sample rows with the same stable source
IDs and replaces their Qdrant vectors. A CUBRID commit and a Qdrant update are
**not atomic**: if synchronization fails, stop queries and rerun ingestion.
If you remove a document from the sample JSON, its old rows are not
automatically deleted; manual cleanup or a real synchronization job is needed.

## Security and production gaps

The compose ports are bound to **127.0.0.1**. The stock lab uses an unprotected
`dba` account **only for local disposable sample data**. Do not expose these
ports, or index anything but documents that every user of the API may read.
Before any production adaptation, implement separate least-privilege ingest
and read-only query accounts, document-level authorization **before** retrieval,
data classification and redaction, embedding/LLM data-handling review, rate
limits, timeouts, audit logs and security testing. User identity, tenancy and
document authorization are **not implemented** here. Prompt instructions are
not a security boundary, and the model can give incorrect or unsupported
answers. Citations are source identifiers, not verification that every sentence
of generated text is true.

The example intentionally omits live migration, change-data-capture, deletion
reconciliation, retry queues, and cross-system transactional guarantees.
For CUBRID production support, use the official support channels rather than
treating this demo as an operator or disaster-recovery solution.
