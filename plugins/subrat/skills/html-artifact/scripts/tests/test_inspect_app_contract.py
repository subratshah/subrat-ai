import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INSPECT_APP = ROOT / "assets" / "inspect-app.js"
DIGEST_APP = ROOT / "assets" / "digest-app.js"
SUBMIT_HANDLER = ROOT / "assets" / "submit-handler.js"
COMMON_SHELL = ROOT / "references" / "common-shell.md"


class InspectAppContractTests(unittest.TestCase):
    """`inspect-app.js` must fill the documented payload envelope.

    It previously reported `kind: 'digest'` for every inspect artifact and used the
    document title as `artifact`. The submit pipeline tells the agent to ignore any
    `artifact` that is not a path generated this session, so a title never matched.
    """

    def test_one_shared_implementation_builds_the_envelope(self):
        for path in (INSPECT_APP, DIGEST_APP):
            with self.subTest(collector=path.name):
                self.assertIn("artifactEnvelope(", path.read_text(encoding="utf-8"))
        self.assertIn("function artifactEnvelope(", SUBMIT_HANDLER.read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the envelope")
    def test_envelope_reports_the_kind_and_generated_path(self):
        script = f"""
          global.window={{}};
          global.document={{title:'Fallback Title',body:{{dataset:{{artifact:'.agents/.tmp/x/01-01_review_y.html'}}}},querySelector:()=>null}};
          require({json.dumps(str(SUBMIT_HANDLER))});
          process.stdout.write(JSON.stringify(window.artifactEnvelope('inspect',{{ok:1}})));
        """
        value = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True, timeout=5).stdout)
        self.assertEqual("inspect", value["kind"])
        self.assertEqual(".agents/.tmp/x/01-01_review_y.html", value["artifact"])
        self.assertEqual("html-artifact", value["skill"])
        self.assertEqual(1, value["version"])
        self.assertEqual({"ok": 1}, value["data"])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the envelope")
    def test_envelope_never_hardcodes_digest_for_other_kinds(self):
        script = f"""
          global.window={{}};
          global.document={{title:'T',body:{{dataset:{{}}}},querySelector:()=>null}};
          require({json.dumps(str(SUBMIT_HANDLER))});
          process.stdout.write(JSON.stringify(window.artifactEnvelope('wireframe',{{}})));
        """
        value = json.loads(subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True, timeout=5).stdout)
        self.assertEqual("wireframe", value["kind"])
        self.assertEqual("T", value["artifact"])

    def test_documented_shell_markup_drives_the_scroll_spy(self):
        """`inspect-app.js` keys the rail off `.toc a[data-target]`.

        Without `data-target` in the documented example, scroll-spy and the rail
        state dots silently no-op on spec-following markup.
        """
        source = INSPECT_APP.read_text(encoding="utf-8")
        self.assertIn(".toc a[data-target]", source)
        block = re.search(r"```html\n(.*?)```", COMMON_SHELL.read_text(encoding="utf-8"), re.S)
        self.assertIsNotNone(block)
        self.assertIn("data-target=", block.group(1))


if __name__ == "__main__":
    unittest.main()
