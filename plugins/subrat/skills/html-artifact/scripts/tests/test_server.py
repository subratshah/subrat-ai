import os
import re
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "server.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the receiver")
class ArtifactServerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name)
        self.artifact = self.workspace / ".agents" / ".tmp" / "initiative" / "explorer.html"
        self.artifact.parent.mkdir(parents=True)
        self.artifact.write_text("<!doctype html><title>Explorer</title>", encoding="utf-8")

        env = os.environ.copy()
        env.update(
            SUBRAT_ARTIFACT_PORT="0",
            SUBRAT_ARTIFACT_TOKEN="test-token",
            SUBRAT_ARTIFACT_ROOT=str(self.workspace),
        )
        self.server = subprocess.Popen(
            ["node", str(SERVER)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        line = self.server.stderr.readline()
        match = re.search(r"http://127\.0\.0\.1:(\d+)/", line)
        self.assertIsNotNone(match, line)
        self.origin = f"http://127.0.0.1:{match.group(1)}"

    def tearDown(self):
        self.server.terminate()
        self.server.wait(timeout=5)
        self.server.stdout.close()
        self.server.stderr.close()
        self.temp_dir.cleanup()

    def get_artifact(self, path):
        query = urllib.parse.urlencode({"path": str(path)})
        return urllib.request.urlopen(f"{self.origin}/artifact?{query}", timeout=5)

    def test_serves_generated_html_artifact(self):
        with self.get_artifact(self.artifact) as response:
            self.assertEqual(200, response.status)
            self.assertEqual("text/html; charset=utf-8", response.headers["Content-Type"])
            self.assertEqual(self.artifact.read_bytes(), response.read())

    def test_rejects_file_outside_generated_artifact_directory(self):
        outside = self.workspace / "private.html"
        outside.write_text("private", encoding="utf-8")

        with self.assertRaises(urllib.error.HTTPError) as error:
            self.get_artifact(outside)

        self.assertEqual(403, error.exception.code)

    def test_rejects_non_html_file(self):
        markdown = self.artifact.with_suffix(".md")
        markdown.write_text("not an artifact", encoding="utf-8")

        with self.assertRaises(urllib.error.HTTPError) as error:
            self.get_artifact(markdown)

        self.assertEqual(403, error.exception.code)


if __name__ == "__main__":
    unittest.main()
