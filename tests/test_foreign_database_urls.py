"""Examples and their tests must run on CUBRID, not on another database (#569).

A recipe suite that quietly uses SQLite when no CUBRID is configured reports a pass that
says nothing about CUBRID. This offline check finds database URLs of other products in the
code of the examples. Comments, docstrings and messages may name them.
"""

from __future__ import annotations

import ast
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("fundamentals/", "migration/", "performance/", "pitfalls/", "quickstart/")
FOREIGN_URL = re.compile(r"(sqlite|mysql|mariadb|postgres(ql)?|oracle|mssql)(\+\w+)?://\S*")

# Tests of Python behavior that need some engine, with the reason why that is enough.
ALLOWED = {
    "templates/api-service-fastapi/tests/test_root_app.py": (
        "checks only that the app starts; the live gate counts it as non-live"
    ),
    "templates/django/tests/test_readonly_report.py": (
        "checks the route's responses; the bridge has its own live suite"
    ),
}


def foreign_urls(source: str) -> list[str]:
    """Return the string literals (f-string parts included) that are foreign URLs."""
    return [
        node.value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and FOREIGN_URL.fullmatch(node.value)
    ]


class ForeignDatabaseUrlTest(unittest.TestCase):
    def test_examples_use_no_foreign_database(self) -> None:
        tracked = subprocess.run(
            ["git", "ls-files", "--", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.splitlines()
        files = [name for name in tracked if name.startswith(("templates/", *EXAMPLES))]
        self.assertGreater(len(files), 100)
        found = {name for name in files if foreign_urls((ROOT / name).read_text(encoding="utf-8"))}
        self.assertEqual(
            found,
            set(ALLOWED),
            "Run the test on CUBRID and skip it when CUBRID_TEST_URL is unset. An entry in "
            "ALLOWED needs a reason, and one that is no longer needed must go.",
        )

    def test_the_removed_fallbacks_are_recognized(self) -> None:
        for source in (
            'url = os.getenv("CUBRID_TEST_URL") or "sqlite://"',
            'URL = "sqlite+pysqlite:///:memory:"',
            "url = LIVE_URL or f\"sqlite:///{tmp_path / 'test.db'}\"",
            'engine = create_engine("mysql+pymysql://root@localhost/test")',
        ):
            with self.subTest(source=source):
                self.assertTrue(foreign_urls(source))

    def test_words_about_other_databases_are_fine(self) -> None:
        for source in (
            '"""Unlike sqlite:// URLs, this one names a server."""',
            '"""sqlite:// URLs are unsupported."""',
            "# sqlite:// is not supported",
            'raise ValueError("sqlite:// is not supported")',
            'fail("a sqlite:// URL is not live CUBRID")',
            'url = "cubrid+pycubrid://dba@localhost:33000/testdb"',
        ):
            with self.subTest(source=source):
                self.assertEqual(foreign_urls(source), [])


if __name__ == "__main__":
    unittest.main()
