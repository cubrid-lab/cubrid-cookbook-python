from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "example_requirements.py"


def test_missing_or_file_root_fails_in_both_modes(tmp_path: Path) -> None:
    valid = tmp_path / "valid"
    valid.mkdir()
    missing = tmp_path / "does-not-exist"
    plain_file = tmp_path / "README.txt"
    plain_file.write_text("hi\n", encoding="utf-8")

    for bad, msg in ((missing, "not found"), (plain_file, "not a directory")):
        for extra in ([], ["--check"]):
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), *extra, str(valid), str(bad)],
                capture_output=True,
                text=True,
            )
            assert proc.returncode != 0
            assert proc.stdout == ""
            assert str(bad) in proc.stderr
            assert msg in proc.stderr


def test_valid_empty_root_still_succeeds(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(empty)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert proc.stdout == ""
    assert proc.stderr == ""
