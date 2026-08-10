import json
import shutil
import subprocess
import unittest
from pathlib import Path


APP_JS = Path(__file__).resolve().parents[2] / "assets" / "app.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for app.js contract tests")
class AppJsContractTests(unittest.TestCase):
    def run_expression(self, expression):
        script = f"""
          const api = require({json.dumps(str(APP_JS))});
          const result = ({expression});
          process.stdout.write(JSON.stringify(result));
        """
        completed = subprocess.run(
            ["node", "-e", script], check=True, capture_output=True, text=True
        )
        return json.loads(completed.stdout)

    def test_exposes_contextual_labels_for_every_supported_mode(self):
        self.assertEqual(
            {
                "checklist": ["Approve", "Change", "Defer"],
                "hld-change": ["Approve", "Revise", "Out of scope"],
                "diagnosis": ["Accept evidence", "Needs verification", "Exclude"],
                "status": ["Acknowledge", "Update", "Defer"],
                "meeting": ["Confirm", "Correct", "Follow up"],
                "options": ["Approve", "Change", "Defer"],
                "section-review": ["Approve", "Change", "Defer"],
            },
            self.run_expression(
                "Object.fromEntries(Object.entries(api.ACTIONS).map(([mode, values]) => "
                "[mode, values.map(value => value[1])]))"
            ),
        )

    def test_restored_state_keeps_only_known_ids_and_decisions(self):
        expression = """api.normalizeState({
          schema_version: 2,
          decisions: {'1.1':'change','9.9':'defer','1.2':'invalid'},
          notes: {'1.1':'revise this','9.9':'foreign'},
          verify: {'1.1':'check the logs','9.9':'foreign'},
          feedback: 'edited', dirty: true, stale: true
        }, {groups:[{items:[{id:'1.1'},{id:'1.2'}]}]})"""
        self.assertEqual(
            {
                "schema_version": 2,
                "decisions": {"1.1": "change"},
                "notes": {"1.1": "revise this"},
                "verify": {"1.1": "check the logs"},
                "feedback": "edited",
                "dirty": True,
                "stale": True,
            },
            self.run_expression(expression),
        )

    def test_feedback_includes_verification_notes_when_present(self):
        expression = """api.feedbackText({
          source_name:'plan.md', revision:'', mode_label:'Checklist Plan',
          id_provenance:'Source-authored stable IDs', ids_are_source_authored:true,
          origin:{},
          groups:[{items:[{id:'1.1',title:'Ship it',revision_state:null}]}]
        }, {decisions:{'1.1':'approve'},notes:{},verify:{'1.1':'Run the smoke test'}})"""
        feedback = self.run_expression(expression)
        self.assertIn("Verification for done-ness:", feedback)
        self.assertIn("1.1 — Run the smoke test", feedback)

    def test_storage_key_is_revision_and_source_scoped(self):
        expression = """[
          api.storageKey({source_name:'plan.md',title:'Plan',revision:'1',origin:{project:'a'}}),
          api.storageKey({source_name:'plan.md',title:'Plan',revision:'2',origin:{project:'a'}}),
          api.storageKey({source_name:'other.md',title:'Plan',revision:'1',origin:{project:'a'}})
        ]"""
        keys = self.run_expression(expression)
        self.assertEqual(3, len(set(keys)))
        self.assertTrue(all(key.startswith("subrat.plan-artifact.v2:") for key in keys))

    def test_item_filter_distinguishes_revision_state(self):
        expression = """Object.fromEntries(['all','changed','unchanged'].map(filter=>[
          filter,
          [
            {id:'1.1',revision_state:null},
            {id:'1.2',revision_state:'changed'},
            {id:'1.3',revision_state:'new'}
          ].filter(item=>api.itemMatchesFilter(item,filter)).map(item=>item.id)
        ]))"""
        self.assertEqual(
            {
                "all": ["1.1", "1.2", "1.3"],
                "changed": ["1.2", "1.3"],
                "unchanged": ["1.1"],
            },
            self.run_expression(expression),
        )

    def test_feedback_separates_revision_history_and_review_decisions(self):
        expression = """api.feedbackText({
          source_name:'plan.md', revision:'5', mode_label:'Checklist Plan',
          id_provenance:'Source-authored stable IDs', ids_are_source_authored:true,
          origin:{thread_title:'Origin thread'},
          groups:[{items:[
            {id:'1.1',title:'Existing',revision_state:null},
            {id:'1.2',title:'Revised',revision_state:'changed'},
            {id:'1.3',title:'Added',revision_state:'new'}
          ]}]
        }, {decisions:{'1.1':'approve','1.2':'change','1.3':'defer'},notes:{'1.2':'Use the safe path'}})"""
        feedback = self.run_expression(expression)
        self.assertIn("Source revision state:", feedback)
        self.assertIn("Changed 1.2", feedback)
        self.assertIn("New 1.3", feedback)
        self.assertIn("Change 1.2", feedback)
        self.assertIn("Use the safe path", feedback)
        self.assertIn("Defer 1.3", feedback)

    def test_browser_asset_does_not_use_unsafe_dom_or_network_apis(self):
        source = APP_JS.read_text(encoding="utf-8")
        for token in (
            ".innerHTML",
            ".outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "fetch(",
            "XMLHttpRequest",
            "WebSocket",
            "EventSource",
        ):
            with self.subTest(token=token):
                self.assertNotIn(token, source)

    def test_unchanged_revision_marker_is_never_rendered(self):
        source = APP_JS.read_text(encoding="utf-8")
        self.assertNotIn("revision-marker previous", source)
        self.assertIn("revision_state==='changed'||item.revision_state==='new'", source)

    def test_plan_keeps_section_rows_and_omits_decorative_plan_icon(self):
        source = APP_JS.read_text(encoding="utf-8")
        self.assertIn("group-head", source)
        self.assertIn("group-title", source)
        self.assertNotIn("host-mark", source)


if __name__ == "__main__":
    unittest.main()
