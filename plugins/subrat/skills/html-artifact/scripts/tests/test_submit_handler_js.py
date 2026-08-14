import json
import shutil
import subprocess
import unittest
from pathlib import Path


HANDLER = Path(__file__).resolve().parents[2] / "assets" / "submit-handler.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for submit-handler.js tests")
class SubmitHandlerTests(unittest.TestCase):
    def test_timeout_can_expose_copy_fallback_without_changing_legacy_default(self):
        script = f"""
          global.window={{__SUBRAT_SUBMIT_URL__:'http://127.0.0.1/submit'}};
          global.document={{}};
          Object.defineProperty(global,'navigator',{{value:{{clipboard:{{writeText:()=>Promise.resolve()}}}}}});
          global.fetch=(_url, options)=>new Promise((_resolve,reject)=>options.signal.addEventListener('abort',()=>reject(new Error('aborted'))));
          require({json.dumps(str(HANDLER))});
          Promise.all([
            window.submitToAgent({{data:'new'}},{{timeoutMs:5,clipboardFallback:false,onFailure:(_message,json)=>{{global.failed=json}}}}),
            window.submitToAgent({{data:'legacy'}},{{timeoutMs:5,onResult:()=>{{}}}})
          ]).then(results=>process.stdout.write(JSON.stringify({{results,failed:JSON.parse(global.failed)}})));
        """
        result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True, timeout=2)
        value = json.loads(result.stdout)
        self.assertEqual(["failed", "clipboard"], value["results"])
        self.assertEqual("new", value["failed"]["data"])


if __name__ == "__main__":
    unittest.main()
