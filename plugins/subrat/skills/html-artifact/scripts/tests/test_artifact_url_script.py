import os
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "artifact-url.sh"


class ArtifactUrlScriptTests(unittest.TestCase):
    def test_builds_browser_url_without_submission_token(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp)
            artifact = state / "workspace with spaces" / ".agents" / ".tmp" / "demo.html"
            artifact.parent.mkdir(parents=True)
            artifact.write_text("<!doctype html>", encoding="utf-8")
            (state / "subrat-artifact-test.url").write_text(
                "http://127.0.0.1:43210/?t=secret-token\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env.update(TMPDIR=temp, SUBRAT_ARTIFACT_SESSION_ID="test")

            result = subprocess.run(
                ["bash", str(SCRIPT), str(artifact)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )

            value = result.stdout.strip().removeprefix("BROWSER_URL=")
            parsed = urllib.parse.urlparse(value)
            self.assertEqual("http://127.0.0.1:43210/artifact", urllib.parse.urlunparse(parsed._replace(query="")))
            self.assertEqual(str(artifact), urllib.parse.parse_qs(parsed.query)["path"][0])
            self.assertNotIn("secret-token", value)


if __name__ == "__main__":
    unittest.main()
