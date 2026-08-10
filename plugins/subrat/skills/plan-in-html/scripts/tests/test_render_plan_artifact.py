import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "render_plan_artifact.py"
STYLE = Path(__file__).resolve().parents[2] / "assets" / "style.css"
SPEC = importlib.util.spec_from_file_location("render_plan_artifact", SCRIPT)
renderer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = renderer
SPEC.loader.exec_module(renderer)


class ParsePlanTests(unittest.TestCase):
    def parse(self, markdown, name="sample.md"):
        return renderer.parse_markdown(markdown, source_name=name)

    def test_classifies_checklist_plan_and_keeps_source_execution_separate(self):
        doc = self.parse(
            """# Release plan
## Execution checklist
### P0 — blockers
- [ ] `1.1` Fix the build
- [x] `1.2` Add regression tests
"""
        )
        self.assertEqual("checklist", doc["mode"])
        self.assertEqual(["1.1", "1.2"], [item["id"] for item in doc["groups"][0]["items"]])
        self.assertEqual(["open", "complete"], [item["source_status"] for item in doc["groups"][0]["items"]])
        self.assertTrue(doc["ids_are_source_authored"])

    def test_detects_each_supported_document_mode(self):
        cases = {
            "hld-change": "# HLD update\n## Changes to make in the HLD\n### 1. Replace the channel\nText",
            "diagnosis": "# Failure analysis\n## Root cause\nEvidence\n## Runtime evidence\nMore",
            "status": "# Initiative status\n## Timeline\nText\n## Open Items\n| Item | Status |\n|---|---|\n| Fix CI | Blocked |",
            "meeting": "# Meeting Minutes\n## Decisions\n- Use option B\n## Action Items\n| Owner | Item |\n|---|---|\n| Team | Verify rollout |",
            "options": "# Cache options\n## Option A — memory\nFast\n## Option B — disk\nDurable",
            "section-review": "# Notes\n## Context\nSome context\n## Recommendation\nProceed",
        }
        for expected, markdown in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(expected, self.parse(markdown)["mode"])

    def test_body_references_do_not_override_title_and_structure_mode(self):
        cases = {
            "status": "# Initiative status\n## Open Items\nA dependency mentions an HLD change.",
            "meeting": "# Meeting Minutes\n## Decisions\nThe HLD must change later.",
            "section-review": "# Open Questions\n## Q1\nShould the HLD change?",
        }
        for expected, markdown in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(expected, self.parse(markdown)["mode"])

    def test_generated_ids_are_explicitly_labeled_and_hierarchical(self):
        doc = self.parse("# Diagnosis\n## Summary\nText\n## Root cause\nCause")
        self.assertFalse(doc["ids_are_source_authored"])
        self.assertEqual("Generated artifact review IDs", doc["id_provenance"])
        self.assertEqual(["1.1", "2.1"], [group["items"][0]["id"] for group in doc["groups"]])

    def test_section_review_uses_authored_points_without_duplicate_heading_items(self):
        doc = self.parse(
            """# Architecture
## 1. Scope
`1.1` Keep the complete first point visible.
`1.2` Keep the complete second point visible.
<!-- revision-state: changed -->
"""
        )
        self.assertTrue(doc["ids_are_source_authored"])
        self.assertEqual("Scope", doc["groups"][0]["title"])
        self.assertEqual(["1.1", "1.2"], [item["id"] for item in doc["groups"][0]["items"]])
        self.assertEqual(
            ["Keep the complete first point visible.", "Keep the complete second point visible."],
            [item["title"] for item in doc["groups"][0]["items"]],
        )
        self.assertEqual("changed", doc["groups"][0]["items"][1]["revision_state"])

    def test_rejects_duplicate_source_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicate stable item ID 1.1"):
            self.parse("# Plan\n### Group\n- [ ] `1.1` First\n- [ ] `1.1` Second")

    def test_status_and_meeting_tables_become_review_items(self):
        status = self.parse(
            "# Status\n## Open Items\n| Item | Owner | Status |\n|---|---|---|\n| Fix CI | Team | Blocked |"
        )
        meeting = self.parse(
            "# Meeting Minutes\n## Action Items\n| Owner | Item |\n|---|---|\n| Alex | Verify rollout |"
        )
        self.assertIn("Fix CI", [item["title"] for group in status["groups"] for item in group["items"]])
        self.assertIn("Verify rollout", [item["title"] for group in meeting["groups"] for item in group["items"]])
        self.assertNotIn("Open Items", [item["title"] for group in status["groups"] for item in group["items"]])
        self.assertNotIn("Action Items", [item["title"] for group in meeting["groups"] for item in group["items"]])

    def test_revision_markers_are_only_supplied_changed_or_new_states(self):
        doc = self.parse(
            """# Plan
### Work
- [ ] `1.1` Existing
<!-- revision-state: previously-approved -->
- [ ] `1.2` Revised
<!-- revision-state: changed -->
- [ ] `1.3` Added
<!-- revision-state: new -->
"""
        )
        states = [item["revision_state"] for item in doc["groups"][0]["items"]]
        self.assertEqual(["previously-approved", "changed", "new"], states)


