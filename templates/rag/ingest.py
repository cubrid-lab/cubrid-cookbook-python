"""Load documents into CUBRID and Qdrant.

By default that is the fictional sample corpus. With ``RAG_SOURCE_TABLE`` set, the documents
come from that table or view instead, read through a connection of its own.
"""

from __future__ import annotations

import json
import os
from contextlib import closing
from pathlib import Path

from pipeline import (
    Ollama,
    Qdrant,
    SourceTable,
    connect_cubrid,
    ensure_tables,
    ingest_document,
    read_source_documents,
)

SAMPLE_FILE = Path(__file__).resolve().parent / "data" / "sample_documents.json"


def load_documents() -> list[dict]:
    table = os.getenv("RAG_SOURCE_TABLE")
    if not table:
        return json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    source = SourceTable(
        table=table,
        id_column=os.getenv("RAG_ID_COLUMN", "id"),
        title_column=os.getenv("RAG_TITLE_COLUMN", "title"),
        text_column=os.getenv("RAG_TEXT_COLUMN", "content"),
        source_column=os.getenv("RAG_SOURCE_COLUMN", "source_ref"),
    )
    # A SELECT-only account is enough here; the pipeline's own tables use the other one.
    with closing(
        connect_cubrid(
            user=os.environ["RAG_SOURCE_USER"], password=os.environ["RAG_SOURCE_PASSWORD"]
        )
    ) as conn:
        return read_source_documents(conn, source)


def main() -> None:
    documents = load_documents()
    ollama = Ollama()
    qdrant = Qdrant()
    with closing(connect_cubrid()) as conn:
        ensure_tables(conn)
        for document in documents:
            count = ingest_document(conn, qdrant, ollama, document)
            print(f"Indexed {count} chunks: {document['source_ref']}")
    print("Indexing complete. Rerunning safely replaces the same documents.")


if __name__ == "__main__":
    main()
