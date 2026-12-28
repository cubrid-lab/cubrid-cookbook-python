"""Offline checks of the n8n workflow for the FastAPI template (#694); n8n is not run."""

from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/api-service-fastapi"
RECIPE = TEMPLATE / "recipes/13-n8n-workflow"
WORKFLOW = json.loads((RECIPE / "cubrid-items.workflow.json").read_text(encoding="utf-8"))
NODES = {node["name"]: node for node in WORKFLOW["nodes"]}
HTTP = "n8n-nodes-base.httpRequest"
BASE_URL = "={{ $('Settings').first().json.baseUrl }}"


def order() -> list[str]:
    """Node names in run order, following the first connection of each node."""
    names = [name for name, node in NODES.items() if node["type"] == "n8n-nodes-base.manualTrigger"]
    while names[-1] in WORKFLOW["connections"]:
        ((target,),) = WORKFLOW["connections"][names[-1]]["main"]
        names.append(target["node"])
    return names


def api_routes() -> set[tuple[str, str]]:
    """(method, path) of every route the template's routers declare."""
    routes = set()
    for path in (TEMPLATE / "app/routes").glob("*.py"):
        prefix = ""
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            if getattr(node.func, "id", "") == "APIRouter":
                prefix = next((k.value.value for k in node.keywords if k.arg == "prefix"), prefix)
            elif getattr(node.func, "attr", "") in {"get", "post", "put", "delete"} and node.args:
                first = node.args[0]
                if getattr(getattr(node.func, "value", None), "id", "") == "router":
                    routes.add((node.func.attr.upper(), prefix + first.value))
    return routes


class N8nWorkflowTests(unittest.TestCase):
    def test_inactive_and_built_in_nodes_only(self) -> None:
        self.assertIs(WORKFLOW["active"], False)
        self.assertEqual(
            {node["type"] for node in WORKFLOW["nodes"]},
            {"n8n-nodes-base.manualTrigger", "n8n-nodes-base.set", HTTP},
        )

    def test_nodes_form_one_chain_from_the_manual_trigger(self) -> None:
        self.assertEqual(len(NODES), len(WORKFLOW["nodes"]), "duplicate node name")
        self.assertEqual(sorted(order()), sorted(NODES))

    def test_expressions_name_earlier_nodes(self) -> None:
        names = order()
        for position, name in enumerate(names):
            text = json.dumps(NODES[name]["parameters"])
            for used in re.findall(r"\$\('([^']+)'\)", text):
                with self.subTest(node=name, used=used):
                    self.assertIn(used, names[:position])

    def test_requests_use_the_base_url_and_existing_routes(self) -> None:
        routes = api_routes()
        self.assertIn(("GET", "/items/{item_id}"), routes)
        called = []
        for name in order():
            node = NODES[name]
            if node["type"] != HTTP:
                continue
            url = node["parameters"]["url"]
            with self.subTest(node=name):
                self.assertTrue(url.startswith(BASE_URL), url)
                path = re.sub(r"\{\{.*?\}\}", "{}", url.removeprefix(BASE_URL))
                method = node["parameters"]["method"]
                self.assertIn((method, path), {(m, re.sub(r"\{\w+\}", "{}", p)) for m, p in routes})
                self.assertGreater(node["parameters"]["options"]["timeout"], 0)
                called.append((method, path))
        for expected in (("POST", "/items"), ("GET", "/items/{}"), ("GET", "/items")):
            self.assertIn(expected, called)

    def test_list_is_bounded_and_only_the_planned_failure_is_tolerated(self) -> None:
        query = NODES["List items"]["parameters"]["queryParameters"]["parameters"]
        self.assertEqual([entry["name"] for entry in query], ["skip", "limit"])
        settings = {
            entry["name"]: entry["value"]
            for entry in NODES["Settings"]["parameters"]["assignments"]["assignments"]
        }
        self.assertLessEqual(settings["listLimit"], 100)  # the API's own maximum
        tolerant = [name for name, node in NODES.items() if "neverError" in json.dumps(node)]
        self.assertEqual(tolerant, ["Create the same item again"])
        for node in WORKFLOW["nodes"]:
            self.assertNotIn("onError", node)
            self.assertNotIn("continueOnFail", node)

    def test_no_credentials_and_no_recorded_data(self) -> None:
        text = json.dumps(WORKFLOW)
        for word in ("credentials", "pinData", "staticData", "authorization", "password", "token"):
            with self.subTest(word=word):
                self.assertNotIn(word.lower(), text.lower())
        self.assertEqual(re.findall(r"https?://[^\"\s]+", text), ["http://api:8000"])

    def test_readme_pins_one_n8n_version(self) -> None:
        readme = (RECIPE / "README.md").read_text(encoding="utf-8")
        tags = set(re.findall(r"n8nio/n8n:(\S+)", readme))
        self.assertEqual(len(tags), 1)
        (tag,) = tags
        self.assertRegex(tag, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"with n8n {tag}", readme)
        self.assertIn(f"--id={WORKFLOW['id']}", readme)


if __name__ == "__main__":
    unittest.main()
