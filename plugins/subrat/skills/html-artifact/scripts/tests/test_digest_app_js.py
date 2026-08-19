import json
import shutil
import subprocess
import unittest
from pathlib import Path


APP_JS = Path(__file__).resolve().parents[2] / "assets" / "digest-app.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for digest-app.js tests")
class DigestAppTests(unittest.TestCase):
    def run_script(self, body):
        script = f"const api=require({json.dumps(str(APP_JS))});\n{body}"
        result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    def test_collects_only_changed_section_feedback_and_answers(self):
        result = self.run_script(r"""
          const section={dataset:{feedbackSection:'summary',feedbackTitle:'Summary'},matches:()=>true,value:'Shorter wording',querySelector:()=>null};
          const radios=[
            {type:'radio',value:'a',checked:false,closest:()=>({dataset:{question:'route',questionLabel:'Route'}})},
            {type:'radio',value:'b',checked:true,closest:()=>({dataset:{question:'route',questionLabel:'Route'}})}
          ];
          const checks=[
            {type:'checkbox',value:'cost',checked:true,closest:()=>({dataset:{question:'risks',questionLabel:'Risks'}})},
            {type:'checkbox',value:'time',checked:false,closest:()=>({dataset:{question:'risks',questionLabel:'Risks'}})}
          ];
          const groups={route:{dataset:{question:'route',questionLabel:'Route'}},risks:{dataset:{question:'risks',questionLabel:'Risks'}}};
          const doc={querySelectorAll:selector=>selector==='[data-feedback-section]'?[section]:radios.concat(checks),querySelector:selector=>selector.indexOf('data-question=')>=0?groups[selector.match(/"([^"]+)"/)[1]]:section};
          const initial={sections:{summary:'Original wording'},questions:{route:'a',risks:[]}};
          process.stdout.write(JSON.stringify(api.collectChanges(doc,initial)));
        """)
        self.assertEqual(
            {
                "sections": [{"id": "summary", "title": "Summary", "feedback": "Shorter wording"}],
                "answers": [{"id": "route", "label": "Route", "value": "b"}, {"id": "risks", "label": "Risks", "value": ["cost"]}],
            },
            result,
        )

    def test_unchanged_values_produce_empty_delta(self):
        result = self.run_script(r"""
          const section={dataset:{feedbackSection:'summary'},matches:()=>true,value:'Same'};
          const answer={type:'text',value:'Same answer',closest:()=>({dataset:{question:'choice'}})};
          const doc={querySelectorAll:selector=>selector==='[data-feedback-section]'?[section]:[answer]};
          const initial=api.snapshot(doc);
          process.stdout.write(JSON.stringify(api.collectChanges(doc,initial)));
        """)
        self.assertEqual({"sections": [], "answers": []}, result)

    def test_general_feedback_contract_is_present(self):
        source = APP_JS.read_text(encoding="utf-8")
        self.assertIn("data-digest-general-feedback", source)
        self.assertIn("generalFeedback", source)

    def test_delegates_clipboard_delivery_to_the_shared_handler(self):
        source = APP_JS.read_text(encoding="utf-8")
        self.assertIn("view.submitToAgent(payload", source)
        self.assertNotIn("view.copyToClipboard", source)

    def test_copy_payload_includes_current_general_feedback(self):
        result = self.run_script(r"""
          const section={dataset:{feedbackSection:'summary',feedbackTitle:'Summary'},matches:()=>true,value:'Same'};
          const general={matches:()=>true,value:'Keep the title'};
          const doc={body:{dataset:{artifact:'/tmp/digest.html'}},querySelectorAll:selector=>selector==='[data-feedback-section]'?[section]:[],querySelector:selector=>selector==='[data-digest-general-feedback]'?general:section};
          process.stdout.write(JSON.stringify(api.payloadFor(doc,api.snapshot(doc))));
        """)
        self.assertEqual("Keep the title", result["data"]["generalFeedback"])
        self.assertEqual([], result["data"]["sections"])


if __name__ == "__main__":
    unittest.main()