class RenderArtifactTests(unittest.TestCase):
    def test_cli_defaults_to_shared_artifact_root(self):
        self.assertEqual(Path(".agents/plan-artifacts"), renderer.DEFAULT_OUTPUT_ROOT)

    def test_review_surface_uses_requested_scale_and_wrapping(self):
        style = STYLE.read_text(encoding="utf-8")
        self.assertIn("body{zoom:1.4", style)
        self.assertIn("body{zoom:1.3", style)
        self.assertIn(".item-title{min-width:0;overflow-wrap:anywhere", style)
        self.assertIn(".filter-group{display:flex;border:", style)
        self.assertIn(".plan-pane .pill{margin-left:auto}", style)

    def test_uses_validated_stable_slug_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(root / "release-plan.html", renderer.artifact_path(root, "release-plan"))
            with self.assertRaisesRegex(ValueError, "artifact slug"):
                renderer.artifact_path(root, "Release Plan")

    def test_rendered_artifact_is_self_contained_and_inert(self):
        malicious = "# Plan </script><script>alert(1)</script>\n### Work\n- [ ] `1.1` Close </textarea><img src=x onerror=alert(1)>"
        doc = self.parse_for_render(malicious)
        html = renderer.render_artifact(doc)
        self.assertIn("Content-Security-Policy", html)
        self.assertNotIn("<iframe", html.lower())
        self.assertNotIn("<img src=x", html.lower())
        self.assertNotIn("onerror=", html.lower())
        self.assertNotIn("https://", html.lower())
        self.assertNotIn("http://", html.lower())
        self.assertEqual(1, html.count('id="plan-data"'))
        self.assertEqual(1, html.count('id="item-filter"'))
        self.assertEqual(3, html.count('data-filter="'))
        self.assertIn("Changed/new", html)

    def parse_for_render(self, markdown):
        doc = renderer.parse_markdown(markdown, source_name="hostile.md")
        doc["origin"] = {"project": "demo", "thread_title": "Thread", "agent": "Codex ACP"}
        return doc

    def test_write_artifact_atomically_overwrites_the_stable_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "plan.md"
            source.write_text("# Plan\n### Work\n- [ ] `1.1` Do it", encoding="utf-8")
            first = renderer.write_artifact(source, root, project="demo")
            first_contents = first.read_bytes()
            source.write_text("# Updated plan\n### Work\n- [ ] `1.1` Do it safely", encoding="utf-8")
            second = renderer.write_artifact(source, root, project="demo")
            self.assertEqual("plan.html", first.name)
            self.assertEqual(first, second)
            self.assertNotEqual(first.read_bytes(), b"")
            self.assertNotEqual(first_contents, second.read_bytes())


if __name__ == "__main__":
    unittest.main()
