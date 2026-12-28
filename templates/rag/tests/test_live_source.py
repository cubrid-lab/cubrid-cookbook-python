"""An existing CUBRID table as the document source, with stand-ins for Qdrant and Ollama.

Runs only against a disposable CUBRID database (``CUBRID_TEST_URL``) that does not hold this
example's tables. It covers the database boundary, not the quality of real embeddings.
"""

from __future__ import annotations

import os
import secrets
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ingest  # noqa: E402
import pipeline  # noqa: E402

LIVE_URL = os.getenv("CUBRID_TEST_URL")
SOURCE = "cookbook_rag_own_pages"
VIEW = "cookbook_rag_own_documents"
READER = "cookbook_rag_reader"
WORDS = ("badge", "hours", "parking")

pytestmark = pytest.mark.skipif(not LIVE_URL, reason="needs CUBRID (set CUBRID_TEST_URL)")


class WordOllama:
    """Counts three words, so that similar text gets a similar vector."""

    def __init__(self) -> None:
        self.prompt = ""

    def embed(self, content: str) -> list[float]:
        return [float(content.lower().count(word)) for word in WORDS]

    def generate(self, prompt: str) -> str:
        self.prompt = prompt
        return "See [1]."


class MemoryQdrant:
    def __init__(self) -> None:
        self.points: dict[str, dict] = {}

    def ensure_collection(self, dimensions: int) -> None:
        assert dimensions == len(WORDS)

    def replace_document(self, doc_id: str, points: list[dict]) -> None:
        self.points = {k: p for k, p in self.points.items() if p["payload"]["doc_id"] != doc_id}
        self.points.update({point["id"]: point for point in points})

    def search(self, vector: list[float], limit: int) -> list[dict]:
        def score(point: dict) -> float:
            return sum(a * b for a, b in zip(vector, point["vector"], strict=True))

        ranked = sorted(self.points.values(), key=score, reverse=True)
        return [point for point in ranked if score(point) > 0][:limit]


def run(sql: str, *values: object) -> list[tuple]:
    """Run one statement as the owner on a connection of its own."""
    with closing(pipeline.connect_cubrid()) as conn:
        cur = conn.cursor()
        cur.execute(sql, list(values))
        rows = cur.fetchall() if cur.description else []
        conn.commit()
        return rows


@pytest.fixture()
def own_table(monkeypatch: pytest.MonkeyPatch):
    url = urlsplit(LIVE_URL)
    assert url.scheme == "cubrid+pycubrid", "CUBRID_TEST_URL must be a cubrid+pycubrid:// URL"
    monkeypatch.setenv("CUBRID_HOST", url.hostname)
    monkeypatch.setenv("CUBRID_PORT", str(url.port or 33000))
    monkeypatch.setenv("CUBRID_DATABASE", url.path.lstrip("/"))
    monkeypatch.setenv("CUBRID_USER", unquote(url.username or "dba"))
    monkeypatch.setenv("CUBRID_PASSWORD", unquote(url.password or ""))

    names = (pipeline.CHUNK_TABLE, pipeline.DOC_TABLE, SOURCE, VIEW)
    marks = ", ".join("?" * len(names))
    taken = run(f"SELECT class_name FROM db_class WHERE class_name IN ({marks})", *names)
    assert not taken, f"use a disposable database; these exist already: {taken}"

    password = secrets.token_hex(8)
    try:
        run(
            f"CREATE TABLE {SOURCE} (page_no INT PRIMARY KEY, heading VARCHAR(200), body CLOB, "
            "page_url VARCHAR(300))"
        )
        for page in (
            (1, "Opening hours", "The desk keeps office hours from 09:00.", "handbook/hours"),
            (2, "Lost badge", "Report a lost badge on the same day.", "handbook/badge"),
        ):
            run(f"INSERT INTO {SOURCE} VALUES (?, ?, CHAR_TO_CLOB(?), ?)", *page)
        run(
            f"CREATE VIEW {VIEW} AS SELECT page_no, heading, CLOB_TO_CHAR(body) AS body, page_url "
            f"FROM {SOURCE}"
        )
        run(f"CREATE USER {READER} PASSWORD '{password}'")
        run(f"GRANT SELECT ON {VIEW} TO {READER}")
        owner = run("SELECT owner_name FROM db_class WHERE class_name = ?", VIEW)[0][0].lower()
        version = run("SELECT VERSION()")[0][0]
        qualified = tuple(map(int, version.split(".")[:2])) >= (11, 2)
        for name, value in {
            "RAG_SOURCE_TABLE": f"{owner}.{VIEW}" if qualified else VIEW,
            "RAG_ID_COLUMN": "page_no",
            "RAG_TITLE_COLUMN": "heading",
            "RAG_TEXT_COLUMN": "body",
            "RAG_SOURCE_COLUMN": "page_url",
            "RAG_SOURCE_USER": READER,
            "RAG_SOURCE_PASSWORD": password,
        }.items():
            monkeypatch.setenv(name, value)
        yield
    finally:
        run(f"DROP VIEW IF EXISTS {VIEW}")
        for table in names[:3]:
            run(f"DROP TABLE IF EXISTS {table}")
        if run("SELECT name FROM db_user WHERE name = ?", READER.upper()):
            run(f"DROP USER {READER}")


def test_answer_cites_the_chunk_that_cubrid_holds(
    own_table: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    ollama, qdrant = WordOllama(), MemoryQdrant()
    monkeypatch.setattr(ingest, "Ollama", lambda: ollama)
    monkeypatch.setattr(ingest, "Qdrant", lambda: qdrant)
    ingest.main()

    def ask() -> dict:
        return pipeline.answer_question("Who takes a lost badge?", qdrant=qdrant, ollama=ollama)

    def stored(chunk: str) -> tuple:
        return run(
            f"SELECT d.title, d.source_ref, c.text_content FROM {pipeline.CHUNK_TABLE} c, "
            f"{pipeline.DOC_TABLE} d WHERE d.doc_id = c.doc_id AND c.chunk_id = ?",
            chunk,
        )[0]

    (source,) = ask()["sources"]
    row = stored(source["chunk_id"])
    assert (source["title"], source["source_ref"]) == row[:2] == ("Lost badge", "handbook/badge")
    assert row[2] == "Report a lost badge on the same day."
    assert f"[1] {row[2]}" in ollama.prompt

    # A corrected row keeps its document: same chunk ID, new title and text, no duplicate.
    run(
        f"UPDATE {SOURCE} SET heading = 'Badge lost', body = CHAR_TO_CLOB('Tell security about a "
        "lost badge.') WHERE page_no = 2"
    )
    ingest.main()
    (again,) = ask()["sources"]
    assert again["chunk_id"] == source["chunk_id"]
    assert stored(again["chunk_id"])[::2] == ("Badge lost", "Tell security about a lost badge.")
    assert run(f"SELECT COUNT(*) FROM {pipeline.DOC_TABLE}") == [(2,)]


def test_reader_account_sees_the_view_only(own_table: None) -> None:
    view = os.environ["RAG_SOURCE_TABLE"]
    with closing(
        pipeline.connect_cubrid(os.environ["RAG_SOURCE_USER"], os.environ["RAG_SOURCE_PASSWORD"])
    ) as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {view}")
        assert cur.fetchone() == (2,)
        with pytest.raises(Exception, match="SELECT is not authorized"):
            cur.execute(f"SELECT * FROM {view.replace(VIEW, SOURCE)}")
