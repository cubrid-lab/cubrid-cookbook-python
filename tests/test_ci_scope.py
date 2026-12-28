"""Policy tests for the tiered CI classifier and gate (#222)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ci_scope  # noqa: E402
import driver_floors  # noqa: E402
from test_workflow_timeouts import parse_jobs  # noqa: E402

CI = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
SMOKE = (ROOT / ".github/workflows/smoke-test.yml").read_text(encoding="utf-8")
ROOTS = ci_scope.example_roots(ROOT)
SUITES = ci_scope.web_suite_roots(ROOT)
REPRESENTATIVE = sorted(ci_scope.REPRESENTATIVE_WEB_SUITES)
FLASK = "templates/flask"
FASTAPI = "templates/api-service-fastapi"
LIVE = (
    "web",
    "dashboard",
    "async_worker",
    "django",
    "cqrs",
    "compat",
    "smoke_114",
    "smoke_112",
    "floors",
)
CQRS = ci_scope.CQRS_ROOT
DRIVER_MAIN = (ROOT / ".github/workflows/driver-main.yml").read_text(encoding="utf-8")
# Jobs that must never feed ci-gate (#239): advisory lanes only.
ADVISORY_JOBS = {"driver-main-advisory"}


DAILY_SMOKE_CRON = "0 0 * * 0,2-6"
WEEKLY_SMOKE_CRON = "0 0 * * 1"
RELEASE_SMOKE_CELLS = {("11.2", "3.12"), ("11.4", "3.12"), ("11.4", "3.11")}


def scope(*paths: str, event: str = "pull_request") -> dict[str, object]:
    return ci_scope.classify(event, paths, ROOTS, SUITES)


def selected(result: dict[str, object]) -> set[str]:
    return {lane for lane in LIVE if result[lane]}


class ClassifierTests(unittest.TestCase):
    def test_example_roots_are_directories_owning_expected(self) -> None:
        self.assertIn("fundamentals/pycubrid", ROOTS)
        self.assertIn("templates/batch-etl", ROOTS)
        self.assertNotIn("templates/flask", ROOTS)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a/b/expected").mkdir(parents=True)
            (base / "c").mkdir()
            (base / "c/expected").write_text("not a directory")
            (base / ".git/x/expected").mkdir(parents=True)
            self.assertEqual(ci_scope.example_roots(base), ["a/b"])

    def test_docs_only_pr_starts_no_live_cubrid(self) -> None:
        result = scope(
            "README.md",
            "docs/README.ko.md",
            "templates/flask/01-basic-crud/README.md",
            "fundamentals/pycubrid/README.md",
            "mkdocs.yml",
        )
        self.assertEqual(result["tier"], "docs")
        self.assertEqual(selected(result), set())
        self.assertEqual(result["verify_paths"], "")

    def test_support_matrix_change_runs_only_the_floor_lane(self) -> None:
        # SUPPORT_MATRIX.md documents the driver floors (#241): docs otherwise.
        result = scope("SUPPORT_MATRIX.md", "README.md")
        self.assertEqual(result["tier"], "pr")
        self.assertEqual(selected(result), {"floors"})
        self.assertEqual(result["verify_paths"], "")

    def test_tooling_pr_runs_only_cheap_checks(self) -> None:
        result = scope("scripts/check_docs_sync.py", "tests/test_docs_sync.py", "pyproject.toml")
        self.assertEqual(result["tier"], "docs")
        self.assertEqual(selected(result), set())

    def test_each_recipe_family_starts_only_its_suite(self) -> None:
        cases = {
            "templates/flask/05-batch-operations/app.py": {"web"},
            "templates/api-service-fastapi/recipes/02-orders/main.py": {"web"},
            "templates/api-service-fastapi/app/main.py": {"web"},
            "templates/api-service-fastapi/tests/test_root_app.py": {"web"},
            "templates/dashboard/03_kpis.py": {"dashboard"},
            "templates/async-worker/tasks/__init__.py": {"async_worker"},
            "templates/django/app/views.py": {"django"},
            f"{CQRS}/app/events.py": {"cqrs"},
        }
        for path, lanes in cases.items():
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(result["tier"], "pr")
                self.assertEqual(selected(result), lanes)
                self.assertEqual(result["cqrs_cubrid"], ["11.4"])

    def test_cqrs_pins_run_both_cubrid_versions(self) -> None:
        result = scope(f"{CQRS}/requirements.txt")
        self.assertEqual(selected(result), {"cqrs"})
        self.assertEqual(result["cqrs_cubrid"], ["11.2", "11.4"])

    def test_golden_example_starts_scoped_11_4_smoke(self) -> None:
        result = scope("fundamentals/pandas/01_read_sql.py", "fundamentals/json/01_json.py")
        self.assertEqual(selected(result), {"smoke_114"})
        self.assertEqual(result["verify_paths"], "fundamentals/json fundamentals/pandas")

    def test_batch_etl_runs_its_goldens_and_its_own_suite(self) -> None:
        for path in ("05_rerun_date_range.py", "tests/test_overlapping_runs.py"):
            with self.subTest(path=path):
                result = scope(f"templates/batch-etl/{path}")
                self.assertEqual(selected(result), {"smoke_114", "web"})
                self.assertEqual(result["verify_paths"], "templates/batch-etl")
                self.assertEqual(result["web_suites"], ["templates/batch-etl"])

    def test_compatibility_surface_adds_python_endpoints(self) -> None:
        result = scope("fundamentals/sqlalchemy/requirements.txt")
        # A floor-lane directory's requirements also re-run the exact floors (#241).
        self.assertEqual(selected(result), {"compat", "smoke_114", "floors"})
        self.assertEqual(result["python"], ["3.11", "3.14"])
        self.assertEqual(result["verify_paths"], "fundamentals/sqlalchemy")

    def test_live_lane_paths_run_their_focused_lane_with_full_verify(self) -> None:
        # The AI agent (#426), performance (#428) and FastAPI quickstart (#425)
        # live suites run as focused make verify-<lane> lanes in the 11.4 smoke lane.
        cases = {
            "templates/ai-agent/03_rag_metadata.py": "ai-agent",
            "templates/ai-agent/tests/test_live.py": "ai-agent",
            "templates/ai-agent/tests/test_offline.py": "ai-agent",
            "performance/bulk-insert/benchmark.py": "performance",
            "performance/tests/test_benchmarks.py": "performance",
            "quickstart/5min-fastapi/app.py": "quickstart",
            "quickstart/5min-fastapi/tests/test_live.py": "quickstart",
        }
        for path, lane in cases.items():
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(selected(result), {"smoke_114"})
                self.assertEqual(result["verify_paths"], ".")
                self.assertEqual(result["smoke_lanes"], lane)

    def test_live_lane_path_beside_a_golden_root_keeps_full_verify(self) -> None:
        # Copilot finding on #432: a golden root changed alongside must not narrow
        # the golden run to that root.
        for path, lane in (
            ("performance/bulk-insert/benchmark.py", "performance"),
            ("quickstart/5min-fastapi/app.py", "quickstart"),
            ("templates/ai-agent/01_agent_state.py", "ai-agent"),
        ):
            with self.subTest(path=path):
                result = scope(path, "migration/java-to-python/01_connection.py")
                self.assertEqual(selected(result), {"smoke_114"})
                self.assertEqual(result["verify_paths"], ".")
                self.assertEqual(result["smoke_lanes"], lane)
        result = scope(
            "quickstart/5min-fastapi/app.py",
            "performance/fetch-optimization/benchmark.py",
            "templates/ai-agent/04_agent_loop.py",
        )
        self.assertEqual(result["smoke_lanes"], "quickstart performance ai-agent")

    def test_golden_root_alone_runs_no_focused_lane(self) -> None:
        result = scope("migration/java-to-python/01_connection.py")
        self.assertEqual(result["verify_paths"], "migration/java-to-python")
        self.assertEqual(result["smoke_lanes"], "")

    def test_live_lane_markdown_stays_docs_only(self) -> None:
        for path in ("performance/README.md", "quickstart/5min-fastapi/README.md"):
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(selected(result), set())
                self.assertEqual(result["smoke_lanes"], "")

    def test_example_files_without_live_consumer_stay_offline(self) -> None:
        self.assertEqual(ci_scope.NO_LIVE_CONSUMER, ("fundamentals/parameterized-queries/*",))
        result = scope("fundamentals/parameterized-queries/04_parameterized.py")
        self.assertEqual(selected(result), set())

    def test_example_tree_file_outside_golden_roots_fails_closed(self) -> None:
        for path in ("pitfalls/_common.py", "fundamentals/shared.py", "migration/x/helper.py"):
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(selected(result), {"smoke_114"})
                self.assertEqual(result["verify_paths"], ".")
                self.assertEqual(result["smoke_lanes"], "quickstart performance ai-agent")

    def test_grouped_dependabot_recipe_bump_selects_only_touched_suites(self) -> None:
        flask = [f"templates/flask/{n:02d}-x/requirements.txt" for n in range(1, 12)]
        result = scope(*flask, "templates/api-service-fastapi/recipes/02-orders/requirements.txt")
        self.assertEqual(selected(result), {"web"})
        result = scope(
            "fundamentals/pandas/requirements.txt", "templates/dashboard/requirements.txt"
        )
        self.assertEqual(selected(result), {"dashboard", "smoke_114", "floors"})
        self.assertEqual(result["verify_paths"], "fundamentals/pandas")

    def test_release_smoke_change_runs_both_smoke_lanes_fully(self) -> None:
        for path in ci_scope.RELEASE_SMOKE:
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(selected(result), {"smoke_114", "smoke_112"})
                self.assertEqual(result["verify_paths"], ".")
                self.assertEqual(result["smoke_lanes"], "quickstart performance ai-agent")

    def test_shared_live_infrastructure_fans_out(self) -> None:
        for path in (
            "Makefile",
            "scripts/normalize_output.sh",
            "docker-compose.yml",
            "scripts/live_gate.py",
            "scripts/example_requirements.py",
        ):
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(result["tier"], "pr")
                self.assertEqual(selected(result), set(LIVE))
                self.assertEqual(result["cqrs_cubrid"], ["11.2", "11.4"])
                self.assertEqual(result["python"], ["3.11", "3.14"])
                self.assertEqual(result["verify_paths"], ".")
                self.assertEqual(result["smoke_lanes"], "quickstart performance ai-agent")

    def test_ci_policy_change_runs_every_lane(self) -> None:
        for path in ci_scope.SELF[:1] + (
            "scripts/ci_scope.py",
            ".github/actions/pr-smoke/action.yml",
        ):
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(result["tier"], "full")
                self.assertEqual(selected(result), set(LIVE))
                self.assertEqual(result["python"], ["3.11", "3.14"])

    def test_unknown_path_fails_closed(self) -> None:
        for path in ("new-top-level/thing.py", '"quoted\\tpath.py"'):
            with self.subTest(path=path):
                result = scope(path)
                self.assertTrue(
                    {"web", "dashboard", "async_worker", "django", "cqrs", "smoke_114"}
                    <= selected(result)
                )
                self.assertEqual(result["verify_paths"], ".")

    def test_unsafe_example_root_forces_full_verify(self) -> None:
        result = ci_scope.classify("pull_request", ["fundamentals/x y/a.py"], ["fundamentals/x y"])
        self.assertTrue(result["smoke_114"])
        self.assertEqual(result["verify_paths"], ".")

    def test_empty_pr_diff_and_unknown_event_fail_closed(self) -> None:
        self.assertEqual(scope()["tier"], "full")
        self.assertEqual(scope("README.md", event="merge_group")["tier"], "full")

    def test_broad_events_keep_python_and_cqrs_evidence(self) -> None:
        # #480: a push to main runs pinned CQRS on 11.4 only; the weekly schedule
        # and manual runs keep 11.2 + 11.4.
        cqrs = {
            "push": ["11.4"],
            "schedule": ["11.2", "11.4"],
            "workflow_dispatch": ["11.2", "11.4"],
        }
        for event in ("push", "schedule", "workflow_dispatch"):
            with self.subTest(event=event):
                result = scope(event=event)
                self.assertEqual(result["tier"], "main")
                self.assertEqual(result["python"], ["3.11", "3.12", "3.13", "3.14"])
                self.assertEqual(result["cqrs_cubrid"], cqrs[event])
                floors = {"floors"} if event != "push" else set()
                self.assertEqual(selected(result), {"compat", "cqrs"} | floors)
                self.assertEqual(result["smoke_lanes"], "")

    def test_render_is_github_output_lines(self) -> None:
        text = ci_scope.render(scope("templates/django/app/views.py"))
        self.assertIn("django=true\n", text)
        self.assertIn('python=["3.12"]\n', text)
        self.assertIn("verify_paths=\n", text)
        self.assertTrue(all("=" in line for line in text.splitlines()))

    def test_main_prints_rendered_scope_from_stdin(self) -> None:
        stdin = io.StringIO("templates/django/app/views.py\nREADME.md\n")
        stdout = io.StringIO()
        with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(stdout):
            code = ci_scope.main(["--event", "pull_request", "--root", str(ROOT)])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout.getvalue(), ci_scope.render(scope("templates/django/app/views.py", "README.md"))
        )
        lines = stdout.getvalue().splitlines()
        self.assertIn("tier=pr", lines)
        self.assertIn("django=true", lines)
        self.assertIn("web=false", lines)
        self.assertIn('python=["3.12"]', lines)

    def test_main_requires_event(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ci_scope.main([])


class WebSuiteSelectionTests(unittest.TestCase):
    """Changed Flask/FastAPI recipes run their own suites on pull requests (#227)."""

    def test_suite_roots_own_requirements_and_tests_and_exclude_cqrs(self) -> None:
        self.assertIn(f"{FLASK}/07-vendor-feed", SUITES)
        self.assertIn(f"{FASTAPI}/recipes/09-saga", SUITES)
        self.assertIn(FASTAPI, SUITES)
        self.assertNotIn(CQRS, SUITES)
        self.assertNotIn(FLASK, SUITES)
        self.assertLessEqual(set(REPRESENTATIVE), set(SUITES))
        for suite in SUITES:
            with self.subTest(suite=suite):
                self.assertTrue((ROOT / suite / "requirements.txt").is_file())
                self.assertTrue((ROOT / suite / "tests").is_dir())
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for rel in (f"{FLASK}/02-x", f"{FLASK}/03-no-tests", CQRS):
                (base / rel).mkdir(parents=True)
                (base / rel / "requirements.txt").write_text("flask\n")
            (base / f"{FLASK}/02-x/tests").mkdir()
            (base / f"{CQRS}/tests").mkdir()
            self.assertEqual(ci_scope.web_suite_roots(base), [f"{FLASK}/02-x"])

    def test_single_changed_recipe_runs_only_its_suite(self) -> None:
        cases = {
            f"{FLASK}/07-vendor-feed/tests/test_app.py": f"{FLASK}/07-vendor-feed",
            f"{FLASK}/09-rbac/requirements.txt": f"{FLASK}/09-rbac",
            f"{FASTAPI}/recipes/09-saga/routes.py": f"{FASTAPI}/recipes/09-saga",
            f"{FASTAPI}/app/main.py": FASTAPI,
            f"{FASTAPI}/requirements.txt": FASTAPI,
        }
        for path, suite in cases.items():
            with self.subTest(path=path):
                result = scope(path)
                self.assertEqual(selected(result), {"web"})
                self.assertEqual(result["web_suites"], [suite])

    def test_several_changed_recipes_run_each_suite(self) -> None:
        result = scope(
            f"{FLASK}/07-vendor-feed/app.py",
            f"{FLASK}/07-vendor-feed/models.py",
            f"{FASTAPI}/recipes/02-orders/main.py",
            f"{FASTAPI}/recipes/12-reservation-scheduling/tests/test_api.py",
        )
        self.assertEqual(
            result["web_suites"],
            [
                f"{FASTAPI}/recipes/02-orders",
                f"{FASTAPI}/recipes/12-reservation-scheduling",
                f"{FLASK}/07-vendor-feed",
            ],
        )

    def test_shared_web_file_falls_back_to_representative_suites(self) -> None:
        for path in (f"{FLASK}/requirements.txt", f"{FASTAPI}/recipes/conftest.py"):
            with self.subTest(path=path):
                self.assertEqual(scope(path)["web_suites"], REPRESENTATIVE)
        # A changed recipe still runs beside the representatives.
        result = scope(f"{FLASK}/requirements.txt", f"{FLASK}/07-vendor-feed/app.py")
        self.assertEqual(result["web_suites"], sorted(REPRESENTATIVE + [f"{FLASK}/07-vendor-feed"]))

    def test_wider_tiers_and_unknown_paths_use_representative_suites(self) -> None:
        for path in ("Makefile", ".github/workflows/ci.yml", "new-top-level/thing.py"):
            with self.subTest(path=path):
                result = scope(path)
                self.assertTrue(result["web"])
                self.assertEqual(result["web_suites"], REPRESENTATIVE)

    def test_cqrs_recipe_is_never_a_web_suite(self) -> None:
        result = scope(f"{CQRS}/routes.py", f"{CQRS}/requirements.txt")
        self.assertEqual(selected(result), {"cqrs"})
        self.assertEqual(result["web_suites"], [])
        self.assertIsNone(ci_scope._web_suite(f"{CQRS}/routes.py", SUITES))
        result = scope(f"{CQRS}/routes.py", f"{FLASK}/05-batch-operations/app.py")
        self.assertEqual(result["web_suites"], [f"{FLASK}/05-batch-operations"])

    def test_non_recipe_changes_select_no_web_suite(self) -> None:
        for paths in (
            ("templates/django/app/views.py",),
            ("scripts/check_docs_sync.py", "README.md"),
            (f"{FLASK}/07-vendor-feed/README.md",),
        ):
            with self.subTest(paths=paths):
                result = scope(*paths)
                self.assertFalse(result["web"])
                self.assertEqual(result["web_suites"], [])
        for event in ("push", "schedule", "workflow_dispatch"):
            with self.subTest(event=event):
                self.assertEqual(scope(event=event)["web_suites"], [])

    def test_cap_covers_every_discovered_suite(self) -> None:
        # Fails when a new recipe outgrows the cap: raise MAX_WEB_SUITES then.
        self.assertGreaterEqual(ci_scope.MAX_WEB_SUITES, len(SUITES))
        every = scope(*(f"{s}/app.py" for s in SUITES))
        self.assertEqual(every["web_suites"], SUITES)
        self.assertEqual(every["web_suites_skipped"], [])

    def test_shared_file_plus_three_recipes_runs_all_of_them(self) -> None:
        recipes = [f"{FLASK}/07-vendor-feed", f"{FLASK}/09-rbac", f"{FASTAPI}/recipes/09-saga"]
        result = scope(f"{FLASK}/requirements.txt", *(f"{r}/app.py" for r in recipes))
        # Representatives are added on top and never count toward the cap.
        self.assertEqual(result["web_suites"], sorted(REPRESENTATIVE + recipes))
        self.assertEqual(result["web_suites_skipped"], [])

    def test_grouped_flask_dependabot_bump_runs_every_flask_suite(self) -> None:
        flask = [s for s in SUITES if s.startswith(f"{FLASK}/")]
        self.assertEqual(len(flask), 11)
        result = scope(*(f"{s}/requirements.txt" for s in flask))
        self.assertEqual(selected(result), {"web"})
        self.assertEqual(result["web_suites"], flask)
        self.assertEqual(result["web_suites_skipped"], [])

    def test_changed_recipes_beyond_the_cap_are_reported_as_skipped(self) -> None:
        recipes = [s for s in SUITES if s not in REPRESENTATIVE]
        with mock.patch.object(ci_scope, "MAX_WEB_SUITES", 2):
            at_cap = scope(*(f"{s}/app.py" for s in recipes[:2]))
            self.assertEqual(at_cap["web_suites"], recipes[:2])
            self.assertEqual(at_cap["web_suites_skipped"], [])
            over = scope(*(f"{s}/app.py" for s in recipes[:4]))
            # The first two by name run, the representatives join them, and the
            # rest are reported, never implied covered.
            self.assertEqual(over["web_suites"], sorted(REPRESENTATIVE + recipes[:2]))
            self.assertEqual(over["web_suites_skipped"], recipes[2:4])
            # A changed representative beyond the cap still runs: not skipped.
            rep = f"{FLASK}/01-basic-crud"
            mixed = scope(rep + "/app.py", *(f"{s}/app.py" for s in recipes[-2:]))
            self.assertIn(rep, mixed["web_suites"])
            self.assertNotIn(rep, mixed["web_suites_skipped"])
            self.assertEqual(len(mixed["web_suites_skipped"]), 1)

    def test_deleted_recipe_falls_back_to_representative_suites(self) -> None:
        # The deleted root is gone from the checkout, so it is not a suite.
        gone = f"{FLASK}/12-removed-recipe"
        self.assertNotIn(gone, SUITES)
        result = scope(f"{gone}/app.py", f"{gone}/tests/test_app.py")
        self.assertEqual(selected(result), {"web"})
        self.assertEqual(result["web_suites"], REPRESENTATIVE)

    def test_rename_selects_both_sides(self) -> None:
        # --no-renames lists both sides: a file moved between recipes runs both.
        old, new = f"{FLASK}/07-vendor-feed", f"{FLASK}/08-transactional-outbox"
        result = scope(f"{old}/helpers.py", f"{new}/helpers.py")
        self.assertEqual(result["web_suites"], [old, new])
        # A renamed recipe directory: the old root no longer exists (shared
        # fallback), the new one runs.
        renamed = f"{FLASK}/07-vendor-feed-v2"
        result = ci_scope.classify(
            "pull_request",
            [f"{old}/app.py", f"{renamed}/app.py"],
            ROOTS,
            [renamed, *REPRESENTATIVE],
        )
        self.assertEqual(result["web_suites"], sorted(REPRESENTATIVE + [renamed]))

    def test_space_inside_a_safe_root_still_selects_that_root(self) -> None:
        root = f"{FLASK}/07-vendor-feed"
        result = scope(f"{root}/tests/test data.py")
        self.assertEqual(result["web_suites"], [root])

    def test_git_quoted_path_fails_closed(self) -> None:
        quoted = f'"{FLASK}/07-vendor-feed/tests/t\\303\\251st.py"'
        result = scope(quoted)
        self.assertTrue(
            {"web", "dashboard", "async_worker", "django", "cqrs", "smoke_114"} <= selected(result)
        )
        self.assertEqual(result["web_suites"], REPRESENTATIVE)
        self.assertEqual(result["verify_paths"], ".")

    def test_unsafe_suite_root_falls_back(self) -> None:
        result = ci_scope.classify("pull_request", [f"{FLASK}/0 x/app.py"], [], [f"{FLASK}/0 x"])
        self.assertEqual(result["web_suites"], REPRESENTATIVE)

    def test_main_reads_suite_roots_from_the_repository(self) -> None:
        stdin = io.StringIO(f"{FLASK}/07-vendor-feed/tests/test_app.py\n")
        stdout = io.StringIO()
        with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(stdout):
            ci_scope.main(["--event", "pull_request", "--root", str(ROOT)])
        self.assertIn(f'web_suites=["{FLASK}/07-vendor-feed"]', stdout.getvalue().splitlines())


def gate_script() -> str:
    gate = CI.split("  ci-gate:\n", 1)[1]
    return textwrap.dedent(gate.split("        run: |\n", 1)[1])


def gate_env_names(prefix: str) -> list[str]:
    gate = CI.split("  ci-gate:\n", 1)[1]
    return re.findall(rf"^          ({prefix}_[A-Z0-9_]+): \$\{{\{{", gate, re.MULTILINE)


class GateTests(unittest.TestCase):
    def run_gate(self, **overrides: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "TIER": "pr"}
        env.update(dict.fromkeys(gate_env_names("R"), "success"))
        env.update(dict.fromkeys(gate_env_names("W"), "true"))
        env.update(overrides)
        return subprocess.run(
            ["bash", "-c", gate_script()], env=env, capture_output=True, text=True, timeout=5
        )

    def test_every_lane_is_in_needs_and_checked(self) -> None:
        gate = CI.split("  ci-gate:\n", 1)[1]
        needs = gate.split("needs: [", 1)[1].split("]", 1)[0].split(", ")
        jobs = re.findall(r"^  ([a-z0-9-]+):\n", CI.split("\njobs:\n", 1)[1], re.MULTILINE)
        self.assertEqual(
            sorted(needs), sorted(j for j in jobs if j != "ci-gate" and j not in ADVISORY_JOBS)
        )
        loop = gate_script().split("for var in ", 1)[1].split(";", 1)[0].split()
        self.assertEqual(sorted(loop), sorted(gate_env_names("R")))
        for job in needs:
            var = "R_" + job.upper().replace("-", "_")
            self.assertIn(f"{var}: ${{{{ needs.{job}.result }}}}", gate)

    def test_conditional_lanes_use_the_same_output_as_their_if(self) -> None:
        gate = CI.split("  ci-gate:\n", 1)[1]
        for name in gate_env_names("W"):
            output = re.search(rf"{name}: \$\{{\{{ needs\.classify\.outputs\.(\w+) \}}\}}", gate)
            job = name.removeprefix("W_").lower().replace("_", "-")
            body = CI.split(f"  {job}:\n", 1)[1].split("\n  # ", 1)[0]
            with self.subTest(job=job):
                self.assertIsNotNone(output)
                self.assertIn(f"if: needs.classify.outputs.{output[1]} == 'true'", body)
        self.assertEqual(len(gate_env_names("W")), 9)

    def test_classifier_outputs_are_all_exported(self) -> None:
        classify = CI.split("  classify:\n", 1)[1].split("    steps:", 1)[0]
        for key in scope("README.md"):
            self.assertIn(f"{key}: ${{{{ steps.scope.outputs.{key} }}}}", classify)

    def test_all_success_passes(self) -> None:
        self.assertEqual(self.run_gate().returncode, 0)

    def test_skip_passes_only_when_classifier_said_false(self) -> None:
        for wanted_var in gate_env_names("W"):
            result_var = wanted_var.replace("W_", "R_", 1)
            for wanted, ok in (("false", True), ("true", False), ("", False)):
                with self.subTest(lane=result_var, wanted=wanted):
                    result = self.run_gate(**{result_var: "skipped", wanted_var: wanted})
                    self.assertEqual(result.returncode == 0, ok, result.stdout)

    def test_failed_or_cancelled_lane_fails_even_when_not_selected(self) -> None:
        for wanted_var in gate_env_names("W"):
            result_var = wanted_var.replace("W_", "R_", 1)
            for result in ("failure", "cancelled"):
                with self.subTest(lane=result_var, result=result):
                    check = self.run_gate(**{result_var: result, wanted_var: "false"})
                    self.assertNotEqual(check.returncode, 0)

    def test_always_required_jobs_cannot_fail_or_be_skipped(self) -> None:
        # Written out, so giving one of them a W_ variable (a way to skip it) fails here.
        required = {
            "R_CLASSIFY",
            "R_LINT_PYTHON",
            "R_QUICKSTART_TESTS",
            "R_DOCS_SYNC",
            "R_DOCS_CHECK",
            "R_DOC_LINT",
            "R_DOCS_SITE",
        }
        conditional = {name.replace("W_", "R_", 1) for name in gate_env_names("W")}
        self.assertEqual(set(gate_env_names("R")) - conditional, required)
        for var in sorted(required):
            self.assertNotIn(var.replace("R_", "W_", 1), CI)
            for result in ("failure", "cancelled", "skipped"):
                with self.subTest(var=var, result=result):
                    self.assertNotEqual(self.run_gate(**{var: result}).returncode, 0)

    def test_missing_classification_fails(self) -> None:
        overrides = dict.fromkeys(gate_env_names("W"), "")
        overrides.update(dict.fromkeys(gate_env_names("R"), "skipped"))
        overrides.update(R_CLASSIFY="failure", R_LINT_PYTHON="success")
        self.assertNotEqual(self.run_gate(**overrides).returncode, 0)


class WorkflowWiringTests(unittest.TestCase):
    def test_root_fastapi_app_smoke_test_is_wired_with_its_own_requirements(self) -> None:
        # The root app has its own requirements (pydantic-settings is not in the
        # shared lists). The broad smoke installs them with make deps and runs its
        # suite through the full make verify (live_gate web lane).
        import example_requirements
        import live_gate

        self.assertIn("run: make deps\n", SMOKE)
        self.assertIn(
            "templates/api-service-fastapi/requirements.txt",
            [
                p.relative_to(ROOT).as_posix()
                for p in example_requirements.requirement_files(ROOT, every=True)
            ],
        )
        self.assertIn(
            "templates/api-service-fastapi/tests",
            [suite["glob"] for suite in live_gate.MANIFEST["web"]["suites"]],
        )
        # ci.yml installs each selected suite root's own requirements (#227).
        self.assertIn("templates/api-service-fastapi", ci_scope.REPRESENTATIVE_WEB_SUITES)
        self.assertTrue(
            (ROOT / "templates/api-service-fastapi/tests/test_root_app.py").is_file(),
        )

    def test_pytest_suites_job_runs_each_selected_root_in_its_own_venv(self) -> None:
        job = "\n".join(parse_jobs(CI)["pytest-suites"])
        self.assertIn("SUITES: ${{ needs.classify.outputs.web_suites }}", job)
        # Selected paths reach the script only through the env var.
        run = job.split("SUITES: ", 1)[1]
        self.assertEqual(run.count("${{"), 2)  # SUITES and SKIPPED, both env vars
        self.assertIn('json.loads(os.environ["SUITES"])', job)
        self.assertIn("SKIPPED: ${{ needs.classify.outputs.web_suites_skipped }}", job)
        self.assertIn("::warning::$root changed but its suite was not run", job)
        self.assertIn("Not validated before merge", job)
        self.assertIn('-r "$root/requirements.txt"', job)
        self.assertIn('"$venv/bin/python" -m pytest "$root/tests"', job)
        self.assertIn("image: cubrid/cubrid:11.4", job)
        self.assertNotIn("live-smoke.yml", job)

    def test_a_suite_with_skipped_tests_fails_the_pytest_suites_job(self) -> None:
        step = "\n".join(parse_jobs(CI)["pytest-suites"]).split("        run: |\n")[-1]
        cases = {
            "10 passed in 1.23s": 0,
            "10 passed, 2 warnings in 1.23s": 0,
            "1 passed, 9 skipped in 1.23s": 1,
            "10 skipped in 1.23s": 1,
        }
        with tempfile.TemporaryDirectory() as tmp:
            # A stand-in for uv whose venv holds a python that prints pytest's last line.
            uv = Path(tmp, "uv")
            uv.write_text(
                "#!/bin/bash\n"
                '[ "$1" = venv ] || exit 0\n'
                'mkdir -p "$2/bin"\n'
                'printf \'#!/bin/bash\\necho "== $PYTEST_LAST_LINE =="\\n\' > "$2/bin/python"\n'
                'chmod +x "$2/bin/python"\n'
            )
            uv.chmod(0o755)
            for last_line, code in cases.items():
                with self.subTest(last_line=last_line):
                    env = {
                        **os.environ,
                        "PATH": f"{tmp}:{os.environ['PATH']}",
                        "RUNNER_TEMP": tmp,
                        "GITHUB_STEP_SUMMARY": str(Path(tmp, "summary.md")),
                        "SUITES": '["templates/flask/01-basic-crud"]',
                        "SKIPPED": "[]",
                        "PYTEST_LAST_LINE": last_line,
                    }
                    done = subprocess.run(
                        ["bash", "-c", textwrap.dedent(step)],
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    self.assertEqual(done.returncode, code, done.stdout + done.stderr)

    def test_live_smoke_suites_fail_without_a_database_url(self) -> None:
        guard = ': "${CUBRID_TEST_URL:?not set, the live tests would be skipped}"'
        guarded = []
        for name, lines in parse_jobs(CI).items():
            job = "\n".join(lines)
            if "    uses: cubrid-lab/.github/.github/workflows/live-smoke.yml@" not in job:
                continue
            command = job.split("      test-command:", 1)[1]
            if "-m pytest" in command:
                guarded.append(name)
                self.assertLess(command.index(guard), command.index("-m pytest"), name)
        self.assertEqual(
            sorted(guarded),
            [
                "async-worker-pytest",
                "cqrs-pinned-pytest",
                "dashboard-pytest",
                "django-bridge-pytest",
            ],
        )
        # live-smoke.yml pipes the command into tee, with pipefail set.
        script = f"set -o pipefail\n{guard} && echo ran 2>&1 | tee /dev/null"
        for url, code in (("", 1), ("cubrid+pycubrid://dba@localhost:33000/testdb", 0)):
            done = subprocess.run(
                ["bash", "-c", script],
                env={**os.environ, "CUBRID_TEST_URL": url},
                capture_output=True,
                text=True,
                timeout=5,
            )
            self.assertEqual(min(done.returncode, 1), code, done.stderr)
            self.assertEqual("ran" in done.stdout, code == 0)

    def test_dedicated_live_jobs_run_their_own_suite_on_cubrid_11_4(self) -> None:
        # GateTests checks that each of these jobs is required.
        jobs = parse_jobs(CI)
        for job, template in (
            ("dashboard-pytest", "templates/dashboard"),
            ("async-worker-pytest", "templates/async-worker"),
            ("django-bridge-pytest", "templates/django"),
        ):
            body = "\n".join(jobs[job])
            with self.subTest(job=job):
                self.assertIn('cubrid-version: "11.4"', body)
                self.assertIn(f"{template}/requirements.txt", body)
                self.assertIn(f"{template}/tests", body)
                self.assertNotIn(f"{template}/tests", "\n".join(jobs["pytest-suites"]))

    def test_docs_site_build_runs_on_every_pr(self) -> None:
        # A PR that only deletes or renames an example linked from a README
        # classifies as "docs" with no docs path, yet scripts/stage_docs.py must
        # still fail it (#154): the job has no classifier condition.
        result = scope("fundamentals/parameterized-queries/removed_example.py")
        self.assertEqual(result["tier"], "docs")
        self.assertEqual(selected(result), set())
        self.assertNotIn("docs_site", result)
        body = CI.split("  docs-site:\n", 1)[1].split("\n  # ", 1)[0].split("\n\n  ", 1)[0]
        self.assertNotIn("if:", body)
        self.assertNotIn("needs:", body)
        self.assertNotIn("W_DOCS_SITE", CI)
        self.assertIn("      - run: make docs", body)

    def test_required_smoke_check_names_are_plain_ci_jobs(self) -> None:
        for job, version in (("smoke-114", "11.4"), ("smoke-112", "11.2")):
            body = CI.split(f"  {job}:\n", 1)[1].split("\n\n", 1)[0]
            with self.subTest(job=job):
                self.assertIn(f"    name: Smoke Tests (CUBRID {version})\n", body)
                self.assertNotIn("matrix", body)
                self.assertIn("uses: ./.github/actions/pr-smoke", body)
                self.assertIn(f'cubrid-version: "{version}"', body)

    def test_pr_smoke_action_runs_goldens_selected_lanes_and_mcp(self) -> None:
        action = (ROOT / ".github/actions/pr-smoke/action.yml").read_text(encoding="utf-8")
        # Scoped goldens by name: make verify with VERIFY_PATHS is only a partial check.
        self.assertIn('make verify-goldens VERIFY_PATHS="$VERIFY_PATHS"', action)
        self.assertIn("VERIFY_PATHS: ${{ inputs.verify-paths }}", action)
        self.assertNotIn("make verify VERIFY_PATHS", action)
        self.assertNotIn("-m pytest", action)  # suites run only through make verify-*
        for lane in ci_scope.SMOKE_LANE_ORDER:
            self.assertIn(f"make verify-{lane}", action)
        self.assertIn("LIVE_LANES: ${{ inputs.live-lanes }}", action)
        # verify-ai-agent runs twice on a dedicated database, both runs kept (#426).
        self.assertEqual(action.count("make verify-ai-agent"), 2)
        self.assertIn(".live-evidence/ai-agent-run-1", action)
        self.assertIn(".live-evidence/ai-agent-run-2", action)
        self.assertIn("CUBRID_TEST_URL: cubrid+pycubrid://dba@localhost:33100/testdb", action)
        self.assertIn("make deps", action)
        self.assertIn("python scripts/mcp_smoke.py", action)
        self.assertIn("release_smoke.py freeze", action)
        self.assertNotIn("uses:", action)  # no unpinned/unmanaged actions

    def test_pr_smoke_jobs_pass_lanes_and_upload_evidence_once(self) -> None:
        jobs = parse_jobs(CI)
        for job, version in (("smoke-114", "11.4"), ("smoke-112", "11.2")):
            body = "\n".join(jobs[job])
            with self.subTest(job=job):
                self.assertIn("live-lanes: ${{ needs.classify.outputs.smoke_lanes }}", body)
                self.assertEqual(body.count("actions/upload-artifact@"), 1)
                upload = body[body.index("- name: Upload live evidence") :]
                self.assertIn("if: always()", upload)
                self.assertIn("continue-on-error: true", upload)
                # test-results/ (#462) plus the .live-evidence/ compatibility layout.
                self.assertIn(
                    "path: |\n            test-results/\n            .live-evidence/\n", upload
                )
                self.assertIn("include-hidden-files: true", upload)
                self.assertIn(f"name: live-evidence-pr-cubrid-{version}", upload)
                self.assertIn("retention-days: 14", upload)
        self.assertEqual(CI.count("actions/upload-artifact@"), 2)
        # smoke-test.yml, which sibling repositories call, keeps its own upload.
        self.assertEqual(SMOKE.count("path: .live-evidence/"), 1)

    def test_pr_smoke_jobs_publish_the_verify_summary_and_cubrid_logs(self) -> None:
        jobs = parse_jobs(CI)
        for job in ("smoke-114", "smoke-112"):
            body = "\n".join(jobs[job])
            with self.subTest(job=job):
                action = body.index("uses: ./.github/actions/pr-smoke")
                logs = body.index("- name: Collect CUBRID logs")
                summary = body.index("- name: Publish the live verification summary")
                upload = body.index("- name: Upload live evidence")
                self.assertLess(action, logs)
                self.assertLess(logs, summary)
                self.assertLess(summary, upload)
                collect = body[logs:summary]
                self.assertIn("if: failure()", collect)
                self.assertIn("continue-on-error: true", collect)
                self.assertIn("for name in cubrid cubrid-live; do", collect)
                self.assertIn("test-results/cubrid-logs/", collect)
                publish = body[summary:upload]
                self.assertIn("if: always()", publish)
                self.assertIn(
                    'cat test-results/verify/summary.md >> "$GITHUB_STEP_SUMMARY"', publish
                )
                self.assertNotIn("uses:", body[logs:upload])
                # No new permission: the smoke jobs stay read-only.
                self.assertIn("    permissions:\n      contents: read\n    steps:", body)

    def test_smoke_workflow_dropped_only_the_pull_request_trigger(self) -> None:
        triggers = "\n" + SMOKE.split("\non:\n", 1)[1].split("\n# Release verifications", 1)[0]
        self.assertNotIn("  pull_request", triggers)
        for trigger in ("push:", "schedule:", "repository_dispatch:", "workflow_dispatch:"):
            self.assertIn(f"\n  {trigger}", triggers)
        # #480: one daily and one weekly cron, never both on the same slot.
        self.assertEqual(
            re.findall(r'cron: "([^"]+)"', triggers), [DAILY_SMOKE_CRON, WEEKLY_SMOKE_CRON]
        )
        call = triggers.split("  workflow_call:\n", 1)[1]
        for name in ("package", "version"):
            block = call.split(f"      {name}:\n", 1)[1].split("\n      ", 1)[0]
            self.assertIn("required: true", call.split(f"      {name}:\n", 1)[1][:300])
            self.assertTrue(block)
        for output in ("status", "requested_version", "installed_version", "artifact"):
            self.assertIn(f"      {output}:\n", call)

    def test_mcp_contract_is_shared(self) -> None:
        self.assertIn("run: python scripts/mcp_smoke.py", SMOKE)
        self.assertNotIn("list_tools", SMOKE)

    def test_ci_owns_broad_python_and_cqrs_events(self) -> None:
        triggers = "\n" + CI.split("\non:\n", 1)[1].split("\nconcurrency:", 1)[0]
        for trigger in ("pull_request:", "push:", "schedule:", "workflow_dispatch:"):
            self.assertIn(f"\n  {trigger}", triggers)


def evaluate(expression: str, event: str, schedule: str = "", package: str | None = None):
    """Evaluate a smoke-test.yml matrix expression for one event (#480).

    Only the operators these expressions use: ``&&``/``||`` return an operand,
    like Python's and/or; ``!`` is ``not``; ``fromJSON`` parses JSON.
    """
    body = " ".join(expression.split())
    body = body.removeprefix("${{").removesuffix("}}")
    names = {
        "github.event_name": "event_name",
        "github.event.schedule": "schedule",
        "inputs.package": "package",
        "fromJSON": "fromJSON",
    }
    python = body.replace("&&", " and ").replace("||", " or ")
    python = re.sub(r"!(?!=)", " not ", python)
    for name, alias in names.items():
        python = python.replace(name, alias)
    leftover = re.findall(r"[a-z]+\.[a-z_.]+", python)
    if leftover:
        raise AssertionError(f"unexpected context in matrix expression: {leftover}")
    scope_vars = {
        "event_name": event,
        "schedule": schedule,
        "package": package,
        "fromJSON": json.loads,
    }
    return eval(python, {"__builtins__": {}}, scope_vars)  # noqa: S307 - repository text


class SmokeEventMatrixTests(unittest.TestCase):
    """smoke-test.yml selects its CUBRID cells per event (#480)."""

    def strategy(self) -> tuple[str, str, list[str]]:
        verify = SMOKE[SMOKE.index("\n  verify:") : SMOKE.index("\n  report:")]
        strategy = verify[verify.index("    strategy:") : verify.index("    steps:")]
        cubrid = strategy.split("        cubrid: >-\n", 1)[1].split("\n        python:", 1)[0]
        include = strategy.split("        include: >-\n", 1)[1]
        python = re.search(r"(?m)^        python: (\[.*\])$", strategy).group(1)
        return cubrid, include, json.loads(python)

    def cells(self, event: str, schedule: str = "", package: str | None = None) -> set:
        cubrid, include, python = self.strategy()
        cells = {
            (version, py) for version in evaluate(cubrid, event, schedule, package) for py in python
        }
        for extra in evaluate(include, event, schedule, package):
            cells.add((extra["cubrid"], extra["python"]))
        return cells

    def test_each_event_selects_its_documented_cells(self) -> None:
        only_114 = {("11.4", "3.12")}
        both = {("11.2", "3.12"), ("11.4", "3.12")}
        cases = (
            ("push to main", ("push",), only_114),
            ("daily schedule", ("schedule", DAILY_SMOKE_CRON), only_114),
            ("weekly schedule", ("schedule", WEEKLY_SMOKE_CRON), both),
            # An unknown cron string fails wide, never narrower.
            ("other cron", ("schedule", "0 0 * * *"), both),
            ("manual full smoke", ("workflow_dispatch", "", "latest"), both),
            ("manual release", ("workflow_dispatch", "", "pycubrid"), RELEASE_SMOKE_CELLS),
            ("repository_dispatch", ("repository_dispatch",), RELEASE_SMOKE_CELLS),
            # Under workflow_call github.event_name is the CALLER's event.
            ("call from push", ("push", "", "pycubrid"), RELEASE_SMOKE_CELLS),
            (
                "call from daily cron",
                ("schedule", DAILY_SMOKE_CRON, "pycubrid"),
                RELEASE_SMOKE_CELLS,
            ),
            ("call from release", ("release", "", "sqlalchemy-cubrid"), RELEASE_SMOKE_CELLS),
            (
                "call from dispatch",
                ("workflow_dispatch", "", "cubrid-mcp-server"),
                RELEASE_SMOKE_CELLS,
            ),
        )
        for name, args, expected in cases:
            with self.subTest(case=name):
                self.assertEqual(self.cells(*args), expected)

    def test_release_cells_match_release_smoke(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "release_smoke_480", ROOT / "scripts/release_smoke.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(set(module.RELEASE_CELLS), RELEASE_SMOKE_CELLS)

    def test_weekly_smoke_shares_the_weekly_ci_day(self) -> None:
        ci_cron = re.search(r'cron: "([^"]+)"', CI).group(1).split()
        weekly = WEEKLY_SMOKE_CRON.split()
        self.assertEqual(weekly[2:], ci_cron[2:])  # same day of month/month/weekday
        daily_days = DAILY_SMOKE_CRON.split()[4]
        self.assertEqual(daily_days, "0,2-6")
        self.assertNotIn(weekly[4], ("0", "2", "3", "4", "5", "6"))


class DriverMainAdvisoryTests(unittest.TestCase):
    """The driver-main lane (#239) is advisory: it can never block a merge."""

    def job(self, text: str, name: str) -> str:
        return "\n".join(parse_jobs(text)[name])

    def test_advisory_job_is_not_part_of_the_gate(self) -> None:
        gate = CI.split("  ci-gate:\n", 1)[1]
        needs = gate.split("needs: [", 1)[1].split("]", 1)[0].split(", ")
        for job in ADVISORY_JOBS:
            with self.subTest(job=job):
                self.assertNotIn(job, needs)
                self.assertNotIn(job.upper().replace("-", "_"), gate)
                self.assertNotIn(f"needs.{job}", CI)

    def test_ci_calls_it_only_on_the_existing_weekly_schedule(self) -> None:
        job = self.job(CI, "driver-main-advisory")
        # Exact line: an `||` extra event (e.g. pull_request) must fail.
        self.assertRegex(job, r"(?m)^    if: github\.event_name == 'schedule'$")
        self.assertIn("uses: ./.github/workflows/driver-main.yml", job)
        self.assertNotIn("needs:", job)

    def test_workflow_adds_no_schedule_and_no_pull_request_trigger(self) -> None:
        triggers = DRIVER_MAIN.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual(
            re.findall(r"^  ([a-z_]+):", triggers, re.M), ["workflow_dispatch", "workflow_call"]
        )
        self.assertNotIn("cron", DRIVER_MAIN)

    def test_recipe_job_cannot_fail_the_run(self) -> None:
        job = self.job(DRIVER_MAIN, "recipes")
        self.assertIn("continue-on-error: true", job)
        self.assertIn("if: always()", job)  # status recorded for the report job
        report = self.job(DRIVER_MAIN, "report")
        self.assertNotIn("continue-on-error", report)
        self.assertIn("issues: write", report)

    def test_drivers_come_from_main_commits(self) -> None:
        job = self.job(DRIVER_MAIN, "recipes")
        for repo, env in (
            ("pycubrid", "PYCUBRID_SHA"),
            ("sqlalchemy-cubrid", "SQLALCHEMY_CUBRID_SHA"),
        ):
            with self.subTest(repo=repo):
                self.assertIn(f"git+https://github.com/cubrid-lab/{repo}.git@${{{env}}}", job)
        self.assertIn("refs/heads/main", DRIVER_MAIN)
        self.assertIn('read_text("direct_url.json")', job)

    def test_safe_concurrency_and_activity_guard(self) -> None:
        self.assertIn(
            "group: ${{ github.workflow }}-${{ github.event_name == 'pull_request' "
            "&& github.ref || github.run_id }}",
            DRIVER_MAIN,
        )
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", DRIVER_MAIN)
        guard = self.job(DRIVER_MAIN, "guard")
        self.assertIn("if: github.repository == 'cubrid-lab/cubrid-cookbook-python'", guard)
        self.assertIn('[ "$EVENT" = "schedule" ]', guard)
        self.assertRegex(
            guard,
            r'(?m)^ +if \[ "\$EVENT" = "schedule" \] && \[ "\$age_days" -ge "\$ACTIVE_DAYS" \]; then$',
        )
        self.assertRegex(DRIVER_MAIN, r'(?m)^  ACTIVE_DAYS: "8"$')

    def test_commit_verification_and_report_default_branch_clause(self) -> None:
        recipes = self.job(DRIVER_MAIN, "recipes")
        self.assertRegex(recipes, r"(?m)^ +ok &= got == want$")
        report = self.job(DRIVER_MAIN, "report")
        self.assertRegex(
            report,
            r"(?m)^      && github\.ref == format\('refs/heads/\{0\}', "
            r"github\.event\.repository\.default_branch\)$",
        )

    def test_recipes_match_the_driver_floor_sets(self) -> None:
        block = DRIVER_MAIN.split("  RECIPES: >-\n", 1)[1].split("\n\n", 1)[0]
        floor_dirs = {d for _, dirs in driver_floors.FLOOR_SETS for d in dirs}
        recipes = block.split()
        self.assertEqual(len(recipes), len(set(recipes)), "duplicate recipe in RECIPES")
        self.assertEqual(set(recipes), floor_dirs)

    def test_recipes_are_golden_directories(self) -> None:
        block = DRIVER_MAIN.split("  RECIPES: >-\n", 1)[1].split("\n\n", 1)[0]
        recipes = block.split()
        self.assertGreaterEqual(len(recipes), 10)
        for recipe in recipes:
            with self.subTest(recipe=recipe):
                self.assertIn(recipe, ROOTS)


if __name__ == "__main__":
    unittest.main()
