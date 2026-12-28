#!/usr/bin/env python3
"""Classify a CI run into the validation lanes ``ci.yml`` must run (#222).

Reads changed paths (one per line) on stdin and prints ``key=value`` lines for
``$GITHUB_OUTPUT``. ``ci.yml`` starts only the lanes selected here and its
``ci-gate`` accepts a ``skipped`` lane only when this output is exactly
``false`` for it.

Tiers:

* ``docs`` - docs/metadata-only pull request: cheap checks only, no live CUBRID.
* ``pr``   - ordinary pull request: the live suite(s) of the touched recipe
  families on one representative CUBRID (11.4) and Python (3.12). For
  Flask/FastAPI the ``web_suites`` output names the changed recipe roots (#227),
  at most ``MAX_WEB_SUITES`` of them; shared Flask/FastAPI files, wider tiers
  and unknown paths add ``REPRESENTATIVE_WEB_SUITES`` on top (they never count
  toward the cap). Changed roots beyond the cap are listed in
  ``web_suites_skipped`` so the lane can warn that they were not validated
  before merge. Shared live
  infrastructure fans out to every suite plus the CUBRID 11.2 smoke lane;
  Python compatibility endpoints run only for compatibility-surface changes.
* ``full`` - a pull request that changes the CI policy itself: every lane, both
  CUBRID versions and the Python 3.11/3.14 endpoints.
* ``main`` - push, schedule or manual dispatch: Python 3.11-3.14 compatibility
  and pinned CQRS, on CUBRID 11.4 for a push to ``main`` and on both CUBRID
  versions for the weekly schedule and manual runs (``CQRS_DUAL_EVENTS``, #480);
  the weekly schedule and manual runs also install the documented driver floors
  (``floors``, #241). ``smoke-test.yml`` owns the broad goldens and recipe suites
  on these events, so ``ci.yml`` does not repeat them.

The PR smoke lanes also run the focused ``make verify-<lane>`` lanes named in
``smoke_lanes`` (``SMOKE_LANE_ORDER``): ``quickstart`` for the FastAPI quickstart,
``performance`` for the benchmarks and their test module, ``ai-agent`` for the AI
agent template and its live suite (#425, #426, #428). Each of these paths selects
the CUBRID 11.4 smoke lane with a full golden run (``verify_paths`` ``.``), and
every wider reason to run the smoke lane (fan-out, CI policy, release smoke,
unknown or helper paths) selects all three.

Pull requests that change a documented driver floor (``FLOORS``) also run the
exact-floor lane (``scripts/driver_floors.py``) on CUBRID 11.4, even when the
change is otherwise docs-only (``SUPPORT_MATRIX.md``).

Unknown paths and unknown events fail closed to a wider tier.

The strict docs-site build (``make docs``) is not classified: ``ci.yml`` runs it on
every pull request because it is the guard for README links to deleted or renamed
examples (#154), which a deletion-only diff would otherwise skip.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from fnmatch import fnmatchcase
from pathlib import Path

REPRESENTATIVE_PYTHON = "3.12"
PYTHON_ENDPOINTS = ["3.11", "3.14"]
PYTHON_ALL = ["3.11", "3.12", "3.13", "3.14"]
DEFAULT_CUBRID = ["11.4"]
CUBRID_ENDPOINTS = ["11.2", "11.4"]

PR_EVENTS = {"pull_request"}
MAIN_EVENTS = {"push", "schedule", "workflow_dispatch"}
# Floors are fixed releases: re-checking them on every push adds nothing, but the
# weekly schedule catches a new release of a non-pinned dependency (SQLAlchemy,
# pandas, ...) breaking an old driver.
FLOOR_EVENTS = {"schedule", "workflow_dispatch"}
# Pinned CQRS on CUBRID 11.2 (#480): the weekly schedule and manual runs; a push
# to main runs it on the representative 11.4 only.
CQRS_DUAL_EVENTS = {"schedule", "workflow_dispatch"}

CQRS_ROOT = "templates/api-service-fastapi/recipes/10-cqrs-event-sourcing"
FASTAPI_ROOT = "templates/api-service-fastapi"
# Flask/FastAPI suite roots (#227): a directory with its own requirements.txt and
# tests/, run in a fresh venv each by ci.yml's pytest-suites job. Recipe 10 has
# its own pinned CQRS job and is never a web suite. The batch ETL template has the
# same shape, so its suite runs in the same job.
BATCH_ETL_ROOT = "templates/batch-etl"
WEB_SUITE_GLOBS = ("templates/flask/*", f"{FASTAPI_ROOT}/recipes/*", BATCH_ETL_ROOT)
# Stand-ins for every web suite, added on top of the changed recipes when a
# shared Flask/FastAPI file (for example templates/flask/requirements.txt),
# shared live infrastructure, the CI policy or an unknown path changes, or when
# changed recipes exceed MAX_WEB_SUITES; smoke-test.yml runs every suite after
# merge.
REPRESENTATIVE_WEB_SUITES = (
    FASTAPI_ROOT,
    f"{FASTAPI_ROOT}/recipes/01-basic-crud",
    "templates/flask/01-basic-crud",
)
# Cap on changed recipe roots per pull request (representatives not counted).
# A suite takes about 11 s, so the cap covers every discovered suite (24 today);
# tests/test_ci_scope.py fails when web_suite_roots() outgrows it, so in
# practice no changed recipe is skipped. web_suites_skipped stays as the
# fail-safe report if that ever happens.
MAX_WEB_SUITES = 25

# fnmatch's ``*`` also crosses ``/``, so ``docs/*`` covers the whole tree.
# Docs/metadata only: never starts CUBRID (checked first, so a recipe README
# change does not start that recipe's live suite).
DOCS = (
    "*.md",
    "docs/*",
    "LICENSE",
    "NOTICE",
    "llms.txt",
    "mkdocs.yml",
    "*.gif",
    ".github/ISSUE_TEMPLATE/*",
)
# Changing the CI policy itself runs every lane so the change is self-tested.
SELF = (
    ".github/workflows/ci.yml",
    ".github/actions/*",
    "scripts/ci_scope.py",
    "tests/test_ci_scope.py",
)
# The release smoke workflow and the driver-selection code the PR smoke lane
# shares with it: both CUBRID smoke lanes, every golden.
RELEASE_SMOKE = (
    ".github/workflows/smoke-test.yml",
    "scripts/release_smoke.py",
    "scripts/mcp_smoke.py",
)
# Where the documented driver floors live (#241): the support contract, its
# checker, the floor lane, and the requirements of every directory the lane runs
# (scripts/driver_floors.py FLOOR_SETS; tests/test_dependency_floors.py keeps them in
# sync). Any floor change elsewhere must also edit SUPPORT_MATRIX.md or the
# checker, which selects the lane. Matched before DOCS.
FLOORS = (
    "SUPPORT_MATRIX.md",
    "scripts/check_dependency_floors.py",
    "scripts/driver_floors.py",
    "fundamentals/alembic/requirements.txt",
    "fundamentals/async/requirements.txt",
    "fundamentals/json/requirements.txt",
    "fundamentals/orm-basics/requirements.txt",
    "fundamentals/pandas/requirements.txt",
    "fundamentals/pycubrid/requirements.txt",
    "fundamentals/sqlalchemy/requirements.txt",
    "migration/java-to-python/requirements.txt",
    "pitfalls/reserved-words/requirements.txt",
    "quickstart/5min-sqlalchemy/requirements.txt",
)
# Shared live infrastructure every live suite depends on: fan out to all of
# them, both CUBRID versions and the Python endpoints.
SHARED_LIVE = (
    "Makefile",
    "docker-compose.yml",
    ".env.example",
    "scripts/normalize_output.sh",
    "scripts/wait_for_cubrid.py",
    "scripts/check_expected_coverage.py",
    "scripts/verify_exclusions.txt",
    # make verify / verify-* runner and the make deps / dependency check (#416).
    "scripts/live_gate.py",
    "scripts/example_requirements.py",
)
# Python compatibility surface: the two goldens the compatibility lane runs.
COMPAT = ("fundamentals/pycubrid/*", "fundamentals/sqlalchemy/*")
# Recipe families with their own live pytest job (CQRS is matched first).
FAMILIES = (
    ("cqrs", (f"{CQRS_ROOT}/*",)),
    ("web", ("templates/flask/*", "templates/api-service-fastapi/*", f"{BATCH_ETL_ROOT}/*")),
    ("dashboard", ("templates/dashboard/*",)),
    ("async_worker", ("templates/async-worker/*",)),
    ("django", ("templates/django/*",)),
)
# Live suites without goldens that the smoke lane runs as focused
# `make verify-<lane>` lanes (#425, #426, #428), in this order. Each selects the
# 11.4 smoke lane with a full golden run, like any example code outside a root.
SMOKE_LANE_ORDER = ("quickstart", "performance", "ai-agent")
SMOKE_LANES = (
    ("quickstart", ("quickstart/5min-fastapi/*",)),
    ("performance", ("performance/*",)),
    ("ai-agent", ("templates/ai-agent/*",)),
)
# Example directories with no live consumer (no goldens, no live suite); the
# offline checks cover them. Other files in example trees outside a golden root
# (e.g. a shared helper) fail closed to a full 11.4 verify.
NO_LIVE_CONSUMER = ("fundamentals/parameterized-queries/*",)
EXAMPLE_TREES = (
    "fundamentals/*",
    "migration/*",
    "pitfalls/*",
    "quickstart/*",
    "templates/batch-etl/*",
)
# Offline tooling and metadata covered by the always-on cheap checks.
TOOLING = (
    "scripts/*",
    "tests/*",
    ".github/*",
    "demos/*",
    ".gitignore",
    "pyproject.toml",
)
# Same allowlist the former smoke-test.yml PR scoping used: no spaces or shell
# metacharacters reach $GITHUB_OUTPUT, make or find.
SAFE_ROOT = re.compile(r"[A-Za-z0-9._/-]+")


def _match(path: str, patterns: Iterable[str]) -> bool:
    return any(fnmatchcase(path, pattern) for pattern in patterns)


def example_roots(root: Path) -> list[str]:
    """Directories that own an ``expected/`` folder (``make verify`` targets)."""
    roots = set()
    for expected in root.rglob("expected"):
        rel = expected.relative_to(root)
        if not expected.is_dir() or rel.parts[0] in {".git", "node_modules"}:
            continue
        if "node_modules" in rel.parts:
            continue
        roots.add(rel.parent.as_posix())
    return sorted(roots)


def web_suite_roots(root: Path) -> list[str]:
    """Flask, FastAPI and batch ETL directories owning ``requirements.txt`` and ``tests/``."""
    candidates = [root / FASTAPI_ROOT]
    for pattern in WEB_SUITE_GLOBS:
        candidates.extend(root.glob(pattern))
    suites = set()
    for path in candidates:
        rel = path.relative_to(root).as_posix()
        if rel != CQRS_ROOT and (path / "requirements.txt").is_file():
            if (path / "tests").is_dir():
                suites.add(rel)
    return sorted(suites)


def _web_suite(path: str, suites: Iterable[str]) -> str | None:
    """The web suite root owning ``path``, or None for a shared Flask/FastAPI file."""
    owner = max((s for s in suites if path.startswith(f"{s}/")), key=len, default=None)
    if owner == FASTAPI_ROOT and path.startswith(f"{FASTAPI_ROOT}/recipes/"):
        return None  # a file beside the recipes, not in one: shared
    if owner is not None and SAFE_ROOT.fullmatch(owner):
        return owner
    return None


def classify(
    event: str, paths: Iterable[str], roots: Iterable[str], suites: Iterable[str] = ()
) -> dict[str, object]:
    files = sorted({p.strip() for p in paths if p.strip()})
    roots = sorted(roots)
    suites = sorted(set(suites) - {CQRS_ROOT})
    web_suites: set[str] = set()
    web_shared = False
    lanes = dict.fromkeys(
        ("web", "dashboard", "async_worker", "django", "cqrs", "compat", "smoke_114", "floors"),
        False,
    )
    full = broad = cqrs_dual = smoke_112 = full_verify = all_smoke_lanes = False
    verify = set()
    smoke_lanes: set[str] = set()

    if event in MAIN_EVENTS:
        return {
            "tier": "main",
            "web": False,
            "web_suites": [],
            "web_suites_skipped": [],
            "dashboard": False,
            "async_worker": False,
            "django": False,
            "cqrs": True,
            "cqrs_cubrid": CUBRID_ENDPOINTS if event in CQRS_DUAL_EVENTS else DEFAULT_CUBRID,
            "compat": True,
            "python": PYTHON_ALL,
            "smoke_114": False,
            "smoke_112": False,
            "verify_paths": "",
            "smoke_lanes": "",
            "floors": event in FLOOR_EVENTS,
        }
    if event not in PR_EVENTS or not files:
        full = True  # unknown event or an unexpected empty diff: fail closed

    for path in files:
        if _match(path, FLOORS):
            lanes["floors"] = True
        if _match(path, DOCS):
            continue
        if _match(path, SELF):
            full = True
            continue
        if _match(path, RELEASE_SMOKE):
            lanes["smoke_114"] = smoke_112 = full_verify = all_smoke_lanes = True
            continue
        if _match(path, SHARED_LIVE):
            broad = True
            continue
        if _match(path, COMPAT):
            lanes["compat"] = True
        root = next((r for r in roots if path.startswith(f"{r}/")), None)
        if root is not None:
            lanes["smoke_114"] = True
            if SAFE_ROOT.fullmatch(root):
                verify.add(root)
            else:
                full_verify = True
        family = next((name for name, pats in FAMILIES if _match(path, pats)), None)
        smoke_lane = next((name for name, pats in SMOKE_LANES if _match(path, pats)), None)
        if family is not None:
            lanes[family] = True
            if family == "web":
                suite = _web_suite(path, suites)
                if suite is None:
                    web_shared = True
                else:
                    web_suites.add(suite)
            if path == f"{CQRS_ROOT}/requirements.txt":
                cqrs_dual = True
        elif smoke_lane is not None:
            # A changed golden root beside it must not narrow make verify-goldens.
            lanes["smoke_114"] = full_verify = True
            smoke_lanes.add(smoke_lane)
        elif root is not None or _match(path, COMPAT + NO_LIVE_CONSUMER + TOOLING):
            pass
        elif _match(path, EXAMPLE_TREES):
            # Outside every golden root, e.g. a helper goldens may import.
            lanes["smoke_114"] = full_verify = all_smoke_lanes = True
        else:
            # Unknown path: every PR lane on the representative versions.
            for name in ("web", "dashboard", "async_worker", "django", "cqrs", "smoke_114"):
                lanes[name] = True
            full_verify = web_shared = all_smoke_lanes = True

    if broad or full:
        lanes = dict.fromkeys(lanes, True)
        cqrs_dual = smoke_112 = full_verify = web_shared = all_smoke_lanes = True
    if all_smoke_lanes:
        smoke_lanes = set(SMOKE_LANE_ORDER)
    if not lanes["web"]:
        web_suites = set()
    changed = sorted(web_suites)
    web_suites = set(changed[:MAX_WEB_SUITES])
    # Changed recipes the cap left out: never reported as covered (#227 review).
    web_suites_skipped = changed[MAX_WEB_SUITES:]
    if lanes["web"] and (web_shared or not web_suites or web_suites_skipped):
        web_suites |= set(REPRESENTATIVE_WEB_SUITES)
    web_suites_skipped = [s for s in web_suites_skipped if s not in web_suites]
    if full:
        tier = "full"
    elif any(lanes.values()):
        tier = "pr"
    else:
        tier = "docs"

    # CI-policy and shared-infrastructure PRs get the endpoints; 3.11-3.14 run
    # on the broad events above.
    if full or broad or lanes["compat"]:
        python = PYTHON_ENDPOINTS
    else:
        python = [REPRESENTATIVE_PYTHON]

    if not lanes["smoke_114"]:
        verify_paths = ""
    elif full_verify or not verify:
        verify_paths = "."
    else:
        verify_paths = " ".join(sorted(verify))

    return {
        "tier": tier,
        "web": lanes["web"],
        "web_suites": sorted(web_suites),
        "web_suites_skipped": web_suites_skipped,
        "dashboard": lanes["dashboard"],
        "async_worker": lanes["async_worker"],
        "django": lanes["django"],
        "cqrs": lanes["cqrs"],
        "cqrs_cubrid": CUBRID_ENDPOINTS if cqrs_dual else DEFAULT_CUBRID,
        "compat": lanes["compat"],
        "python": python,
        "smoke_114": lanes["smoke_114"],
        "smoke_112": smoke_112,
        "verify_paths": verify_paths,
        "smoke_lanes": " ".join(lane for lane in SMOKE_LANE_ORDER if lane in smoke_lanes)
        if lanes["smoke_114"]
        else "",
        "floors": lanes["floors"],
    }


def render(scope: dict[str, object]) -> str:
    lines = []
    for key, value in scope.items():
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, list):
            value = json.dumps(value, separators=(",", ":"))
        lines.append(f"{key}={value}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify CI validation lanes (#222)")
    parser.add_argument("--event", required=True, help="github.event_name")
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root")
    args = parser.parse_args(argv)
    roots = example_roots(args.root)
    suites = web_suite_roots(args.root)
    paths = sys.stdin.read().splitlines()
    sys.stdout.write(render(classify(args.event, paths, roots, suites)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
